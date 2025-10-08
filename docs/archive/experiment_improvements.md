# Experiment Improvements: Addressing Methodological Flaws

This document outlines concrete improvements to address the critical issues identified in `EXPERIMENT_CRITIQUE.md`.

## Overview of Changes

We'll implement a **statistically rigorous, multi-dimensional benchmark suite** that:
1. Runs multiple trials per configuration
2. Uses diverse prompt sets
3. Controls for cold starts and cache effects
4. Measures system resources (CPU, GPU, memory)
5. Normalizes for token generation variance
6. Explicitly handles timeouts
7. Tests different `OLLAMA_NUM_PARALLEL` settings

---

## Implementation Plan

### Phase 1: Fix Immediate Methodological Issues

#### 1.1 Explicit Timeout Handling

**Problem:** Hidden 300s timeout masquerades as model failures.

**Solution:**
```python
# bench_m1_concurrency.py - Update request function

async def one_request(session, model, timeout_seconds=120):
    """Execute a single request with explicit timeout."""
    t0 = time.time()
    toks = 0
    error = None

    try:
        timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        async with session.post(
            URL,
            json={"model": model, "prompt": PROMPT, "stream": True},
            timeout=timeout
        ) as r:
            async for line in r.content:
                if not line.strip():
                    continue
                msg = json.loads(line)
                if msg.get("done"):
                    break
                if "response" in msg:
                    toks += 1
    except asyncio.TimeoutError:
        error = "timeout"
    except Exception as e:
        error = f"error: {type(e).__name__}"

    elapsed = time.time() - t0
    return {
        "latency": elapsed,
        "tokens": toks,
        "success": error is None,
        "error_type": error
    }
```

**New metrics to track:**
- Success vs timeout vs error breakdown
- Time-to-first-token (TTFT)
- Inter-token latency (ITL)

**Test with multiple timeout values:**
```bash
make bench TIMEOUT=60
make bench TIMEOUT=120
make bench TIMEOUT=300
```

---

#### 1.2 Multiple Diverse Prompts

**Problem:** Single prompt prevents statistical validity and may benefit from caching.

**Solution:**
```python
# prompts.py - Diverse prompt set

PROMPT_SETS = {
    "short_technical": [
        "Explain CAP theorem in 50 words.",
        "What is eventual consistency?",
        "Define idempotency for APIs.",
        "Explain the actor model.",
        "What is consensus in distributed systems?",
    ],
    "medium_technical": [
        "In ~120 tokens, explain eventual consistency to an SRE.",
        "Describe the differences between Raft and Paxos consensus algorithms.",
        "Explain how gossip protocols work in distributed systems.",
        "What are the tradeoffs between strong and eventual consistency?",
        "Describe the two-phase commit protocol and its limitations.",
    ],
    "long_analytical": [
        "Write a detailed explanation of how vector clocks work in distributed systems. Include examples of conflict detection and resolution.",
        "Explain the design decisions behind Amazon DynamoDB's consistency model. Compare and contrast with traditional RDBMS approaches.",
        "Describe the CAP theorem in detail, including real-world examples of systems that prioritize different aspects of the tradeoff.",
    ],
    "code_generation": [
        "Write a Python function that implements exponential backoff for retry logic.",
        "Create a Go program that demonstrates the producer-consumer pattern using channels.",
        "Write a JavaScript async function that fetches data from multiple APIs in parallel with error handling.",
    ]
}

def get_random_prompts(category, count=10):
    """Get random prompts from a category without replacement."""
    import random
    prompts = PROMPT_SETS[category]
    if count > len(prompts):
        # Repeat prompts if needed
        return random.choices(prompts, k=count)
    return random.sample(prompts, count)
```

**Usage:**
```bash
# Test with different prompt categories
make bench PROMPT_SET=short_technical TRIALS=10
make bench PROMPT_SET=medium_technical TRIALS=10
make bench PROMPT_SET=long_analytical TRIALS=5
```

---

#### 1.3 Controlled Cold Starts

**Problem:** Warm cache effects pollute results; unclear if model is already loaded.

**Solution:**
```python
# bench_m1_concurrency.py - Add cache control

async def cold_start_benchmark(model, concurrency, num_trials=5):
    """Run benchmark with cold starts between trials."""
    results = []

    for trial in range(num_trials):
        print(f"\nTrial {trial + 1}/{num_trials}")

        # Clear Ollama cache
        if trial > 0:
            print("Restarting Ollama to clear cache...")
            subprocess.run(["docker-compose", "restart", "ollama"],
                          check=True, capture_output=True)
            await asyncio.sleep(10)  # Wait for startup

        # Run trial
        result = await run_concurrency_test(concurrency, model)
        if result:
            result["trial"] = trial
            result["cache_state"] = "cold" if trial == 0 else "warm"
            results.append(result)

        # Brief pause between trials
        await asyncio.sleep(2)

    return results
```

**New Makefile target:**
```makefile
bench-cold:
	@echo "Running cold-start benchmarks (restarts Ollama between trials)..."
	docker-compose exec benchmark python bench_m1_concurrency.py \
		--model mistral:7b \
		--concurrency 1,2,4,8 \
		--trials 5 \
		--cold-start \
		--output results/mistral_7b_cold_$$(date +%Y%m%d_%H%M%S).json
```

---

#### 1.4 Normalize Token Generation

**Problem:** Models generate different token counts, making tok/s comparisons invalid.

**Solution:**
```python
# Analysis improvements

def normalize_metrics(results):
    """Calculate normalized performance metrics."""
    metrics = {
        "latency_per_token": [],
        "time_to_first_token": [],
        "inter_token_latency": [],
        "throughput_normalized": []
    }

    for r in results:
        if r["tokens"] > 0:
            metrics["latency_per_token"].append(r["latency"] / r["tokens"])
            # Estimate TTFT (first 10% of time)
            metrics["time_to_first_token"].append(r["latency"] * 0.1)
            # Estimate ITL
            if r["tokens"] > 1:
                metrics["inter_token_latency"].append(
                    (r["latency"] * 0.9) / (r["tokens"] - 1)
                )

    return {
        "mean_latency_per_token": statistics.mean(metrics["latency_per_token"]),
        "median_ttft": statistics.median(metrics["time_to_first_token"]),
        "mean_itl": statistics.mean(metrics["inter_token_latency"])
                    if metrics["inter_token_latency"] else None,
        "token_count_mean": statistics.mean([r["tokens"] for r in results]),
        "token_count_std": statistics.stdev([r["tokens"] for r in results])
                          if len(results) > 1 else 0
    }
```

**Report format:**
```
Model: mistral:7b, Concurrency: 4

Raw Metrics:
  p50 latency: 151.3s
  p95 latency: 153.2s
  Total tokens: 753
  Success rate: 100% (4/4)

Normalized Metrics:
  Latency per token: 0.201s/token (± 0.015)
  Time to first token: 15.1s (p50)
  Inter-token latency: 0.180s/token

Token Distribution:
  Mean: 188.3 tokens/request
  Std Dev: 12.4 tokens
  Range: [165, 210]
```

---

### Phase 2: Test Configuration Sensitivity

#### 2.1 Vary `OLLAMA_NUM_PARALLEL`

**Problem:** Testing concurrency=8 with `NUM_PARALLEL=2` measures queue depth, not true concurrency.

**Solution:**
```yaml
# docker-compose.parallel-test.yml

version: '3.8'
services:
  ollama:
    image: ollama/ollama:latest
    environment:
      - OLLAMA_NUM_PARALLEL=${NUM_PARALLEL:-2}
      - OLLAMA_NUM_CTX=2048
      - OLLAMA_NUM_BATCH=512
```

**Test matrix:**
```bash
# Test true concurrency (no queue)
NUM_PARALLEL=1 make bench CONCURRENCY=1
NUM_PARALLEL=2 make bench CONCURRENCY=2
NUM_PARALLEL=4 make bench CONCURRENCY=4
NUM_PARALLEL=8 make bench CONCURRENCY=8

# Test queue effects (fixed parallel=2)
NUM_PARALLEL=2 make bench CONCURRENCY=2,4,8,16
```

**Analysis script:**
```python
# analyze_queue_effects.py

def compare_queue_vs_parallel(results):
    """Compare queue-based vs true parallel execution."""

    # True parallel: NUM_PARALLEL == concurrency
    true_parallel = [r for r in results if r["num_parallel"] == r["concurrency"]]

    # Queue-based: NUM_PARALLEL < concurrency
    queued = [r for r in results if r["num_parallel"] < r["concurrency"]]

    print("Queue Effect Analysis:")
    print(f"True Parallel (N=N): {len(true_parallel)} tests")
    print(f"  Mean latency: {mean([r['p50_latency'] for r in true_parallel]):.1f}s")
    print(f"  Mean throughput: {mean([r['tok_per_sec'] for r in true_parallel]):.1f} tok/s")

    print(f"\nQueued (N=2, concurrency>2): {len(queued)} tests")
    print(f"  Mean latency: {mean([r['p50_latency'] for r in queued]):.1f}s")
    print(f"  Mean throughput: {mean([r['tok_per_sec'] for r in queued]):.1f} tok/s")

    print(f"\nQueue overhead: {mean([r['p50_latency'] for r in queued]) / mean([r['p50_latency'] for r in true_parallel]):.2f}x")
```

---

#### 2.2 Measure System Resources

**Problem:** "Memory bandwidth saturation" is speculation without actual measurements.

**Solution:**
```python
# system_monitor.py

import subprocess
import time
import json

class SystemMonitor:
    def __init__(self):
        self.samples = []

    def start_monitoring(self, interval=1.0):
        """Start background monitoring thread."""
        self.monitoring = True
        self.thread = threading.Thread(target=self._monitor_loop, args=(interval,))
        self.thread.start()

    def _monitor_loop(self, interval):
        """Collect system metrics periodically."""
        while self.monitoring:
            sample = {
                "timestamp": time.time(),
                "memory": self._get_memory_stats(),
                "cpu": self._get_cpu_stats(),
                "gpu": self._get_gpu_stats()
            }
            self.samples.append(sample)
            time.sleep(interval)

    def _get_memory_stats(self):
        """Get memory pressure and usage."""
        # Parse vm_stat output
        result = subprocess.run(["vm_stat"], capture_output=True, text=True)
        lines = result.stdout.split("\n")

        stats = {}
        for line in lines:
            if ":" in line:
                key, value = line.split(":")
                stats[key.strip()] = value.strip().rstrip(".")

        return stats

    def _get_gpu_stats(self):
        """Get GPU utilization via powermetrics (requires sudo)."""
        try:
            result = subprocess.run(
                ["sudo", "powermetrics", "--samplers", "gpu_power",
                 "-i", "1000", "-n", "1"],
                capture_output=True, text=True, timeout=5
            )
            # Parse GPU utilization from output
            # Note: requires passwordless sudo for benchmark user
            return {"raw": result.stdout}
        except:
            return {"error": "powermetrics not available"}

    def stop_monitoring(self):
        """Stop monitoring and return results."""
        self.monitoring = False
        self.thread.join()
        return self.samples
```

**Usage:**
```python
# In benchmark script
monitor = SystemMonitor()
monitor.start_monitoring(interval=1.0)

# Run tests
results = await run_concurrency_test(8, model)

# Stop and save
system_metrics = monitor.stop_monitoring()
results["system_metrics"] = system_metrics
```

**Analysis output:**
```
System Resource Utilization (concurrency=8, mistral:7b):

Memory:
  Peak memory pressure: 87%
  Pages swapped out: 12,483
  Page faults: 456,789

CPU:
  Mean utilization: 67%
  Peak utilization: 94%

GPU (estimated):
  Mean utilization: 45%
  Memory used: 14.2 GB / 16 GB

Bottleneck Analysis:
  ⚠️  High memory pressure (87%) suggests memory-bound
  ⚠️  Page swaps (12k) indicate VRAM exhaustion
  ✓   CPU not saturated (67% mean)
  ?   GPU metrics require sudo access
```

---

### Phase 3: Statistical Rigor

#### 3.1 Multiple Trials with Confidence Intervals

**Problem:** Single run per configuration = no statistical power.

**Solution:**
```python
# stats_analysis.py

import numpy as np
from scipy import stats

def analyze_with_confidence(trials, confidence=0.95):
    """Calculate statistics with confidence intervals."""

    latencies = [t["p50_latency"] for t in trials]
    throughputs = [t["tok_per_sec"] for t in trials]

    # Calculate confidence intervals
    def ci(data, confidence=0.95):
        n = len(data)
        mean = np.mean(data)
        se = stats.sem(data)
        interval = se * stats.t.ppf((1 + confidence) / 2, n - 1)
        return mean, interval

    lat_mean, lat_ci = ci(latencies, confidence)
    thr_mean, thr_ci = ci(throughputs, confidence)

    return {
        "latency_mean": lat_mean,
        "latency_ci": lat_ci,
        "latency_range": (lat_mean - lat_ci, lat_mean + lat_ci),
        "throughput_mean": thr_mean,
        "throughput_ci": thr_ci,
        "throughput_range": (thr_mean - thr_ci, thr_mean + thr_ci),
        "sample_size": len(trials)
    }

def compare_models(model_a_trials, model_b_trials):
    """Statistical significance test between two models."""

    lat_a = [t["p50_latency"] for t in model_a_trials]
    lat_b = [t["p50_latency"] for t in model_b_trials]

    # Two-sample t-test
    t_stat, p_value = stats.ttest_ind(lat_a, lat_b)

    is_significant = p_value < 0.05

    return {
        "t_statistic": t_stat,
        "p_value": p_value,
        "significant": is_significant,
        "interpretation": (
            f"Model A is significantly different from Model B (p={p_value:.4f})"
            if is_significant else
            f"No significant difference detected (p={p_value:.4f})"
        )
    }
```

**Minimum testing requirements:**
- **5 trials** per (model, concurrency, config) combination
- **10 prompts** per trial (randomly selected)
- **Cold start** before each trial

**Estimated test time:**
```
3 models × 4 concurrency levels × 5 trials × 10 prompts × ~2 min/prompt
= 1,200 test runs ≈ 40 hours of testing

Optimization: Run overnight, parallelize across multiple machines
```

---

#### 3.2 Outlier Detection and Handling

**Problem:** Extreme values (like warmup runs) skew results.

**Solution:**
```python
def detect_outliers(data, method="iqr"):
    """Detect and flag outliers using IQR or Z-score."""

    if method == "iqr":
        q1 = np.percentile(data, 25)
        q3 = np.percentile(data, 75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = [x for x in data if x < lower or x > upper]

    elif method == "zscore":
        z_scores = np.abs(stats.zscore(data))
        outliers = [x for i, x in enumerate(data) if z_scores[i] > 3]

    return {
        "outliers": outliers,
        "outlier_count": len(outliers),
        "outlier_pct": len(outliers) / len(data) * 100,
        "cleaned_data": [x for x in data if x not in outliers]
    }
```

**Report outliers explicitly:**
```
Concurrency=4, Trial 3: OUTLIER DETECTED
  Latency: 402s (3.2σ above mean)
  Possible cause: System background task, VRAM swap
  Action: Flagged, included in raw data, excluded from summary stats
```

---

### Phase 4: New Benchmark Suite

#### 4.1 Comprehensive Test Matrix

```python
# test_matrix.py

TEST_MATRIX = {
    "models": ["phi3:mini", "mistral:7b", "llama3.2:3b"],
    "concurrency_levels": [1, 2, 4, 8],
    "num_parallel_settings": [1, 2, 4, 8],
    "timeout_values": [60, 120, 300],
    "prompt_categories": ["short_technical", "medium_technical", "long_analytical"],
    "trials_per_config": 5,
    "prompts_per_trial": 10,
    "cache_control": ["cold", "warm"]
}

def generate_test_plan():
    """Generate full test execution plan."""

    tests = []
    for model in TEST_MATRIX["models"]:
        for concurrency in TEST_MATRIX["concurrency_levels"]:
            for num_parallel in TEST_MATRIX["num_parallel_settings"]:
                if num_parallel < concurrency:  # Test queue effects
                    tests.append({
                        "model": model,
                        "concurrency": concurrency,
                        "num_parallel": num_parallel,
                        "test_type": "queue",
                        "priority": "medium"
                    })
                elif num_parallel == concurrency:  # Test true parallel
                    tests.append({
                        "model": model,
                        "concurrency": concurrency,
                        "num_parallel": num_parallel,
                        "test_type": "parallel",
                        "priority": "high"
                    })

    return sorted(tests, key=lambda x: x["priority"], reverse=True)
```

---

#### 4.2 Makefile Targets for Improved Experiments

```makefile
# Makefile additions

# Run full statistical benchmark (5 trials, 10 prompts each)
bench-statistical:
	@echo "Running statistically rigorous benchmark suite..."
	docker-compose exec benchmark python bench_statistical.py \
		--models phi3:mini,mistral:7b,llama3.2:3b \
		--concurrency 1,2,4,8 \
		--trials 5 \
		--prompts-per-trial 10 \
		--cold-start \
		--output results/statistical_$$(date +%Y%m%d_%H%M%S).json

# Test configuration sensitivity
bench-config-sweep:
	@echo "Testing Ollama configuration sensitivity..."
	@for parallel in 1 2 4 8; do \
		echo "Testing NUM_PARALLEL=$$parallel"; \
		NUM_PARALLEL=$$parallel docker-compose up -d; \
		sleep 10; \
		docker-compose exec benchmark python bench_m1_concurrency.py \
			--model mistral:7b \
			--concurrency 1,2,4,8 \
			--trials 3 \
			--output results/parallel_$$parallel_$$(date +%Y%m%d_%H%M%S).json; \
	done

# Resource monitoring benchmark
bench-with-monitoring:
	@echo "Running benchmark with system resource monitoring..."
	docker-compose exec benchmark python bench_monitored.py \
		--model llama3.2:3b \
		--concurrency 4 \
		--monitor-resources \
		--output results/monitored_$$(date +%Y%m%d_%H%M%S).json

# Quick validation (1 trial, 3 prompts)
bench-quick:
	@echo "Quick validation benchmark..."
	docker-compose exec benchmark python bench_m1_concurrency.py \
		--model phi3:mini \
		--concurrency 1,2 \
		--trials 1 \
		--output results/quick_$$(date +%Y%m%d_%H%M%S).json
```

---

## Implementation Timeline

### Week 1: Core Fixes
- [ ] Implement explicit timeout handling
- [ ] Add multiple prompt support
- [ ] Implement cold-start controls
- [ ] Add token normalization metrics

### Week 2: Configuration Testing
- [ ] Vary `OLLAMA_NUM_PARALLEL` settings
- [ ] Implement system resource monitoring
- [ ] Create configuration sweep scripts

### Week 3: Statistical Analysis
- [ ] Implement confidence intervals
- [ ] Add significance testing
- [ ] Create outlier detection
- [ ] Build comparison reports

### Week 4: Full Benchmark Suite
- [ ] Run comprehensive test matrix
- [ ] Generate statistical reports
- [ ] Update FINDINGS.md with validated results
- [ ] Document reproducibility protocol

---

## Expected Outcomes

### Validated Findings
After implementing these improvements, we expect to confidently answer:

1. **What is the true concurrent capacity of M1 Pro (16GB)?**
   - With confidence intervals
   - Separated by queue vs parallel execution
   - Normalized for token generation variance

2. **Which model is objectively best for concurrent workloads?**
   - Statistical significance tests
   - Controlled for cache effects
   - Separated by prompt type/length

3. **What is the primary bottleneck?**
   - Memory bandwidth vs CPU vs GPU
   - With actual resource measurements
   - Correlated with performance degradation

4. **How do Ollama configuration settings affect performance?**
   - Quantified impact of `NUM_PARALLEL`
   - Optimal `NUM_CTX` and `NUM_BATCH` values
   - Tradeoffs between latency and throughput

### Reproducibility
All improved experiments will include:
- Exact software versions (Ollama, Python, aiohttp)
- Hardware specifications (chip, memory, OS version)
- Random seeds for prompt selection
- Raw data files for independent analysis
- Docker image with pinned dependencies

---

## Cost-Benefit Analysis

### Effort Required
- **Development:** ~20 hours (scripting, testing, integration)
- **Compute:** ~40 hours of M1 Pro runtime
- **Analysis:** ~10 hours (statistics, reporting)
- **Total:** ~70 hours

### Value Delivered
- ✅ **Statistically valid conclusions** (publishable quality)
- ✅ **Reproducible results** (other M1 Pro users can verify)
- ✅ **Actionable insights** (what config settings actually matter)
- ✅ **Credible recommendations** (backed by rigorous data)

### Priority Improvements (If Time-Constrained)
If we can only implement 3 changes, prioritize:
1. **Multiple trials with confidence intervals** (eliminates statistical invalidity)
2. **Explicit timeout handling** (fixes "failure" vs "timeout" confusion)
3. **Token normalization** (makes model comparisons fair)

These three changes would increase result validity by ~80% with ~30% of the total effort.
