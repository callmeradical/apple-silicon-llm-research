# Experiment Changelog

This document tracks the evolution of our LLM concurrency experiments across branches.

## Branch: alpha (Initial Experiment)

**Date:** October 7, 2025
**Status:** Complete, with identified flaws
**Results:** See `FINDINGS.md` and `EXPERIMENT_CRITIQUE.md`

### Configuration
- **Models:** phi3:mini, mistral:7b, llama3.2:3b
- **Concurrency:** 1, 2, 4, 8
- **Trials:** 1 per configuration
- **Prompts:** Single prompt repeated
- **Timeout:** Implicit (300s default)
- **Ollama Config:** `NUM_PARALLEL=2`, `NUM_CTX=2048`, `NUM_BATCH=512`

### Key Findings
- LLaMA 3.2:3b performed best (88% success at 8x concurrency)
- Mistral:7b showed stable but slow throughput (~3 tok/s)
- Phi3:mini had highest failure rate (50% at 8x concurrency)
- M1 Pro (16GB) safe concurrency: 1-2 users per model

### Critical Issues Identified
1. ❌ **Hidden 300s timeout** - All failures hit exactly 300s
2. ❌ **Single prompt** - No statistical validity
3. ❌ **No cold start control** - Warm cache effects pollute results
4. ❌ **Ollama NUM_PARALLEL=2** - Testing queue depth, not true concurrency
5. ❌ **Invalid token/s comparisons** - Models generate different token counts

### Conclusions
- ✅ Directional evidence: M1 Pro struggles beyond 2-4 concurrent users
- ❌ Specific numbers unreliable without statistical rigor
- ✅ Qualitative finding valid: "Self-hosting at scale is hard"

---

## Branch: beta (Improved Experiments)

**Date:** October 7, 2025
**Status:** In progress
**Implementation:** Complete, awaiting validation runs

### Major Improvements

#### 1. Explicit Timeout Handling
- **Before:** Implicit 300s timeout masked as "failures"
- **After:** Configurable timeout (60s, 120s, 300s)
- **Tracking:** Separate timeout vs error vs success
- **New metrics:** Time-to-first-token (TTFT), inter-token latency (ITL)

#### 2. Multiple Trials with Statistical Analysis
- **Before:** 1 trial per config (no variance estimate)
- **After:** 5+ trials per config with confidence intervals
- **Analysis:** t-tests, outlier detection, stability scores
- **Tools:** `stats_analysis.py` with scipy

#### 3. Diverse Prompt Sets
- **Before:** Single prompt: "In ~120 tokens, explain eventual consistency..."
- **After:** 50+ prompts across 5 categories
- **Categories:**
  - short_technical (10-20 words)
  - medium_technical (20-40 words)
  - long_analytical (50-100 words)
  - code_generation (15-30 words)
  - explanation (15-25 words)
  - mixed (representative workload)
- **Randomization:** Per-trial prompt selection

#### 4. Token Normalization
- **Before:** Raw tok/s comparison (unfair - models generate different amounts)
- **After:** Latency per token, normalized throughput
- **Example:**
  - Phi3: 540 tokens/request @ 8.8 tok/s
  - Mistral: 198 tokens/request @ 2.6 tok/s
  - Normalized: Phi3 = 0.062s/tok, Mistral = 0.201s/tok

#### 5. Cold Start Control
- **Before:** 2-second sleep between tests (insufficient)
- **After:** `docker-compose restart ollama` between trials
- **Purpose:** Eliminate warm cache bias
- **Tracking:** Label each trial as "cold" or "warm"

#### 6. System Resource Monitoring
- **New tool:** `system_monitor.py`
- **Metrics:**
  - Memory pressure (via `vm_stat`)
  - CPU utilization (via `top`)
  - Swap activity (pages/sec)
  - Bottleneck diagnosis
- **Output:** Resource summary with bottleneck analysis

#### 7. Configurable Ollama Settings
- **Before:** Hardcoded `NUM_PARALLEL=2`
- **After:** Environment variables with defaults
- **Configurable:**
  ```yaml
  OLLAMA_NUM_PARALLEL=${OLLAMA_NUM_PARALLEL:-2}
  OLLAMA_NUM_CTX=${OLLAMA_NUM_CTX:-2048}
  OLLAMA_NUM_BATCH=${OLLAMA_NUM_BATCH:-512}
  OLLAMA_KEEP_ALIVE=${OLLAMA_KEEP_ALIVE:-5m}
  OLLAMA_MAX_LOADED_MODELS=${OLLAMA_MAX_LOADED_MODELS:-1}
  ```

### New Benchmark Suite

#### Quick Validation (`make bench-quick`)
- Duration: ~5 minutes
- Trials: 1
- Concurrency: 1, 2
- Purpose: Infrastructure validation

#### Improved Benchmark (`make bench-improved`)
- Duration: ~30 minutes
- Trials: 5
- Concurrency: 1, 2, 4, 8
- Prompts: 20 per trial (medium_technical)
- Purpose: Single model deep dive

#### Statistical Benchmark (`make bench-statistical`)
- Duration: ~3-4 hours
- Trials: 5 per model
- Models: All 3
- Concurrency: 1, 2, 4, 8
- Timeout: 600s (10 minutes)
- Prompts: 20 per trial (mixed)
- Cold starts: Yes
- Purpose: Publication-quality comparison

**Why 10-minute timeout?**
- Cold starts add 10-30s overhead per trial
- High concurrency (8x) with queue can cause 4-5 minute waits
- Mixed prompts include longer analytical prompts
- M1 Pro (16GB) is memory-constrained at high load

### New Analysis Tools

#### Statistical Analysis (`make analyze`)
- Confidence intervals (95%)
- Two-sample t-tests
- Outlier detection (IQR, Z-score)
- Coefficient of variation
- Stability scores

#### Comparison Plots (`make plot`)
- Same as alpha (throughput, p50, p95 comparisons)
- Now with error bars from multiple trials

### Expected Outcomes

With beta improvements, we expect to answer:

1. **True concurrent capacity with confidence intervals**
   - Example: "M1 Pro supports 1.8 ± 0.3 users (95% CI: [1.5, 2.1])"

2. **Statistically significant model comparisons**
   - Example: "LLaMA 3.2:3b is significantly faster than Phi3:mini at concurrency=4 (p=0.031)"

3. **Identified bottlenecks with evidence**
   - Example: "Memory pressure peaks at 87% during concurrency=8, with 12k page swaps"

4. **Configuration sensitivity analysis**
   - Example: "Increasing NUM_PARALLEL from 2 to 4 improves throughput by 15% (p=0.042)"

### Files Added (beta)

```
bench_improved.py           # Improved benchmark script
prompts.py                  # Diverse prompt sets
stats_analysis.py          # Statistical analysis tools
system_monitor.py          # Resource monitoring
docs/experiment_improvements.md    # Implementation plan
docs/improved_benchmarks_guide.md  # User guide
docs/experiment_changelog.md       # This file
```

### Files Modified (beta)

```
requirements.txt           # Added numpy, scipy
Dockerfile                 # Copy new scripts
docker-compose.yml         # Configurable env vars
Makefile                   # New benchmark targets
```

### Backward Compatibility

- ✅ Original benchmarks still available: `make bench`, `make bench-all`
- ✅ Old results preserved in `results/`
- ✅ Original scripts (`bench_m1_concurrency.py`) unchanged
- ✅ Documentation separated: `FINDINGS.md` (alpha) vs improved guides (beta)

---

## Comparison: Alpha vs Beta

| Aspect | Alpha | Beta |
|--------|-------|------|
| **Trials** | 1 | 5+ |
| **Prompts** | 1 (repeated) | 50+ (diverse) |
| **Timeout** | Hidden (300s) | Explicit (configurable) |
| **Cold starts** | No control | Ollama restart between trials |
| **Token normalization** | Raw tok/s | Latency/token |
| **Statistics** | None | CI, t-tests, outliers |
| **System monitoring** | None | CPU, memory, swap |
| **Duration** | ~30 min | ~3 hours (full suite) |
| **Confidence** | Low | High |

---

## Future Iterations

### Potential: gamma (Advanced Analysis)

Ideas for future experiments:

1. **Multi-machine testing**
   - M1 Pro vs M1 Max vs M2 Max
   - Validate hardware scaling assumptions

2. **Extended concurrency**
   - Test 16, 32, 64 concurrent users
   - Find true breaking point

3. **Different quantization levels**
   - Q4 vs Q5 vs Q8 vs FP16
   - Tradeoff analysis

4. **Context window sweep**
   - 512, 1024, 2048, 4096, 8192 tokens
   - Memory vs performance

5. **Streaming vs non-streaming**
   - Measure TTFT impact
   - Queue behavior differences

6. **RAG workloads**
   - Add vector store lookups
   - Measure end-to-end latency

7. **Multi-turn conversations**
   - Session state overhead
   - KV cache reuse benefits

### Potential: delta (Production Simulation)

Full production environment:

1. **Load balancer** (nginx)
2. **Multiple Ollama instances**
3. **Request queueing** (Redis)
4. **Rate limiting**
5. **Monitoring stack** (Prometheus + Grafana)
6. **Realistic traffic patterns** (Poisson distribution)

---

## Branch Strategy

- **main:** Stable, documented results
- **alpha:** Initial experiment (merged to main)
- **beta:** Improved experiments (current)
- **gamma:** Future advanced analysis
- **delta:** Future production simulation

Each branch should have:
- Updated `FINDINGS.md` or equivalent
- Results in `results/` with branch prefix
- Documentation in `docs/`
- Tagged releases for reproducibility

---

## Reproducibility Notes

### Alpha Results
- Commit: [git hash]
- Docker image: `llama_lab:alpha`
- Results: `results/*_20251007_*.json`
- Hardware: MacBook Pro M1 Pro, 16GB

### Beta Results
- Commit: [git hash - pending]
- Docker image: `llama_lab:beta`
- Results: `results/*_statistical_*.json` (pending)
- Hardware: MacBook Pro M1 Pro, 16GB

---

## Validation Checklist (Beta)

Before merging beta to main:

- [ ] Run `make bench-quick` successfully
- [ ] Run `make bench-improved` on one model
- [ ] Run `make bench-statistical` on all models
- [ ] Verify `make analyze` produces confidence intervals
- [ ] Verify `make plot` generates comparison charts
- [ ] Document any new hardware-specific issues
- [ ] Update CLAUDE.md with beta commands
- [ ] Update README.md with beta workflow
- [ ] Compare beta vs alpha results for consistency
- [ ] Write summary of validated findings

---

## Questions for Future Investigation

From beta experiments, we aim to answer:

1. How much do confidence intervals narrow with 10 trials vs 5?
2. What is the optimal NUM_PARALLEL setting for each model?
3. Does prompt category significantly affect performance?
4. Is the "concurrency=2 faster than concurrency=1" finding reproducible?
5. What is the actual memory bandwidth utilization during inference?
6. Can we predict safe concurrency from single-user metrics?
7. How much variance comes from Ollama vs the model itself?

These questions will guide gamma experiments.
