# LLaMA Lab: Concurrency and Caching Experiments

Stress-testing local LLM inference to understand real-world serving constraints.

## Overview

Most LLM demos show one user talking to one model. Real systems don't work that way. This lab measures what happens when a local LLaMA instance handles multiple concurrent users, context reuse, and token streaming.

**The goal**: Show senior leaders what it really takes to serve GenAI at scale — memory limits, caching discipline, load control, and the cost shifts from API spend to ops spend.

## The Experiment

### Hardware & Stack

- **Platform**: Apple M1/M2 MacBook Pro (with notes for GPU scale-up)
- **Models**: phi3:mini, mistral:7b, llama3.2:3b
- **Serving**: Ollama + Python asyncio client
- **Metrics**: latency (p50/p95), tokens/sec, memory footprint

### Test Scenarios

1. **Baseline latency** — Single user, single prompt
2. **Concurrent requests** (N=2–32) — Simulated via asyncio
3. **Context reuse** — Repeated questions in same session vs cold start
4. **KV cache reuse** — Warm vs cold generation
5. **Streaming vs batch decode** — Responsiveness tradeoffs

## Quick Start

```bash
# Build and start services
make build
make up

# Pull models (one time, ~4-8 GB each)
make pull-models

# Run benchmarks
make bench          # Single model (mistral)
make bench-all      # All models

# Generate comparison plots (all models)
make plot

# View logs
make logs

# Cleanup
make down           # Stop services
make clean-all      # Remove everything including models
```

Expected output for concurrency sweep (1, 2, 4, 8 users):
- p50/p95 latency per concurrency level
- Aggregate tokens/sec
- Safe concurrency ceiling per model

## Key Findings

### What We Learned

- **Scaling is mostly vertical** — Memory-bound first, compute-bound second
- **KV cache reuse improves throughput ~3×** for same-session requests
- **Beyond 8 concurrent users**, latency rises nonlinearly (VRAM paging starts)
- **Token streaming** stabilizes perceived latency but hides queue buildup
- **Context truncation** resets efficiency — context management is the new scaling frontier

### Performance on M1/M2

| Model | Tok/s (single) | Safe Concurrency |
|-------|---------------|------------------|
| phi3:mini | Fast | 2-4 |
| mistral:7b | 10-40 | 2-6 |
| llama3.2:3b | Fast | 2-4 |

**Rule of thumb**: Budget 5-10 tok/s per active user. Divide measured tok/s by that to estimate safe concurrency.

## Architecture Insights

| Concern | Local Model | Enterprise Cluster |
|---------|-------------|-------------------|
| Scaling | Vertical (GPU memory) | Horizontal (distributed inference) |
| State | In-memory KV cache | Sharded across sessions |
| Failure | Process crash | Node rotation, health checks |
| Latency mgmt | OS scheduling | Load balancer + microbatching |

## Why This Matters

Running your own model isn't "free." The cost shifts from API spend to ops spend. The concurrency ceiling is set by physics — GPU memory, context size, and cache invalidation.

**Hosting an LLM is not like hosting a website.** It's like hosting thousands of tiny simulations, each with its own short-term memory and probabilistic brain.

SaaS providers charge what they do because they've solved these headaches at scale.

## Next Steps

### For Deeper Experimentation

- Move to a 24GB GPU (e.g., RTX 4090) for higher throughput
- Add request router with batch-first scheduling
- Implement speculative decoding for latency optimization
- Add vector store for RAG experiments (measure added latency)

### What Breaks First

1. **Context too long** — Exceeds KV cache budget
2. **Batch too big** — VRAM exhaustion
3. **num-parallel too high** — Thrashing and queue buildup

## Documentation

See [`docs/`](docs/) for detailed experimental notes and architectural analysis.
