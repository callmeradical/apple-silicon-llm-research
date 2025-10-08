#!/usr/bin/env python3
"""
Improved concurrency benchmark with:
- Explicit timeout handling
- Multiple trials support
- Diverse prompt sets
- Token normalization
- Detailed error tracking
- System resource monitoring
"""

import asyncio
import aiohttp
import time
import statistics
import json
import argparse
import os
import subprocess
from datetime import datetime
from prompts import get_prompts, get_mixed_prompts
from system_monitor import SystemMonitor

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
URL = f"{OLLAMA_HOST}/api/generate"


async def one_request(session, model, prompt, timeout_seconds=120):
    """
    Execute a single request with explicit timeout and detailed tracking.

    Returns dict with:
        - latency: Total time taken
        - tokens: Number of tokens generated
        - success: True if completed successfully
        - error_type: None, 'timeout', or error description
        - prompt_category: Category of prompt used
        - time_to_first_token: Estimated TTFT
    """
    t0 = time.time()
    toks = 0
    error = None
    first_token_time = None

    try:
        timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        async with session.post(
            URL,
            json={"model": model, "prompt": prompt, "stream": True},
            timeout=timeout
        ) as r:
            async for line in r.content:
                if not line.strip():
                    continue
                msg = json.loads(line)
                if msg.get("done"):
                    break
                if "response" in msg:
                    if toks == 0:
                        first_token_time = time.time() - t0
                    toks += 1
    except asyncio.TimeoutError:
        error = "timeout"
    except aiohttp.ClientError as e:
        error = f"client_error: {type(e).__name__}"
    except Exception as e:
        error = f"error: {type(e).__name__}"

    elapsed = time.time() - t0

    return {
        "latency": elapsed,
        "tokens": toks,
        "success": error is None,
        "error_type": error,
        "time_to_first_token": first_token_time,
        "prompt_length": len(prompt),
    }


async def run_concurrency_test(n, model, prompts, timeout_seconds=120, monitor_resources=False):
    """
    Run n concurrent requests with different prompts.

    Args:
        n: Concurrency level
        model: Model name
        prompts: List of prompts to use (must have at least n prompts)
        timeout_seconds: Request timeout
        monitor_resources: If True, monitor CPU/memory during test

    Returns:
        Dict with aggregated metrics
    """
    if len(prompts) < n:
        raise ValueError(f"Need at least {n} prompts for concurrency={n}, got {len(prompts)}")

    # Start resource monitoring if requested
    monitor = None
    if monitor_resources:
        monitor = SystemMonitor()
        monitor.start_monitoring(interval=1.0)

    async with aiohttp.ClientSession() as session:
        t0 = time.time()

        # Use first n prompts for this concurrency test
        test_prompts = prompts[:n]

        # Launch concurrent requests
        results = await asyncio.gather(*[
            one_request(session, model, prompt, timeout_seconds)
            for prompt in test_prompts
        ])

        total_time = time.time() - t0

        # Separate successful and failed requests
        successful = [r for r in results if r["success"]]
        failed = [r for r in results if not r["success"]]

        if not successful:
            print(f"concurrency={n} - All requests failed")
            # Stop monitoring before returning
            if monitor:
                monitor.stop_monitoring()
            return None

        # Calculate metrics for successful requests only
        latencies = [r["latency"] for r in successful]
        token_counts = [r["tokens"] for r in successful]
        ttfts = [r["time_to_first_token"] for r in successful if r["time_to_first_token"]]

        total_tokens = sum(token_counts)
        p50 = statistics.median(latencies)
        p95 = sorted(latencies)[int(0.95 * len(latencies))] if len(latencies) > 1 else p50
        tok_per_sec = total_tokens / total_time

        # Error breakdown
        error_breakdown = {}
        for r in failed:
            error_type = r["error_type"] or "unknown"
            error_breakdown[error_type] = error_breakdown.get(error_type, 0) + 1

        result = {
            "concurrency": n,
            "p50_latency": p50,
            "p95_latency": p95,
            "tok_per_sec": tok_per_sec,
            "total_time": total_time,
            "total_tokens": total_tokens,
            "successful_requests": len(successful),
            "failed_requests": len(failed),
            "error_breakdown": error_breakdown,
            "timeout_seconds": timeout_seconds,
            # Token normalization metrics
            "mean_tokens_per_request": statistics.mean(token_counts) if token_counts else 0,
            "latency_per_token": statistics.mean([r["latency"] / r["tokens"]
                                                   for r in successful if r["tokens"] > 0]),
            "mean_ttft": statistics.mean(ttfts) if ttfts else None,
        }

        # Stop monitoring and add results
        if monitor:
            samples = monitor.stop_monitoring()
            system_summary = monitor.get_summary()
            result["system_monitoring"] = system_summary

            # Print monitoring summary
            if "cpu_utilization_pct" in system_summary:
                cpu = system_summary["cpu_utilization_pct"]["mean"]
                print(f"  CPU: {cpu:.1f}%", end=" ")
            if "memory_pressure_pct" in system_summary:
                mem = system_summary["memory_pressure_pct"]["mean"]
                print(f"Mem: {mem:.1f}%", end=" ")
            if "swap_rate_pages_per_sec" in system_summary:
                swap = system_summary["swap_rate_pages_per_sec"]
                print(f"Swap: {swap:.1f} pg/s", end="")
            print()

        print(f"concurrency={n:2d} p50={p50:5.2f}s p95={p95:5.2f}s "
              f"tok/s={tok_per_sec:5.1f} success={len(successful)}/{n} "
              f"timeouts={error_breakdown.get('timeout', 0)}")

        return result


async def wait_for_ollama(max_attempts=30, interval=2):
    """
    Wait for Ollama to be ready by polling the health endpoint.

    Args:
        max_attempts: Maximum number of health check attempts
        interval: Seconds between attempts

    Returns:
        True if Ollama is ready, False otherwise
    """
    print("Waiting for Ollama to be ready...", end="", flush=True)

    for attempt in range(max_attempts):
        try:
            async with aiohttp.ClientSession() as session:
                timeout = aiohttp.ClientTimeout(total=5)
                async with session.get(f"{OLLAMA_HOST}/api/tags", timeout=timeout) as response:
                    if response.status == 200:
                        print(" ✓")
                        return True
        except Exception:
            pass

        print(".", end="", flush=True)
        await asyncio.sleep(interval)

    print(" ✗ Failed")
    return False


async def cold_start_trial(model, concurrency_levels, prompts, timeout_seconds,
                           trial_num, cold_start=False, monitor_resources=True):
    """
    Run one trial across all concurrency levels.

    Args:
        model: Model to test
        concurrency_levels: List of concurrency levels to test
        prompts: Prompt set for this trial
        timeout_seconds: Request timeout
        trial_num: Trial number (for logging)
        cold_start: If True, restart Ollama before this trial
        monitor_resources: If True, monitor CPU/memory during tests

    Returns:
        List of results for each concurrency level
    """
    print(f"\n{'='*70}")
    print(f"Trial {trial_num} - Model: {model}")
    print(f"{'='*70}")

    if cold_start and trial_num > 1:
        print("⚠️  Cold start requested but cannot restart Ollama from inside container")
        print("   Run trials separately with manual restarts, or use --no-cold-start")
        print("   Continuing without restart...")

    results = []
    for concurrency in concurrency_levels:
        # Each concurrency level gets fresh prompts from the trial's prompt set
        start_idx = sum([c for c in concurrency_levels if c < concurrency])
        test_prompts = prompts[start_idx:start_idx + concurrency]

        result = await run_concurrency_test(
            concurrency, model, test_prompts, timeout_seconds, monitor_resources=monitor_resources
        )

        if result:
            result["trial"] = trial_num
            result["cache_state"] = "cold" if (cold_start and trial_num == 1) else "warm"
            results.append(result)

        # Brief pause between concurrency levels
        await asyncio.sleep(2)

    return results


async def main():
    parser = argparse.ArgumentParser(
        description="Improved LLM concurrency benchmark with statistical rigor"
    )
    parser.add_argument(
        "--model",
        default="mistral:7b",
        help="Model to benchmark"
    )
    parser.add_argument(
        "--concurrency",
        default="1,2,4,8",
        help="Comma-separated concurrency levels"
    )
    parser.add_argument(
        "--trials",
        type=int,
        default=1,
        help="Number of trials to run per configuration"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="Request timeout in seconds"
    )
    parser.add_argument(
        "--prompt-category",
        default="medium_technical",
        choices=["short_technical", "medium_technical", "long_analytical",
                 "code_generation", "explanation", "mixed"],
        help="Prompt category to use"
    )
    parser.add_argument(
        "--prompts-per-trial",
        type=int,
        default=20,
        help="Number of prompts to use per trial"
    )
    parser.add_argument(
        "--cold-start",
        action="store_true",
        help="Restart Ollama between trials for cold start testing"
    )
    parser.add_argument(
        "--output",
        help="Output JSON file for results"
    )
    parser.add_argument(
        "--monitor",
        action="store_true",
        default=True,
        help="Enable system resource monitoring (default: True)"
    )
    parser.add_argument(
        "--no-monitor",
        dest="monitor",
        action="store_false",
        help="Disable system resource monitoring"
    )

    args = parser.parse_args()

    model = args.model
    concurrency_levels = [int(x) for x in args.concurrency.split(",")]
    max_concurrency = max(concurrency_levels)

    print(f"Improved Concurrency Benchmark")
    print(f"{'='*70}")
    print(f"Model: {model}")
    print(f"Concurrency levels: {concurrency_levels}")
    print(f"Trials: {args.trials}")
    print(f"Timeout: {args.timeout}s")
    print(f"Prompt category: {args.prompt_category}")
    print(f"Prompts per trial: {args.prompts_per_trial}")
    print(f"Cold start: {args.cold_start}")
    print(f"{'='*70}")

    all_results = []

    for trial in range(1, args.trials + 1):
        # Get fresh prompts for each trial
        if args.prompt_category == "mixed":
            prompts_with_cat = get_mixed_prompts(args.prompts_per_trial)
            prompts = [p for _, p in prompts_with_cat]
        else:
            prompts = get_prompts(args.prompt_category, args.prompts_per_trial, randomize=True)

        # Ensure we have enough prompts
        total_prompts_needed = sum(concurrency_levels)
        if len(prompts) < total_prompts_needed:
            print(f"Warning: Need {total_prompts_needed} prompts, only got {len(prompts)}")
            prompts = prompts * (total_prompts_needed // len(prompts) + 1)

        trial_results = await cold_start_trial(
            model,
            concurrency_levels,
            prompts,
            args.timeout,
            trial,
            args.cold_start,
            args.monitor
        )

        all_results.extend(trial_results)

    print(f"\n{'='*70}")
    print("Benchmark Complete")
    print(f"{'='*70}")

    # Aggregate results by concurrency level
    by_concurrency = {}
    for r in all_results:
        c = r["concurrency"]
        if c not in by_concurrency:
            by_concurrency[c] = []
        by_concurrency[c].append(r)

    print("\nAggregated Results (across all trials):")
    print(f"{'Concurrency':>12} {'Trials':>8} {'p50 (s)':>10} {'p95 (s)':>10} "
          f"{'tok/s':>10} {'Success':>10}")
    print("-" * 70)

    for c in sorted(by_concurrency.keys()):
        trials = by_concurrency[c]
        p50s = [t["p50_latency"] for t in trials]
        p95s = [t["p95_latency"] for t in trials]
        toks = [t["tok_per_sec"] for t in trials]
        successes = [t["successful_requests"] for t in trials]

        print(f"{c:>12} {len(trials):>8} "
              f"{statistics.mean(p50s):>10.2f} "
              f"{statistics.mean(p95s):>10.2f} "
              f"{statistics.mean(toks):>10.1f} "
              f"{statistics.mean(successes):>10.1f}")

    if args.output:
        output_data = {
            "timestamp": datetime.now().isoformat(),
            "model": model,
            "configuration": {
                "concurrency_levels": concurrency_levels,
                "trials": args.trials,
                "timeout_seconds": args.timeout,
                "prompt_category": args.prompt_category,
                "prompts_per_trial": args.prompts_per_trial,
                "cold_start": args.cold_start,
            },
            "results": all_results,
            "summary": {
                str(c): {
                    "trials": len(by_concurrency[c]),
                    "mean_p50": statistics.mean([t["p50_latency"] for t in by_concurrency[c]]),
                    "mean_p95": statistics.mean([t["p95_latency"] for t in by_concurrency[c]]),
                    "mean_tok_per_sec": statistics.mean([t["tok_per_sec"] for t in by_concurrency[c]]),
                }
                for c in by_concurrency.keys()
            }
        }

        with open(args.output, "w") as f:
            json.dump(output_data, f, indent=2)
        print(f"\n✓ Results saved to {args.output}")

    return all_results


if __name__ == "__main__":
    asyncio.run(main())
