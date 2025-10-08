#!/usr/bin/env python3
"""
Concurrency benchmark for local LLM inference.
Measures latency and throughput under varying concurrent load.
"""

import asyncio
import aiohttp
import time
import statistics as stats
import json
import argparse
import os
from datetime import datetime

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
URL = f"{OLLAMA_HOST}/api/generate"
PROMPT = "In ~120 tokens, explain eventual consistency to an SRE."


async def one_request(session, model):
    """Execute a single request and measure latency and token count."""
    t0 = time.time()
    toks = 0

    try:
        async with session.post(
            URL,
            json={"model": model, "prompt": PROMPT, "stream": True}
        ) as r:
            async for line in r.content:
                if not line.strip():
                    continue
                msg = json.loads(line)
                if msg.get("done"):
                    break
                if "response" in msg:
                    toks += 1
    except Exception as e:
        print(f"Error in request: {e}")
        return None, None

    return time.time() - t0, toks


async def run_concurrency_test(n, model):
    """Run n concurrent requests and collect metrics."""
    async with aiohttp.ClientSession() as session:
        t0 = time.time()
        results = await asyncio.gather(*[one_request(session, model) for _ in range(n)])
        total_time = time.time() - t0

        # Filter out failed requests
        results = [(lat, tok) for lat, tok in results if lat is not None]

        if not results:
            print(f"concurrency={n} - All requests failed")
            return None

        lats = [x[0] for x in results]
        tok_count = sum(x[1] for x in results)

        p50 = stats.median(lats)
        p95 = sorted(lats)[int(0.95 * len(lats)) - 1] if len(lats) > 1 else lats[0]
        tok_per_sec = tok_count / total_time

        result = {
            "concurrency": n,
            "p50_latency": p50,
            "p95_latency": p95,
            "tok_per_sec": tok_per_sec,
            "total_time": total_time,
            "total_tokens": tok_count,
            "successful_requests": len(results)
        }

        print(f"concurrency={n:2d} p50={p50:5.2f}s p95={p95:5.2f}s tok/s={tok_per_sec:5.1f} requests={len(results)}/{n}")

        return result


async def main():
    parser = argparse.ArgumentParser(description="Benchmark LLM concurrency")
    parser.add_argument(
        "--model",
        default="mistral:7b",
        help="Model to benchmark (default: mistral:7b)"
    )
    parser.add_argument(
        "--concurrency",
        default="1,2,4,8",
        help="Comma-separated concurrency levels (default: 1,2,4,8)"
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output JSON file for results (optional)"
    )

    args = parser.parse_args()

    model = args.model
    concurrency_levels = [int(x) for x in args.concurrency.split(",")]

    print(f"Benchmarking model: {model}")
    print(f"Concurrency levels: {concurrency_levels}")
    print(f"Prompt: {PROMPT}")
    print("-" * 80)

    results = []
    for n in concurrency_levels:
        result = await run_concurrency_test(n, model)
        if result:
            results.append(result)
        # Brief pause between tests
        await asyncio.sleep(1)

    print("-" * 80)
    print("Benchmark complete")

    if args.output:
        output_data = {
            "timestamp": datetime.now().isoformat(),
            "model": model,
            "prompt": PROMPT,
            "results": results
        }
        with open(args.output, "w") as f:
            json.dump(output_data, f, indent=2)
        print(f"Results saved to {args.output}")

    return results


if __name__ == "__main__":
    asyncio.run(main())
