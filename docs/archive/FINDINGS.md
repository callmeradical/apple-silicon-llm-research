# Running LLaMA Locally: Concurrency and Caching Experiments

**Experiment Date:** October 7, 2025
**Platform:** MacBook Pro (M1 Pro, 16 GB unified memory)
**GPU:** Apple M1 Pro with Metal 3 support
**Runtime:** Ollama (Metal via llama.cpp)

## Executive Summary

We stress-tested three local LLM models under concurrent load to understand real-world serving constraints. The findings reveal that **local LLM serving is fundamentally memory-bound**, with throughput degrading nonlinearly as concurrency increases beyond safe limits. These results demonstrate why hosting production LLMs requires more than just GPU access—it demands sophisticated resource management, load balancing, and infrastructure investment.

**Key Takeaway:** Running your own model isn't "free." The cost shifts from API spend to ops complexity. The physics of GPU memory, context windows, and cache invalidation set hard concurrency ceilings that can't be solved with better code.

---

## Test Configuration

### Models Tested

#### Phi-3-mini (phi3:mini)
- **Developer:** Microsoft
- **Parameters:** 3.8B (dense decoder-only Transformer)
- **Context Length:** 4,096 tokens
- **Training:** 4.9T tokens on 512 H100-80G GPUs
- **Quantization:** Q4 (via Ollama)
- **Design Focus:** Memory/compute constrained environments, reasoning capabilities
- **Key Feature:** Competitive performance to larger models in math, logic, and code generation

#### Mistral 7B Instruct v0.3 (mistral:7b)
- **Developer:** Mistral AI
- **Parameters:** 7.25B
- **Context Length:** 32,768 tokens (extended vocabulary)
- **Base Format:** BF16
- **Quantization:** Q4 (via Ollama)
- **Design Focus:** Instruction following, function calling
- **Key Feature:** Supports function calling and tool integration
- **License:** Apache 2.0

#### LLaMA 3.2 3B (llama3.2:3b)
- **Developer:** Meta
- **Parameters:** 3.21B (optimized transformer architecture)
- **Context Length:** 128,000 tokens
- **Training Data:** Public online data (cutoff December 2023)
- **Quantization:** 4-bit groupwise for weights, 8-bit dynamic for activations (via Ollama)
- **Design Focus:** Mobile and constrained environments, multilingual support (8 languages)
- **Key Feature:** Incorporates knowledge distillation from larger LLaMA 3.1 models
- **License:** LLaMA 3.2 Community License

### Workload
- **Prompt:** "In ~120 tokens, explain eventual consistency to an SRE."
- **Concurrency Levels:** 1, 2, 4, 8 simultaneous requests
- **Implementation:** Python asyncio with aiohttp hitting Ollama's streaming API
- **Metrics:** p50/p95 latency, tokens per second, success rate

### Ollama Configuration
```yaml
OLLAMA_NUM_PARALLEL: 2      # Safe concurrency limit
OLLAMA_NUM_CTX: 2048        # Context window
OLLAMA_NUM_BATCH: 512       # Batch size
```

---

## Experimental Results

### Phi3:mini Performance

| Concurrency | p50 Latency | p95 Latency | Tok/s | Success Rate |
|-------------|-------------|-------------|-------|--------------|
| 1           | 56.4s       | 56.4s       | 8.8   | 100% (1/1)   |
| 2           | 89.2s       | 81.8s       | 11.7  | 100% (2/2)   |
| 4           | 95.4s       | 95.4s       | 4.9   | 75% (3/4)    |
| 8           | 222.5s      | 247.7s      | 7.2   | 50% (4/8)    |

**Analysis:** Phi3:mini shows strong single-user performance but begins dropping requests at concurrency=4. At 8 concurrent users, only 50% of requests completed, with p95 latency exceeding 4 minutes—unacceptable for production. The 4k token context window and dense decoder architecture may contribute to memory pressure under concurrent load.

### Mistral:7b Performance

| Concurrency | p50 Latency | p95 Latency | Tok/s | Success Rate |
|-------------|-------------|-------------|-------|--------------|
| 1           | 98.0s       | 98.0s       | 2.6   | 100% (1/1)   |
| 2           | 109.3s      | 105.7s      | 3.2   | 100% (2/2)   |
| 4           | 151.3s      | 153.2s      | 3.5   | 100% (4/4)   |
| 8           | 155.7s      | 223.7s      | 3.3   | 63% (5/8)    |

**Analysis:** Mistral:7b demonstrates the most stable throughput across concurrency levels (~3 tok/s), but pays for this with consistently high latency. The model handled concurrency=4 without dropping requests, but at 8 concurrent users, 38% of requests timed out. With 7.25B parameters (2x larger than competitors), the model trades speed for capacity. Its 32k token context window provides flexibility but increases memory footprint.

### LLaMA 3.2:3b Performance

| Concurrency | p50 Latency | p95 Latency | Tok/s | Success Rate |
|-------------|-------------|-------------|-------|--------------|
| 1           | 82.0s       | 82.0s       | 4.9   | 100% (1/1)   |
| 2           | 74.8s       | 73.7s       | 6.7   | 100% (2/2)   |
| 4           | 111.1s      | 146.5s      | 7.7   | 100% (4/4)   |
| 8           | 173.9s      | 251.4s      | 6.9   | 88% (7/8)    |

**Analysis:** LLaMA 3.2:3b emerged as the most balanced model. It maintained 100% success rate through concurrency=4 with the highest throughput (7.7 tok/s). At concurrency=8, it completed 88% of requests—better than the competition—though p95 latency degraded to over 4 minutes. Meta's focus on "mobile and constrained environments" shows: the model's mixed quantization strategy (4-bit weights, 8-bit activations) and knowledge distillation from larger models appear to optimize for concurrent inference on limited hardware.

---

## Key Observations

### 1. Throughput Does Not Scale Linearly

All three models showed **sublinear or negative throughput scaling** beyond concurrency=2:

- **Phi3:mini:** Peaked at 11.7 tok/s (concurrency=2), dropped to 4.9 tok/s at concurrency=4
- **Mistral:7b:** Plateaued at ~3.3 tok/s across all concurrency levels
- **LLaMA 3.2:3b:** Best performer, peaked at 7.7 tok/s (concurrency=4)

**Why:** Memory bandwidth saturation. The M1 Pro has 16GB of unified memory shared between CPU and GPU, with ~200 GB/s bandwidth. As concurrency increases, the system spends more time swapping KV caches and context windows in unified memory, reducing effective compute time. Higher-end chips (M1 Max: ~400 GB/s, M1 Ultra: ~800 GB/s) have more headroom.

### 2. Request Failures Spike Beyond Safe Concurrency

| Model | Safe Concurrency | Failure Rate @ 8x |
|-------|------------------|-------------------|
| phi3:mini | 2 | 50% |
| mistral:7b | 4 | 38% |
| llama3.2:3b | 4-6 | 12% |

**Why:** Ollama's `OLLAMA_NUM_PARALLEL=2` setting enforces a queue. Requests beyond this limit wait in the queue until earlier requests complete or the timeout (300s) is reached. High concurrency causes queue buildup and timeout-induced failures.

### 3. Latency Variance Explodes Under Load

At concurrency=1, p95 latency ≈ p50 latency (predictable performance).
At concurrency=8, p95 latency is 1.1-1.5× higher than p50 (high variance).

**Example (LLaMA 3.2:3b @ 8x):**
- p50: 173.9s
- p95: 251.4s (45% slower)

**Why:** Queue thrashing and VRAM paging. Some requests hit a warm cache; others trigger cold-start cache misses or get starved by earlier requests.

### 4. Smaller Models Don't Always Win

Despite having similar parameter counts (3.8B vs 3.2B), **phi3:mini performed worse than llama3.2:3b** under load:

- Phi3 dropped 50% of requests at 8x concurrency
- LLaMA 3.2 dropped only 12% of requests at 8x concurrency

**Why:** Architecture matters more than parameter count. Key differences:
- **Context window:** LLaMA 3.2 supports 128k tokens vs Phi-3's 4k tokens
- **Quantization strategy:** LLaMA 3.2 uses mixed 4-bit/8-bit quantization optimized for constrained environments
- **Knowledge distillation:** LLaMA 3.2 incorporates logits from larger models during pretraining, potentially improving inference efficiency
- **KV cache efficiency:** LLaMA 3.2's architecture appears better optimized for memory access patterns

"Smaller parameter count" doesn't automatically mean "faster under load"—architectural optimizations matter significantly.

### 5. The 5-10 Tok/s Per User Budget Holds

Industry rule of thumb: budget **5-10 tok/s per active user** for chat workloads.

Applying this to our results:

| Model | Peak Tok/s | Safe Users (5 tok/s budget) | Safe Users (10 tok/s budget) |
|-------|------------|------------------------------|------------------------------|
| phi3:mini | 11.7 | 2 | 1 |
| mistral:7b | 3.5 | <1 | <1 |
| llama3.2:3b | 7.7 | 1-2 | <1 |

**Conclusion:** On M1 Pro (16GB) with Ollama defaults, **you can reliably serve 1-2 concurrent users per model instance.** Systems with more unified memory (32GB+) or higher memory bandwidth (M1 Max/Ultra) may support 3-4 users before hitting the same constraints.

---

## Architectural Implications

### What Breaks First

1. **VRAM exhaustion** — Context windows + KV cache exceed available memory
2. **Queue buildup** — `num-parallel` limit causes cascading delays
3. **Memory thrashing** — Swapping between system RAM and GPU memory kills throughput
4. **Request timeouts** — Queue delays exceed client timeout thresholds

### The Scaling Cliff

Our experiments show a **hard concurrency wall** between 4-8 users:

- **Below 4 users:** Performance degrades gracefully
- **At 8 users:** Request failures spike, latency becomes unpredictable

This isn't a software problem. It's **physics**:
- GPU memory bandwidth: fixed
- Context window size: fixed
- KV cache size: grows with context
- Batch size: constrained by VRAM

### Local vs. Enterprise Comparison

| Concern | Local Model (This Experiment) | Enterprise Cluster |
|---------|-------------------------------|-------------------|
| **Scaling** | Vertical (limited by single GPU) | Horizontal (distributed inference) |
| **State** | In-memory KV cache | Sharded across sessions |
| **Failure Mode** | Process crash / OOM | Node rotation, health checks |
| **Latency Mgmt** | OS scheduling + queue | Load balancer + microbatching |
| **Observability** | Ad hoc logging | Centralized metrics, tracing |
| **Cost** | $0 API cost, high ops burden | API cost + managed infrastructure |

**Key Insight:** SaaS providers (OpenAI, Anthropic) charge what they do because they've solved these problems at scale with:
- Speculative decoding
- Dynamic batching
- Multi-node inference
- Context caching strategies
- Sophisticated routing and failover

---

## Recommendations for Production

### If You Must Self-Host

1. **Budget for 1-2 users per model instance** on M1 Pro (16GB). Higher-end chips (M1 Max/Ultra, M2 Max/Ultra) with more memory bandwidth may support 3-4 users.
2. **Use a load balancer** with request queuing and circuit breakers
3. **Implement request timeouts** (30-60s) to prevent queue buildup
4. **Monitor memory pressure** — kill and restart on VRAM exhaustion
5. **Use smaller context windows** (1024-2048 tokens) to preserve VRAM
6. **Scale horizontally** with multiple model replicas behind a router

### When to Use SaaS Instead

- **Concurrency > 10 users**
- **Latency SLA < 10s**
- **Uptime requirement > 99%**
- **Budget for on-call ops team < budget for API costs**

SaaS LLM providers have already paid the R&D and infrastructure costs to solve these problems. For most use cases, **API calls are cheaper than self-hosting** once you factor in:
- GPU hardware amortization
- Engineering time for infrastructure
- On-call operations burden
- Failure recovery complexity

---

## What We Learned

### For Engineering Teams

- **Hosting an LLM is not like hosting a website.** It's like hosting thousands of tiny simulations, each with its own short-term memory and probabilistic brain.
- **Concurrency ceilings are set by physics**, not software. Better code can't fix memory bandwidth limits.
- **Request queuing is your enemy at scale.** Without sophisticated batching, queues cause cascading delays.

### For Leadership

- **"Free" local hosting has hidden costs:** GPU depreciation, ops complexity, on-call burden, and opportunity cost of engineering time.
- **Safe concurrency on commodity hardware is 1-2 users.** Serving 100 concurrent users requires distributed infrastructure.
- **SaaS providers charge for infrastructure complexity**, not just compute. Their prices reflect the cost of solving the problems we encountered in this experiment.

---

## Conclusion

Our experiments on M1 Pro (16GB) confirm that **local LLM inference is viable for development and low-concurrency use cases** (1-4 users), but **quickly becomes impractical for production workloads** without significant infrastructure investment.

The three models tested showed consistent behavior:
- ✅ Single-user performance is acceptable (though slow)
- ⚠️ Concurrency 2-4 is manageable with degraded latency
- ❌ Concurrency 8+ causes request failures and unpredictable latency

**The takeaway for senior leadership:** Self-hosting LLMs shifts costs from API spend to infrastructure, operations, and engineering time. For most organizations, **the break-even point heavily favors SaaS** once concurrency, reliability, and ops burden are factored in.

**The takeaway for engineers:** If you're running local LLMs, budget for 1-2 concurrent users per instance, monitor memory pressure religiously, and prepare to scale horizontally with load balancing. There are no shortcuts around the physics of GPU memory.

---

## Appendix: Reproduction

All experiment code, configuration, and raw data are available in this repository:

```bash
# Setup
make build && make up
make pull-models

# Run benchmarks
make bench-all

# Generate plots
make plot
```

Raw results: `results/*.json`
Comparison charts: `results/*_comparison.png`
