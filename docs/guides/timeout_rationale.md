# Timeout Configuration Rationale

## Overview

Different benchmark types require different timeout values based on workload characteristics and hardware constraints.

## Timeout Values by Benchmark Type

| Benchmark | Timeout | Rationale |
|-----------|---------|-----------|
| `bench-quick` | 180s (3 min) | Low concurrency (1-2), warm cache expected |
| `bench-improved` | 180s (3 min) | Moderate load, no cold starts, medium prompts |
| `bench-statistical` | 600s (10 min) | Cold starts + high concurrency + mixed prompts |

## Why Statistical Needs 10 Minutes

### 1. Cold Start Overhead
When `--cold-start` is enabled, Ollama restarts between trials:
- Docker container restart: ~5-10s
- Ollama initialization: ~5-10s
- Health check polling: ~2-10s (waits for ready state)
- Model loading from disk: ~10-30s (varies by model size)
- **Total cold start overhead:** 25-60s per trial

### 2. Queue Buildup at High Concurrency

With `OLLAMA_NUM_PARALLEL=2` and concurrency=8:
- 2 requests run immediately
- 6 requests wait in queue
- As requests complete, queue drains sequentially

**Example timeline at concurrency=8:**
```
t=0s:   Request 1,2 start
t=90s:  Request 1 completes, Request 3 starts
t=100s: Request 2 completes, Request 4 starts
t=180s: Request 3 completes, Request 5 starts
t=190s: Request 4 completes, Request 6 starts
t=270s: Request 5 completes, Request 7 starts
t=280s: Request 6 completes, Request 8 starts
t=360s: Request 7 completes
t=370s: Request 8 completes
```

Last request experiences ~370s latency just from queue wait + execution.

### 3. Mixed Prompt Variability

The `mixed` prompt category includes:
- Short technical: 10-20 words → ~30-60s
- Medium technical: 20-40 words → ~60-120s
- Long analytical: 50-100 words → ~120-300s
- Code generation: 15-30 words → ~45-90s

Worst case: Long analytical prompt at concurrency=8 position 8 in queue:
- Queue wait: ~270s
- Cold start: ~30s
- Generation: ~300s
- **Total: 600s**

### 4. M1 Pro Memory Constraints

At high concurrency, M1 Pro (16GB) experiences:
- Memory pressure → swapping
- Page faults slow down inference
- KV cache thrashing adds latency

From alpha results:
- Concurrency=8, p95 latency: 247-251s (without queue effects!)
- Add queue wait: +270s
- Add cold start: +30s
- **Conservative estimate: 550s**

## Timeout Selection Strategy

### For Quick Tests
**Goal:** Catch infrastructure failures, not measure edge cases
**Timeout:** 3× expected median latency
```
Expected p50 at concurrency=2: ~60s
Timeout: 3 × 60s = 180s
```

### For Improved Benchmarks
**Goal:** Statistical confidence without extreme outliers
**Timeout:** 2× expected p95 latency
```
Expected p95 at concurrency=8: ~90s
Timeout: 2 × 90s = 180s
```

### For Statistical Benchmarks
**Goal:** Never timeout a legitimate request
**Timeout:** Worst-case scenario + buffer
```
Worst case: 550s
Buffer: +50s (10%)
Timeout: 600s
```

## Observed Timeout Rates (Alpha)

From original experiments with hidden 300s timeout:

| Model | Concurrency | Timeout Rate | Actual Issue |
|-------|-------------|--------------|--------------|
| phi3:mini | 4 | 25% (1/4) | Real timeout |
| phi3:mini | 8 | 50% (4/8) | Real timeout |
| mistral:7b | 8 | 38% (3/8) | Real timeout |
| llama3.2:3b | 8 | 12% (1/8) | Likely real timeout |

**Analysis:** At 300s timeout, significant failures occurred.
**Conclusion:** 600s timeout for statistical benchmarks is justified.

## When to Adjust Timeouts

### Increase Timeout If:
- ✅ Timeout rate > 10% at any concurrency level
- ✅ Running on slower hardware (e.g., M1 base vs M1 Pro)
- ✅ Using larger models (e.g., 13B, 70B)
- ✅ Longer prompts or larger context windows

### Decrease Timeout If:
- ✅ Running on faster hardware (e.g., M1 Ultra, dedicated GPU)
- ✅ Smaller models or higher quantization
- ✅ Lower concurrency levels
- ✅ Warm cache only (no cold starts)

## Hardware-Specific Recommendations

| Hardware | Quick | Improved | Statistical |
|----------|-------|----------|-------------|
| M1 Base (8GB) | 300s | 360s | 900s |
| M1 Pro (16GB) | 180s | 180s | 600s |
| M1 Max (32GB) | 120s | 120s | 300s |
| M1 Ultra (64GB) | 90s | 90s | 180s |
| RTX 4090 (24GB) | 60s | 90s | 180s |
| A100 (80GB) | 30s | 60s | 120s |

*Note: These are estimates. Validate with actual measurements.*

## Monitoring Timeout Effectiveness

After running benchmarks, check timeout usage:

```bash
# Analyze timeout rates
make analyze

# Look for this in output:
# error_breakdown: {"timeout": N}
```

**Healthy timeout configuration:**
- Timeout rate < 5% at low concurrency (1-2)
- Timeout rate < 10% at high concurrency (8)
- No timeouts at concurrency=1 (indicates misconfiguration)

**Need to increase timeout if:**
- Timeout rate > 10% at any level
- Timeouts occur at concurrency=1 or 2

**Can decrease timeout if:**
- Zero timeouts across all runs
- p95 latency is < 50% of timeout value

## Future Work: Adaptive Timeouts

Potential improvement for gamma experiments:

```python
def calculate_adaptive_timeout(concurrency, model_size, cold_start):
    """Calculate timeout based on workload characteristics."""
    base_timeout = 60  # seconds

    # Scale by concurrency
    concurrency_factor = 1 + (concurrency - 1) * 0.5

    # Scale by model size (GB)
    size_factor = model_size / 4  # 4GB baseline

    # Add cold start overhead
    cold_start_penalty = 60 if cold_start else 0

    timeout = base_timeout * concurrency_factor * size_factor + cold_start_penalty

    # Round to nearest 30s
    return round(timeout / 30) * 30
```

This would automatically adjust timeouts based on workload, reducing spurious failures while avoiding unnecessarily long waits.
