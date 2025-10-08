# Critical Analysis Gap: CPU/GPU Utilization Not Measured

**Date:** October 8, 2025
**Status:** 🔴 **HYPOTHESIS UNVALIDATED**

---

## The Problem

Throughout our analysis, we've repeatedly claimed:

> "Memory bandwidth is the bottleneck, not CPU or GPU"

**But we never actually measured CPU or GPU utilization during the benchmarks.**

This is a **critical gap** in our methodology. We made assumptions based on:
1. Theoretical calculations about memory bandwidth
2. Observed throughput patterns
3. Common knowledge about LLM inference

**We did not empirically validate that CPU/GPU are underutilized.**

---

## What We Assumed (But Didn't Prove)

### Assumption 1: CPU is Not the Bottleneck

**Our reasoning:**
```python
# M1 Pro has 10 cores (8 performance + 2 efficiency)
# Ollama uses CPU for inference (not GPU in default config)
# With 2 concurrent requests, only 2-3 cores should be saturated
# Therefore: CPU should have headroom
```

**But we didn't measure:**
- Actual CPU utilization per core
- Whether Ollama is single-threaded or multi-threaded per request
- CPU frequency scaling (boost vs throttling)
- System load from background processes

**Possible reality:**
```
Scenario A (our assumption): CPU @ 40% utilization → memory-bound ✓
Scenario B (not measured): CPU @ 95% utilization → compute-bound ✗
```

---

### Assumption 2: GPU is Not Used

**Our reasoning:**
```
# Ollama on macOS defaults to CPU inference
# Metal backend exists but may not be enabled
# We never explicitly configured GPU usage
```

**But we didn't measure:**
- GPU utilization during inference
- Whether Metal acceleration is active
- Memory allocation (CPU vs GPU)

**Possible reality:**
```
Scenario A (our assumption): GPU @ 0% → not relevant ✓
Scenario B (not measured): GPU @ 80% → GPU-bound ✗
```

---

### Assumption 3: Memory Bandwidth is the Bottleneck

**Our calculation:**
```python
# Observed throughput: 2.7 tok/s for Mistral 7B @ 1x
# Model size: 14.4 GB
# Bandwidth used: 14.4 GB × 2.7 tok/s = 38.9 GB/s

# Theoretical max: 200 GB/s
# Utilization: 38.9 / 200 = 19.4%
```

**Our conclusion:** "Only 19% bandwidth utilized, so not memory-bound"

**But wait - that contradicts our hypothesis!**

If we're only using 19% of memory bandwidth, then **memory is NOT the bottleneck**.

**Alternative explanations:**
1. **CPU is the bottleneck** - can't feed memory controller fast enough
2. **Single-threaded bottleneck** - Ollama serializes inference per request
3. **Latency-bound, not bandwidth-bound** - random access patterns hit latency wall
4. **I/O bottleneck** - disk reads (model loading), network overhead (localhost)

---

## What Our Monitoring Tool Could Tell Us

We have `system_monitor.py` that tracks:

```python
# What it measures:
- CPU utilization (user%, sys%, idle%)
- Memory pressure (active, wired, free pages)
- Swap activity (pages in/out)

# What it CAN'T measure (without sudo):
- GPU utilization (requires powermetrics)
- Memory bandwidth utilization (requires performance counters)
- CPU frequency scaling (requires powermetrics)
- Per-process CPU breakdown (requires root for some metrics)
```

**But we never integrated it into benchmarks!**

---

## Evidence We Do Have (Indirect)

### 1. Throughput Doesn't Scale Linearly

```
Observed @ 2x concurrency:
- Phi-3: 8.0 → 9.9 tok/s (+24%)
- Mistral: 2.7 → 3.4 tok/s (+26%)
- LLaMA: 5.5 → 5.7 tok/s (+4%)

Expected if memory-bound: ~2× throughput (linear scaling)
Expected if CPU-bound: <1.5× throughput (Amdahl's law)
```

**Interpretation:**
- All models show sub-linear scaling
- Suggests **some** shared resource contention
- Could be memory, could be CPU, could be both

**Doesn't prove which is the bottleneck.**

---

### 2. Large Models Degrade Faster

```
Mistral 7B (14.4 GB):
  1x → 2x: +26% throughput
  2x → 4x: -26% throughput (degradation!)

LLaMA 3.2 (6.4 GB):
  1x → 2x: +4% throughput
  2x → 4x: +15% throughput (continues scaling)
```

**Interpretation:**
- Larger models hit a wall earlier
- Consistent with memory pressure (swap thrashing)
- Also consistent with cache pollution (L2/L3 eviction)

**Suggestive of memory constraint, but not proof.**

---

### 3. High Variance at Low Concurrency

```
Mistral @ 1x: 84% coefficient of variation
- Some trials: 71s (fast)
- Some trials: 313s (slow - 4.4× slower)
```

**Possible causes:**
1. Cold start (model load from disk) → I/O bound
2. Memory eviction → memory bound
3. CPU throttling → CPU bound
4. Background processes → shared resource contention

**Can't distinguish without instrumentation.**

---

## What We Need to Measure

### Experiment: Instrument Existing Benchmarks

**Goal:** Retrofit `system_monitor.py` into `bench_improved.py`

```python
# In bench_improved.py
from system_monitor import SystemMonitor

async def run_concurrency_test(...):
    # Start monitoring
    monitor = SystemMonitor()
    monitor.start_monitoring(interval=1.0)

    # Run benchmark
    results = await asyncio.gather(...)

    # Stop monitoring
    samples = monitor.stop_monitoring()
    summary = monitor.get_summary()

    # Include in results
    result["system_monitoring"] = summary

    return result
```

**What this tells us:**
- ✅ CPU utilization during inference
- ✅ Memory pressure trends
- ✅ Swap activity (indicator of memory exhaustion)
- ❌ GPU utilization (needs powermetrics with sudo)
- ❌ Memory bandwidth (needs performance counters)

---

### Experiment: Controlled CPU Utilization Test

**Goal:** Prove whether CPU is saturated

**Method:**
```bash
# Limit Ollama to 1 CPU core
docker-compose exec ollama taskset -c 0 ollama serve

# Run benchmark
docker-compose exec benchmark python bench_improved.py \
  --model llama3.2:3b --concurrency 1 --trials 5

# Compare to unlimited CPU
docker-compose exec ollama ollama serve  # All cores

docker-compose exec benchmark python bench_improved.py \
  --model llama3.2:3b --concurrency 1 --trials 5
```

**Expected results:**
- If CPU-bound: 1-core much slower than all-cores
- If memory-bound: No significant difference

---

### Experiment: Check GPU Utilization

**Goal:** Determine if Metal GPU acceleration is active

**Method 1: Check Ollama logs**
```bash
docker-compose logs ollama | grep -i "metal\|gpu\|acceleration"
```

**Method 2: Monitor GPU during inference**
```bash
# On macOS (requires sudo)
sudo powermetrics --samplers gpu_power -i 1000 -n 60
```

**Expected:**
- If GPU active: Power usage spikes during inference
- If CPU-only: GPU power remains idle

---

### Experiment: Memory Bandwidth Direct Measurement

**Goal:** Actually measure memory bandwidth, not infer it

**Method:** Use `perf` (Linux) or `instruments` (macOS)

```bash
# macOS (requires Xcode)
instruments -t "System Trace" -D trace.trace \
  docker-compose exec benchmark python bench_improved.py ...

# Analyze memory bandwidth in trace file
```

**Alternative:** Synthetic memory bandwidth test

```bash
# Use sysbench or similar
sysbench memory --memory-block-size=1M --memory-total-size=100G run
```

**Compare:**
- Theoretical max: 200 GB/s
- Sysbench result: ~180 GB/s (accounting for overhead)
- LLM inference: ??? GB/s (need to measure)

---

## Implications for Our Findings

### If CPU is Actually the Bottleneck

**Then our conclusions change:**

❌ "Memory bandwidth is the bottleneck"
✅ "CPU compute is the bottleneck"

**Recommendations would shift:**
- Don't upgrade to more RAM (won't help)
- Don't scale horizontally (same CPU limit per machine)
- DO optimize CPU usage (quantization, kernel optimization)
- DO use GPU acceleration (Metal, CUDA)

---

### If Memory Latency (Not Bandwidth) is the Bottleneck

**Then our analysis is incomplete:**

We assumed bandwidth-bound:
```
Throughput = Bandwidth / Model_Size
```

But could be latency-bound:
```
Throughput = 1 / (Latency_Per_Access × Accesses_Per_Token)
```

**Difference:**
- Bandwidth-bound: Sequential reads are fast
- Latency-bound: Random reads are slow

**LLM attention is random access** (KV cache lookups), so latency matters more than bandwidth.

**Implication:** Faster memory (higher MHz) may help more than more memory channels.

---

### If We're Actually I/O Bound

**Cold start variance suggests:**
- Model loading from disk takes 30-100s (observed in some trials)
- SSD read bandwidth: ~3 GB/s
- 14 GB model / 3 GB/s = 4.7s theoretical load time
- Observed: Up to 100s in some trials

**Possible causes:**
1. Docker volume overhead
2. macOS file system caching
3. Memory eviction forcing re-load

**Test:** Pre-load model, then run benchmark immediately
```bash
# Warm up
docker-compose exec benchmark python -c "import ollama; ollama.generate('mistral:7b', 'test')"

# Now benchmark (should be fast)
docker-compose exec benchmark python bench_improved.py ...
```

---

## Action Items

### High Priority: Add Basic Instrumentation

```python
# 1. Integrate system_monitor.py into bench_improved.py
# 2. Re-run benchmarks with monitoring
# 3. Analyze CPU/memory trends

Expected effort: 2 hours
Expected insight: High (will confirm/reject bottleneck hypothesis)
```

---

### Medium Priority: GPU Check

```bash
# 1. Check if Metal is enabled
docker-compose exec ollama env | grep OLLAMA

# 2. Monitor GPU during inference
sudo powermetrics --samplers gpu_power -i 1000 > gpu_log.txt &
docker-compose exec benchmark python bench_improved.py ...
killall powermetrics

# 3. Analyze gpu_log.txt for activity

Expected effort: 1 hour
Expected insight: Medium (eliminates GPU as variable)
```

---

### Low Priority: Direct Bandwidth Measurement

```bash
# Use specialized tools to measure actual bandwidth
# Compare to theoretical maximum
# Correlate with throughput

Expected effort: 4 hours (complex setup)
Expected insight: High (definitive answer on bandwidth)
```

---

## Recommendation

**YES, we need to prove CPU/GPU aren't the bottleneck.**

Our current findings rest on an **unvalidated assumption**. The analysis is logically sound but empirically incomplete.

**Minimum viable validation:**

1. **Re-run 3 benchmarks with system_monitor.py integrated:**
   - Phi-3 @ 2x concurrency (5 trials)
   - Mistral @ 1x concurrency (5 trials)
   - LLaMA @ 2x concurrency (5 trials)

2. **Analyze CPU utilization:**
   - If CPU < 60%: Memory-bound hypothesis supported ✓
   - If CPU > 80%: Memory-bound hypothesis rejected ✗

3. **Check GPU utilization:**
   - Quick check: `docker-compose logs ollama | grep -i metal`
   - If Metal enabled, need deeper investigation

**Estimated time:** 3-4 hours total (1 hour coding, 2-3 hours running benchmarks)

**Value:** Validates or invalidates core assumption underlying all findings

---

## Current Status

**Hypothesis:** "Memory bandwidth is the bottleneck"

**Evidence:**
- ✅ Theoretical calculation (model size × throughput)
- ✅ Scaling patterns (larger models degrade faster)
- ✅ Failure modes (timeouts at high concurrency)
- ❌ **Direct CPU measurement** (missing)
- ❌ **Direct GPU measurement** (missing)
- ❌ **Direct memory bandwidth measurement** (missing)

**Confidence:** 🟡 **Medium** (70% - directionally likely correct, but unproven)

**Next step:** Add instrumentation, re-run subset of benchmarks, validate assumption.

---

## The Honest Answer

**Question:** "Do we need to prove that CPU/GPU aren't the bottleneck?"

**Answer:** **Yes.**

We made a reasonable, informed hypothesis based on:
- Common knowledge (LLMs are typically memory-bound)
- Theoretical analysis (model size vs bandwidth)
- Observed patterns (large models fail first)

**But we did not empirically validate it.**

In science, **assumed ≠ proven**.

For this to be rigorous research (not just educated guesswork), we need to:
1. Instrument the benchmarks
2. Measure actual resource utilization
3. Confirm (or reject) our hypothesis

**The good news:** We built the tool (`system_monitor.py`), we just never used it. Retrofitting should be straightforward.

**The bad news:** We may discover our core assumption is wrong, requiring re-interpretation of all findings.

**The right move:** Measure now, before publishing or making recommendations based on unvalidated assumptions.
