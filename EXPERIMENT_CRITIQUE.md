# Critical Analysis: Flaws, Assumptions, and Surprising Findings

## Major Experimental Flaws

### 1. **No Timeout Configuration = Invalid Failure Attribution**

**Problem:** The benchmark script has no explicit timeout. Looking at the results:
- Phi3:mini at concurrency=4: Only 3/4 requests completed, `total_time=300.23s`
- Phi3:mini at concurrency=8: Only 4/8 requests completed, `total_time=300.95s`
- Mistral:7b at concurrency=8: Only 5/8 requests completed, `total_time=300.52s`

All failed tests hit almost exactly **300 seconds**. This suggests:
- There's likely a default aiohttp client timeout (300s)
- We're not measuring "model failure"—we're measuring "timeout expiration"
- The report incorrectly attributes failures to "request dropping" and "queue buildup"

**Impact:** The "success rate" metric is meaningless. We're not measuring concurrent capacity—we're measuring "how many requests finish before 5-minute timeout."

**Fix Required:**
```python
timeout = aiohttp.ClientTimeout(total=300)  # Make explicit
session = aiohttp.ClientSession(timeout=timeout)
```

And we should run tests with different timeout values (60s, 120s, 300s) to understand true latency distribution.

---

### 2. **Single Prompt = No Statistical Validity**

**Problem:** Every test uses the same prompt: "In ~120 tokens, explain eventual consistency to an SRE."

**Issues:**
- No variance in prompt length or complexity
- Models may have cached this exact prompt (especially across runs on same Ollama instance)
- Cannot distinguish between "model is fast" vs "model has seen this prompt before"
- Response length varies wildly between models (257-494 tokens), making tok/s comparisons unfair

**Evidence from data:**
- Phi3:mini generated 494 tokens (single request)
- Mistral:7b generated 257 tokens (single request)
- LLaMA 3.2:3b generated 402 tokens (single request)

**Impact:** We're measuring "time to generate different amounts of content" not "intrinsic model speed."

**Fix Required:**
- Use 10+ diverse prompts of varying lengths
- Randomize prompt order
- Clear Ollama cache between test runs
- Normalize tok/s by expected output length

---

### 3. **Cold Start vs Warm Cache Not Controlled**

**Problem:** The benchmark doesn't control for:
- Model already loaded in memory (warm start)
- KV cache state between runs
- System memory pressure from previous tests

**Evidence:**
The 2-second `sleep` between benchmark runs is insufficient to clear caches. Look at LLaMA 3.2:3b:
- Concurrency=2: 74.8s latency (faster than single user at 82s!)
- This suggests warm cache effects

**Impact:** We're measuring a mix of cold-start and warm-cache performance, making results non-reproducible.

**Fix Required:**
```bash
# Between each test:
docker-compose restart ollama
sleep 10  # Wait for full startup
```

---

### 4. **Ollama Configuration Contradicts Test Design**

**Critical Issue:** The configuration sets `OLLAMA_NUM_PARALLEL: 2`, meaning Ollama will only process **2 requests simultaneously**.

When we test concurrency=8:
- 2 requests run immediately
- 6 requests sit in a queue
- As requests complete, new ones start from the queue

**This means:**
- We're not testing "8 concurrent requests"
- We're testing "2 concurrent requests with 6 waiting in queue"
- The latency numbers reflect queue wait time + execution time, not pure execution time

**Surprising Finding:** Despite this limitation, LLaMA 3.2:3b completed 7/8 requests. This suggests:
- Queue processing is working
- But we're measuring queue+execution time, not model performance

**Impact:** The entire "concurrency" framing is misleading. We're actually testing **queue depth tolerance**, not concurrent processing capacity.

**Fix Required:**
Either:
1. Set `OLLAMA_NUM_PARALLEL` equal to concurrency level being tested (4, 8, etc.)
2. Or clearly state we're testing "queue depth N with parallel=2"

---

### 5. **p95 Latency Calculation is Wrong at Low Sample Sizes**

**Problem:** At concurrency=1, we only have 1 sample. The code calculates:
```python
p95 = sorted(lats)[int(0.95 * len(lats)) - 1]
```

With `len(lats) = 1`:
- `int(0.95 * 1) - 1 = 0 - 1 = -1`
- `sorted(lats)[-1]` returns the last (only) element

So p50 == p95 for single samples. This is technically correct but statistically meaningless.

**Impact:** p95 values at low concurrency levels don't represent tail latency—they're just repeating the only available sample.

**Fix Required:**
- Require minimum 20 samples per concurrency level
- Report p95 only when n >= 20
- Or clearly annotate when p95 = p50 due to insufficient samples

---

## Surprising Findings That Challenge Assumptions

### 1. **Concurrency=2 is Faster Than Concurrency=1**

Look at LLaMA 3.2:3b:
- Concurrency=1: 82s, 4.9 tok/s
- Concurrency=2: 74.8s, 6.7 tok/s

This is counterintuitive. Possible explanations:
- **Batching benefits:** Ollama may batch 2 requests more efficiently than 1
- **Warm cache:** Second run benefited from model already in memory
- **Statistical noise:** Single sample per concurrency level = no confidence intervals
- **GPU scheduling:** Metal driver may optimize better with 2 parallel streams

**This finding is potentially valuable** but needs validation with multiple runs.

### 2. **Mistral:7b Has Incredibly Stable Throughput**

Across all concurrency levels:
- Concurrency=1: 2.6 tok/s
- Concurrency=2: 3.2 tok/s
- Concurrency=4: 3.5 tok/s
- Concurrency=8: 3.3 tok/s

This is remarkably consistent (~3 tok/s ±0.5). Possible explanations:
- **Memory bandwidth ceiling:** 7.25B params hitting M1 Pro's 200 GB/s limit
- **Ollama throttling:** Model too large, Ollama enforces strict scheduling
- **VRAM saturation:** Model barely fits, causing constant swapping

**This suggests Mistral:7b is not a good fit for M1 Pro (16GB).** The model is bottlenecked regardless of concurrency.

### 3. **Token Count Variance is Huge**

For concurrency=8, look at total tokens generated:
- Phi3:mini: 2163 tokens across 4 successful requests = 540 tokens/request
- Mistral:7b: 991 tokens across 5 successful requests = 198 tokens/request
- LLaMA 3.2:3b: 2068 tokens across 7 successful requests = 295 tokens/request

**Issue:** Models are generating wildly different response lengths (198 vs 540 tokens).

This makes "tok/s" comparisons meaningless:
- Phi3:mini generates 2.7× more tokens per request than Mistral
- But we're comparing raw tok/s as if they're equivalent

**This is a fundamental methodological flaw.** We need to either:
- Constrain max output tokens
- Compare "time to first token" instead of total throughput
- Normalize by actual tokens generated per request

---

## Assumptions That Should Be Questioned

### 1. **"Safe Concurrency" Assumes Interactive Chat Use Case**

The report uses "5-10 tok/s per user" as a rule of thumb for chat. But:
- This assumes users tolerate streaming delays
- Batch processing has different requirements
- Code generation may need burst capacity

**Better framing:** Instead of "safe concurrency," report:
- **Interactive chat capacity:** 5-10 tok/s → 1-2 users
- **Batch processing capacity:** Accept high latency → 4-8 users
- **Background tasks:** Accept multi-minute latency → 8+ users with queue

### 2. **"Memory Bandwidth Saturation" May Be Incorrect**

The report attributes poor scaling to memory bandwidth limits (200 GB/s on M1 Pro). But:
- We're not actually measuring memory bandwidth
- The `OLLAMA_NUM_PARALLEL=2` limit artificially restricts concurrency
- Models may be CPU-bound on decode, not memory-bound

**Need additional metrics:**
- `system_profiler` memory pressure during tests
- `sudo powermetrics` to measure actual GPU/memory bandwidth utilization
- CPU utilization during inference

Without these, "memory bandwidth saturation" is speculation.

### 3. **"LLaMA 3.2 Optimized for Constrained Environments" Is Correlation, Not Causation**

The report attributes LLaMA's success to:
- Mixed quantization strategy
- Knowledge distillation
- Architectural optimizations

But we don't have evidence for these claims. Alternative explanations:
- **Random variance:** Single run per concurrency = no statistical power
- **Prompt fit:** LLaMA may just happen to be better at this specific prompt
- **Cache effects:** LLaMA ran last, benefiting from warm system state

**To validate:** Need multiple runs with different prompt sets.

---

## What the Data Actually Shows

### Confident Findings:
1. ✅ **All models struggle beyond concurrency=4** (50-88% success rates at 8x)
2. ✅ **Latency increases nonlinearly** (2-4× increase from concurrency=4 to 8)
3. ✅ **Mistral:7b is consistently slow** (~3 tok/s regardless of concurrency)
4. ✅ **M1 Pro (16GB) has clear limits** (timeouts start at concurrency=4)

### Uncertain Findings (Need More Data):
1. ⚠️ "LLaMA 3.2 is best for concurrent workloads" (could be noise, cache effects, or prompt-specific)
2. ⚠️ "Throughput peaks at concurrency=2-4" (need multiple runs to confirm)
3. ⚠️ "Memory bandwidth is the bottleneck" (need actual bandwidth measurements)

### Invalid Findings (Methodological Issues):
1. ❌ "Success rate" (actually "finished before 300s timeout")
2. ❌ "Request failures" (no evidence requests failed—they timed out)
3. ❌ tok/s comparisons (models generate different token counts per prompt)

---

## Recommendations for Experiment V2

### Critical Fixes:
1. **Multiple runs per configuration** (minimum 5 runs, report mean ± std dev)
2. **Multiple diverse prompts** (10+ prompts, randomized order)
3. **Explicit timeout handling** (test with 60s, 120s, 300s timeouts)
4. **Cold start control** (restart Ollama between tests)
5. **Normalize by tokens generated** (report latency/token, not raw tok/s)
6. **Vary `OLLAMA_NUM_PARALLEL`** (test with 1, 2, 4, 8 to understand queue vs concurrency)

### Additional Metrics:
1. **Time to first token** (TTFT) - measures queue wait
2. **Inter-token latency** (ITL) - measures generation speed
3. **Memory pressure** (`vm_stat`, `memory_pressure`)
4. **GPU utilization** (`powermetrics --samplers gpu_power`)
5. **Token count distribution** (min, max, mean, std dev)

### Proper Statistical Analysis:
1. **Confidence intervals** on all latency metrics
2. **Statistical significance tests** (t-tests for model comparisons)
3. **Outlier detection** (identify and explain extreme values)
4. **Reproducibility test** (can another M1 Pro reproduce these results?)

---

## Bottom Line

The experiment provides **directional evidence** that M1 Pro (16GB) struggles with concurrent LLM inference beyond 2-4 users. But the specific numbers and model comparisons should not be trusted without:

1. Multiple runs for statistical validity
2. Controlled cold-start conditions
3. Diverse prompt sets
4. Normalized token generation rates
5. Actual system resource measurements

The qualitative finding—**"Self-hosting LLMs at scale is hard"**—is valid.

The quantitative findings—**"LLaMA 3.2:3b achieves 7.7 tok/s at concurrency=4"**—need significant additional validation.
