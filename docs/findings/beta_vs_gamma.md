# Beta (CPU) vs Gamma (GPU) Performance Comparison

**Date:** October 8, 2025
**Hardware:** M1 Pro (16GB RAM)
**Configuration:** OLLAMA_NUM_PARALLEL=2, OLLAMA_NUM_CTX=2048

---

## Executive Summary

**GPU acceleration provides 5-10× speedup** across all models, with **Mistral 7B showing the largest improvement (9.5×)**.

| Model | Beta CPU | Gamma GPU | Speedup | Winner |
|-------|----------|-----------|---------|--------|
| **llama3.2:3b** | 5.5 tok/s | 29.6 tok/s | **5.4×** | 🏆 GPU |
| **mistral:7b** | 2.7 tok/s | 25.7 tok/s | **9.5×** | 🏆 GPU |
| **phi3:mini** | 8.0 tok/s | 43.8 tok/s | **5.5×** | 🏆 GPU |

**Key Finding:** Larger models benefit more from GPU acceleration (Mistral 9.5× vs LLaMA/Phi3 5.5×).

---

## Throughput Comparison @ 1x Concurrency

### LLaMA 3.2:3b (3.2B parameters)

| Metric | Beta (CPU) | Gamma (GPU) | Change |
|--------|------------|-------------|--------|
| **Throughput** | 5.5 tok/s | 29.6 tok/s ± 23.7 | **+439%** 🚀 |
| **p50 Latency** | 125.9s | 16.3s ± 8.9s | **-87%** ⚡ |
| **Success Rate** | 100% (5/5) | 100% (5/5) | Equal |
| **Stability** | 42/100 | 49/100 | +7 pts |

**Analysis:**
- GPU provides **5.4× throughput increase**
- Latency drops from 2+ minutes to ~16 seconds
- Slight stability improvement
- Both environments 100% reliable at 1x

---

### Mistral 7B (7.2B parameters)

| Metric | Beta (CPU) | Gamma (GPU) | Change |
|--------|------------|-------------|--------|
| **Throughput** | 2.7 tok/s | 25.7 tok/s ± 4.7 | **+852%** 🚀🚀 |
| **p50 Latency** | 110.2s | 16.3s ± 5.0s | **-85%** ⚡ |
| **Success Rate** | 100% (5/5) | 100% (5/5) | Equal |
| **Stability** | 41/100 | 73/100 | **+32 pts** ✨ |

**Analysis:**
- **Largest speedup: 9.5×**
- GPU especially beneficial for larger models
- **Massive stability improvement** (41 → 73)
- CPU variance was 84% CV, GPU is only 25% CV
- Latency more consistent with GPU

---

### Phi-3 Mini (3.8B parameters)

| Metric | Beta (CPU) | Gamma (GPU) | Change |
|--------|------------|-------------|--------|
| **Throughput** | 8.0 tok/s | 43.8 tok/s ± 6.8 | **+448%** 🚀 |
| **p50 Latency** | 74.0s | 30.4s ± 27.8s | **-59%** |
| **Success Rate** | 100% (5/5) | 80% (4/5) | -20% ⚠️ |
| **Stability** | 68/100 | 48/100 | -20 pts |

**Analysis:**
- **5.5× speedup**
- Fastest absolute throughput (43.8 tok/s)
- **Note:** One trial failed in gamma (4/5 vs 5/5)
- GPU shows higher variance for Phi-3
- Still much faster despite lower stability

---

## Throughput Scaling with Concurrency

### Beta (CPU) - Throughput by Concurrency

| Model | 1x | 2x | 4x | Scaling Pattern |
|-------|----|----|-----|----------------|
| **llama3.2:3b** | 5.5 | 5.7 (+4%) | 6.3 (+15%) | ↗ Improving |
| **mistral:7b** | 2.7 | 3.4 (+26%) | 2.5 (-26%) | ∩ Peak at 2x |
| **phi3:mini** | 8.0 | 9.9 (+24%) | 8.3 (-16%) | ∩ Peak at 2x |

**Beta Pattern:** Only LLaMA scales beyond 2x. Others peak at 2x then degrade.

---

### Gamma (GPU) - Throughput by Concurrency

| Model | 1x | 2x | 4x | Scaling Pattern |
|-------|----|----|-----|----------------|
| **llama3.2:3b** | 29.6 | 30.2 (+2%) | 48.4 (+64%) | ↗ **Accelerating!** |
| **mistral:7b** | 25.7 | 27.6 (+7%) | 27.6 (0%) | ━ Flat |
| **phi3:mini** | 43.8 | 46.4 (+6%) | 39.2 (-16%) | ∩ Peak at 2x |

**Gamma Pattern:**
- **LLaMA 3.2 shows massive scaling at 4x** (+64% over 2x!)
- Mistral hits plateau at 2x (no degradation, but no gain)
- Phi-3 still peaks at 2x like CPU

**Major Insight:** LLaMA 3.2 benefits from GPU batching at high concurrency (CPU: 6.3 tok/s → GPU: 48.4 tok/s = **7.7× speedup at 4x!**)

---

## Success Rates @ 4x Concurrency

| Model | Beta CPU | Gamma GPU | Change |
|-------|----------|-----------|--------|
| **llama3.2:3b** | 100% (20/20) | 100% (20/20) | Equal ✅ |
| **mistral:7b** | 80% (16/20) | 100% (20/20) | **+20%** ✨ |
| **phi3:mini** | 95% (19/20) | 93% (14/15) | Similar |

**Analysis:**
- **GPU improves Mistral reliability** (80% → 100%)
- LLaMA perfect on both
- Phi-3 similar reliability

---

## Stability Analysis

### Coefficient of Variation (Lower = More Stable)

**@ 1x Concurrency:**

| Model | Beta CPU | Gamma GPU | Improvement |
|-------|----------|-----------|-------------|
| **llama3.2:3b** | 62.3% | 43.9% | ✅ +29% |
| **mistral:7b** | **84.4%** | **24.9%** | ✅✅ **+70%** |
| **phi3:mini** | 33.6% | 57.5% | ❌ -42% |

**@ 4x Concurrency:**

| Model | Beta CPU | Gamma GPU | Improvement |
|-------|----------|-----------|-------------|
| **llama3.2:3b** | 16.7% | 22.6% | ~ Similar |
| **mistral:7b** | 34.4% | **11.5%** | ✅ +67% |
| **phi3:mini** | 18.3% | 29.8% | ~ Similar |

**Key Findings:**
- **Mistral shows massive stability improvement with GPU** (especially at 1x)
- LLaMA similar variance on both
- Phi-3 actually more variable on GPU (unexpected)

---

## Latency Analysis

### p50 Latency @ 1x Concurrency

| Model | Beta CPU | Gamma GPU | Reduction |
|-------|----------|-----------|-----------|
| **llama3.2:3b** | 125.9s | 16.3s | **-87%** |
| **mistral:7b** | 110.2s | 16.3s | **-85%** |
| **phi3:mini** | 74.0s | 30.4s | **-59%** |

**Average latency reduction: -77%**

All models respond 5-10× faster with GPU.

---

### Latency Scaling with Concurrency

**Beta (CPU):**
```
LLaMA:   126s → 91s → 219s  (gets worse at 4x)
Mistral: 110s → 253s → 356s (much worse)
Phi-3:   74s → 81s → 158s   (doubles at 4x)
```

**Gamma (GPU):**
```
LLaMA:   16s → 38s → 36s    (stable!)
Mistral: 16s → 26s → 38s    (graceful)
Phi-3:   30s → 38s → 41s    (gradual)
```

**Finding:** GPU shows **graceful degradation** vs CPU's exponential increase.

---

## Cost-Benefit Analysis

### Time Savings

**For 1000 tokens generated:**

| Model | Beta CPU Time | Gamma GPU Time | Time Saved |
|-------|--------------|----------------|------------|
| **llama3.2:3b** | 182s (3.0 min) | 34s (0.6 min) | **148s** |
| **mistral:7b** | 370s (6.2 min) | 39s (0.7 min) | **331s** |
| **phi3:mini** | 125s (2.1 min) | 23s (0.4 min) | **102s** |

**For typical workload (10,000 tokens/day):**

| Model | Beta CPU | Gamma GPU | Daily Time Saved |
|-------|----------|-----------|------------------|
| **llama3.2:3b** | 30.3 min | 5.6 min | **24.7 min** |
| **mistral:7b** | 61.7 min | 6.5 min | **55.2 min** |
| **phi3:mini** | 20.8 min | 3.8 min | **17.0 min** |

**Mistral users save nearly an hour per day with GPU!**

---

### Hardware Utilization

**Beta (CPU only):**
- CPU: Unknown (not measured)
- GPU: 0% (unused)
- Memory: 16GB (with swap at 4x)

**Gamma (GPU accelerated):**
- CPU: Minimal (GPU does heavy lifting)
- GPU: Metal active (confirmed in logs)
- Memory: 16GB (better utilization)

**Efficiency gain:** GPU does matrix ops much faster than CPU, freeing CPU for other tasks.

---

## Bottleneck Identification

### Beta (CPU) Bottlenecks

**@ 1x Concurrency:**
- Memory bandwidth: 17-25% utilized (not saturated)
- CPU: Likely bottleneck (but not measured)
- Inference: CPU-bound matrix operations

**@ 4x Concurrency:**
- Memory: Swap thrashing (especially Mistral)
- Queue depth: OLLAMA_NUM_PARALLEL=2 limits true parallelism
- CPU: Shared across requests

---

### Gamma (GPU) Bottlenecks

**@ 1x Concurrency:**
- GPU: Efficient matrix operations
- Memory: Unified architecture benefits
- **Bottleneck:** Model loading time (variance)

**@ 4x Concurrency:**
- GPU: Batching efficiency (LLaMA benefits, others don't)
- Memory: Still adequate (no swap)
- **Bottleneck:** GPU compute for smaller models, queue management for Mistral

---

## Unexpected Findings

### 1. LLaMA 3.2 Scales Better with GPU

**Beta CPU @ 4x:** 6.3 tok/s
**Gamma GPU @ 4x:** 48.4 tok/s
**Scaling:** 7.7× (vs 5.4× at 1x)

**Hypothesis:** LLaMA's architecture benefits from GPU batching more than others.

---

### 2. Mistral Becomes Most Stable with GPU

**Beta:** 84% CV (most variable)
**Gamma:** 25% CV (most stable)

**Why:** CPU struggled with large model (14.4GB), GPU handles it efficiently.

---

### 3. Phi-3 Gets Less Stable with GPU

**Beta:** 34% CV
**Gamma:** 58% CV

**Why:** Unknown. Possibly thermal throttling or GPU scheduling issues with small fast model.

---

### 4. GPU Doesn't Eliminate Concurrency Degradation

**Expected:** GPU would scale linearly with concurrency.
**Reality:** Phi-3 and Mistral still peak at 2x, only LLaMA improves at 4x.

**Reason:** OLLAMA_NUM_PARALLEL=2 still limits true parallelism, creating queue depth.

---

## Production Recommendations

### For Maximum Throughput
**Use Phi-3 Mini with GPU @ 2x concurrency**
- 46.4 tok/s (highest)
- 100% reliable
- Low latency (~38s p50)

### For Large Models
**Use Mistral 7B with GPU @ 2x-4x concurrency**
- 27.6 tok/s (10× faster than CPU)
- 100% reliable at both 2x and 4x
- Excellent stability (11% CV at 4x)

### For Best Scaling
**Use LLaMA 3.2:3b with GPU @ 4x concurrency**
- 48.4 tok/s (highest at 4x)
- 100% reliable
- Unique scaling characteristics

### General Rule
**Always use native Ollama with GPU on macOS:**
- 5-10× faster than Docker CPU
- Better stability (especially for large models)
- Graceful degradation under load
- Lower latency
- No additional cost (uses existing hardware)

---

## Docker (CPU) vs Native (GPU) Decision Matrix

| Scenario | Use Docker (CPU) | Use Native (GPU) |
|----------|------------------|------------------|
| **Development/Testing** | ✅ Reproducible env | ✅ Fast iteration |
| **Production** | ❌ Too slow | ✅ **Always** |
| **Batch Processing** | ❌ Wasteful | ✅ 5-10× faster |
| **Multi-user API** | ❌ Can't handle load | ✅ Required |
| **Research/Benchmarks** | ✅ Controlled env | ✅ Real performance |
| **Cost Sensitivity** | ❌ Wastes time | ✅ Free speedup |

**Recommendation:** Use native GPU for everything except reproducibility testing.

---

## Next Experiments

### High Priority

1. **Test OLLAMA_NUM_PARALLEL=4 or 8 with GPU**
   - Hypothesis: GPU can handle more true parallelism than CPU
   - Expected: Higher throughput at 4x+ concurrency

2. **Measure actual GPU utilization**
   - Run with: `sudo powermetrics --samplers gpu_power`
   - Question: Is GPU saturated or underutilized?

3. **Test different quantizations**
   - int8, int4 models use less memory
   - Hypothesis: Enable higher concurrency

### Medium Priority

4. **Long-running stability test**
   - Run 24-hour continuous inference
   - Check for memory leaks, thermal throttling
   - Measure sustained throughput

5. **Context window scaling**
   - Test OLLAMA_NUM_CTX=4096, 8192
   - Hypothesis: Larger context hits memory limits sooner

### Low Priority

6. **Multi-model comparison**
   - Test other LLaMA variants (7B, 13B)
   - Test other Phi variants
   - Find optimal model size for M1 Pro

---

## Conclusions

### What We Learned

1. ✅ **GPU provides 5-10× speedup** across all models
2. ✅ **Larger models benefit more** (Mistral: 9.5× vs others: 5.5×)
3. ✅ **GPU improves stability** (especially Mistral: 84% → 25% CV)
4. ✅ **Scaling dynamics change with GPU** (LLaMA improves at 4x)
5. ⚠️ **GPU doesn't eliminate all bottlenecks** (queue depth still matters)

### Validation of Hypotheses

**Hypothesis:** GPU is 5-6× faster
**Result:** ✅ Confirmed (5.4-9.5× depending on model)

**Hypothesis:** GPU changes scaling characteristics
**Result:** ✅ Partially confirmed (LLaMA scales better, others similar)

**Hypothesis:** Memory bandwidth is still the bottleneck
**Result:** ❓ Unclear - GPU efficient but some variance remains

### Production Impact

**For users on M1 Pro:**
- Native Ollama is **mandatory** for production use
- Docker is **only** for testing/reproducibility
- Expect **5-10× improvement** in real-world usage

**For this research:**
- Beta (CPU) results remain valid for understanding Docker limitations
- Gamma (GPU) results show true M1 Pro capabilities
- Combined insights show importance of GPU acceleration

---

## Files Generated

```
results/gamma/
├── llama3_2_3b_merged_20251008_090336.json
├── mistral_7b_merged_20251008_090336.json
└── phi3_mini_merged_20251008_090336.json

results/ (beta)
├── llama3_2_3b_statistical_merged_20251008_015308.json
├── mistral_7b_statistical_merged_20251008_015308.json
└── phi3_mini_statistical_merged_20251008_015308.json
```

**Total data:** 30 trials (5 per model × 3 models × 2 environments)
**Runtime:** Beta: ~4 hours (CPU), Gamma: ~1 hour (GPU)
**Speedup even in benchmarking:** 4× faster to complete same experiment!
