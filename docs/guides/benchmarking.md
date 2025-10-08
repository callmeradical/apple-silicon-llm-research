# Improved Benchmarks Guide

This guide explains how to use the improved benchmark suite that addresses the methodological issues identified in the initial experiments.

## What's New

The improved benchmark suite includes:

1. **Explicit Timeout Handling** - Distinguishes timeouts from errors
2. **Multiple Trials** - Statistical validity with confidence intervals
3. **Diverse Prompts** - 50+ prompts across 5 categories
4. **Token Normalization** - Fair comparisons via latency/token metrics
5. **Cold Start Control** - Restart Ollama between trials
6. **Statistical Analysis** - Confidence intervals, t-tests, outlier detection
7. **System Monitoring** - Track CPU, memory, swap activity

## Quick Start

### 1. Rebuild Docker Image

```bash
make build
make up
```

### 2. Run Quick Validation

```bash
# Fast test on all models (1 trial each, 2 concurrency levels, ~15-20 minutes)
make bench-quick
```

### 3. Run Improved Benchmark

```bash
# All 3 models, 5 trials, 4 concurrency levels (~1.5-2 hours)
make bench-improved
```

### 4. Run Full Statistical Suite

```bash
# All 3 models, 5 trials each, with cold starts (~3-4 hours)
make bench-statistical

# Merge individual trial files into combined results
make merge-trials
```

### 5. Analyze Results

```bash
# Statistical analysis with confidence intervals
make analyze
```

### 6. Generate Plots

```bash
# Comparison visualizations
make plot
```

## Benchmark Targets

### `make bench-quick`

**Purpose:** Fast validation test across all models
**Duration:** ~15-20 minutes
**Configuration:**
- Models: phi3:mini, mistral:7b, llama3.2:3b
- Concurrency: 1, 2
- Trials: 1 per model
- Timeout: 180s (3 minutes per request)
- Prompts: 5 per trial

**Use when:**
- Testing infrastructure changes
- Validating setup after rebuild
- Quick smoke tests across all models
- Verifying all models are loaded correctly

### `make bench-improved`

**Purpose:** All models with statistical rigor (no cold starts)
**Duration:** ~1.5-2 hours
**Configuration:**
- Models: phi3:mini, mistral:7b, llama3.2:3b
- Concurrency: 1, 2, 4, 8
- Trials: 5 per model
- Timeout: 180s
- Prompts: 20 per trial (medium_technical category)
- Cold starts: No (faster iteration)

**Use when:**
- Comparing all models with confidence intervals
- Testing configuration changes across models
- Need statistical rigor without cold start overhead

### `make bench-statistical`

**Purpose:** Full suite with cold starts (highest rigor)
**Duration:** ~3-4 hours
**Configuration:**
- Models: phi3:mini, mistral:7b, llama3.2:3b
- Concurrency: 1, 2, 4, 8
- Trials: 5 per model
- Timeout: 600s (10 minutes per request)
- Prompts: 20 per trial (mixed categories)
- Cold starts: Yes (restarts Ollama between trials)

**Use when:**
- Comprehensive model comparison
- Publication-quality results
- Need highest statistical confidence
- Eliminating cache effects is critical

**Note:** The generous 10-minute timeout accounts for:
- Cold start overhead (model loading)
- M1 Pro hardware limitations
- High concurrency queue buildup
- Longer prompts from mixed categories

## Understanding Results

### Output Files

Results are saved as JSON in `results/` with this structure:

```json
{
  "timestamp": "2025-10-07T...",
  "model": "mistral:7b",
  "configuration": {
    "concurrency_levels": [1, 2, 4, 8],
    "trials": 5,
    "timeout_seconds": 120,
    "prompt_category": "mixed",
    "cold_start": true
  },
  "results": [
    {
      "concurrency": 1,
      "trial": 1,
      "p50_latency": 98.5,
      "p95_latency": 98.5,
      "tok_per_sec": 2.6,
      "successful_requests": 1,
      "failed_requests": 0,
      "error_breakdown": {},
      "latency_per_token": 0.201,
      "mean_ttft": 9.8
    }
  ],
  "summary": {
    "1": {"mean_p50": 97.2, "mean_p95": 97.5, "mean_tok_per_sec": 2.7}
  }
}
```

### Key Metrics

| Metric | Description | Interpretation |
|--------|-------------|----------------|
| **p50_latency** | Median request latency | Typical user experience |
| **p95_latency** | 95th percentile latency | Worst-case user experience |
| **tok_per_sec** | Total throughput | System capacity |
| **latency_per_token** | Normalized latency | Fair model comparison |
| **mean_ttft** | Time to first token | Perceived responsiveness |
| **error_breakdown** | Failures by type | Timeout vs error analysis |

### Statistical Analysis Output

Running `make analyze` produces:

```
STATISTICAL ANALYSIS REPORT
================================================================================
Model: mistral:7b
Concurrency Level: 4
--------------------------------------------------------------------------------
Trials: 5

p50 Latency:
  Mean: 151.3s ± 2.4s
  95% CI: [148.9s, 153.7s]

Throughput:
  Mean: 3.5 tok/s ± 0.3
  95% CI: [3.2, 3.8] tok/s

Variability:
  Coefficient of Variation: 8.2%
  Stability Score: 92/100
```

**Interpreting Confidence Intervals:**
- Narrow CI (± 2-5%) → High confidence, stable performance
- Wide CI (± 20%+) → High variance, need more trials

**Interpreting Stability Score:**
- 90-100: Excellent (low variance)
- 70-89: Good (moderate variance)
- <70: Poor (high variance, need investigation)

## Prompt Categories

The benchmark uses 5 prompt categories:

### short_technical
- Length: ~10-20 words
- Example: "Explain CAP theorem in 50 words."
- **Use for:** Testing raw inference speed

### medium_technical
- Length: ~20-40 words
- Example: "In ~120 tokens, explain eventual consistency to an SRE."
- **Use for:** Balanced workload testing

### long_analytical
- Length: ~50-100 words
- Example: "Write a detailed explanation of how vector clocks work..."
- **Use for:** Testing context handling

### code_generation
- Length: ~15-30 words
- Example: "Write a Python function that implements exponential backoff..."
- **Use for:** Testing structured output generation

### explanation
- Length: ~15-25 words
- Example: "Explain how HTTPS works to a developer who only knows HTTP."
- **Use for:** Testing natural language generation

### mixed
- **Use for:** Representative workload across all categories

## Configuration Options

### Ollama Settings (docker-compose.yml)

```bash
# Adjust concurrency
OLLAMA_NUM_PARALLEL=4 make up

# Adjust context window
OLLAMA_NUM_CTX=4096 make up

# Adjust batch size
OLLAMA_NUM_BATCH=1024 make up
```

### Benchmark Parameters

```bash
# Run with custom timeout
docker-compose exec benchmark python bench_improved.py \
  --model llama3.2:3b \
  --timeout 180

# Run with specific prompts
docker-compose exec benchmark python bench_improved.py \
  --model phi3:mini \
  --prompt-category code_generation \
  --prompts-per-trial 10

# Run without cold starts (faster)
docker-compose exec benchmark python bench_improved.py \
  --model mistral:7b \
  --trials 3
  # (omit --cold-start flag)
```

## Troubleshooting

### "All requests timed out"

**Cause:** Timeout too short for hardware or model
**Solution:**
```bash
# Increase timeout
docker-compose exec benchmark python bench_improved.py \
  --timeout 300  # 5 minutes
```

### "Ollama restart failed"

**Cause:** Cold start feature requires docker-compose access
**Solution:**
```bash
# Run without cold starts
docker-compose exec benchmark python bench_improved.py \
  --trials 5
  # (no --cold-start flag)
```

### "scipy not available"

**Cause:** Requirements not installed
**Solution:**
```bash
# Rebuild Docker image
make build
```

### High variance in results

**Cause:** Background processes, warm cache effects
**Solution:**
```bash
# Use cold starts and more trials
make bench-statistical

# Or manually:
docker-compose exec benchmark python bench_improved.py \
  --trials 10 \
  --cold-start
```

## Comparing Results

### Compare Two Models

```python
from stats_analysis import compare_benchmark_files

comparison = compare_benchmark_files(
    "results/phi3_mini_statistical_*.json",
    "results/llama3_2_3b_statistical_*.json",
    metric="p50_latency"
)

print(comparison)
```

Output:
```json
{
  "model_a": "phi3:mini",
  "model_b": "llama3.2:3b",
  "metric": "p50_latency",
  "comparisons_by_concurrency": {
    "4": {
      "t_statistic": 2.45,
      "p_value": 0.0312,
      "significant_at_0.05": true,
      "interpretation": "Model A is significantly different from Model B (p=0.0312)"
    }
  }
}
```

## Best Practices

### For Development

```bash
# Quick iteration
make bench-quick

# Single model deep dive
make bench-improved
```

### For Publication

```bash
# Full statistical rigor
make bench-statistical

# Multiple independent runs
for i in {1..3}; do
  make bench-statistical
  sleep 300  # Cool down between runs
done

# Analyze all runs
python stats_analysis.py results/*_statistical_*.json
```

### For Configuration Tuning

```bash
# Test different OLLAMA_NUM_PARALLEL settings
for parallel in 1 2 4 8; do
  OLLAMA_NUM_PARALLEL=$parallel docker-compose up -d
  sleep 10
  make bench-improved
  make down
done
```

## Next Steps

1. **Run quick validation:**
   ```bash
   make bench-quick
   ```

2. **If successful, run improved benchmark:**
   ```bash
   make bench-improved
   ```

3. **Analyze results:**
   ```bash
   make analyze
   ```

4. **For comprehensive testing:**
   ```bash
   make bench-statistical  # Run overnight
   ```

5. **Generate final report:**
   ```bash
   make analyze
   make plot
   ```
