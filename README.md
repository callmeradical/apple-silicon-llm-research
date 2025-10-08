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

### Recommended: GPU-Accelerated (Native Ollama)

For best performance on M1/M2 Macs, run natively with Metal GPU:

```bash
# Install Ollama (if not already installed)
# Visit: https://ollama.com/download

# Pull models (one time, ~4-8 GB each)
ollama pull llama3.2:3b
ollama pull mistral:7b
ollama pull phi3:mini

# Run GPU benchmarks
make gamma-quick    # Quick test (~10-15 min)
make gamma-bench    # Full benchmark (~45-60 min)
make gamma-all      # Complete suite with analysis

# Results saved to: results/gamma/
```

See [`docs/setup/gamma_setup.md`](docs/setup/gamma_setup.md) for detailed GPU setup.

### Alternative: Docker (CPU-only, Legacy)

For reproducibility testing or CPU-only environments:

```bash
# Build and start services
make build
make up

# Pull models (one time, ~4-8 GB each)
make pull-models

# Run benchmarks
make bench          # Single model (mistral)
make bench-all      # All models

# Generate comparison plots
make plot

# Cleanup
make down           # Stop services
make clean-all      # Remove everything including models
```

**Note:** Docker runs CPU-only and is ~5-10× slower than native GPU. Only recommended for testing.

## Key Findings

Results from Alpha → Beta → Gamma experiments on M1 Pro (16GB):

### GPU Acceleration Impact (5-10× Speedup)

| Model | CPU (Docker) | GPU (Native) | Speedup |
|-------|-------------|-------------|---------|
| llama3.2:3b | 5.5 tok/s | 29.6 tok/s | **5.4×** |
| mistral:7b | 2.7 tok/s | 25.7 tok/s | **9.5×** |
| phi3:mini | 8.0 tok/s | 43.8 tok/s | **5.5×** |

### What We Learned

- **GPU acceleration is essential** — 5-10× faster than CPU-only
- **Larger models benefit more** — Mistral 7B sees 9.5× speedup vs 5.5× for smaller models
- **Memory is the bottleneck** — Not bandwidth or compute
- **Stability improves with GPU** — Especially for large models (Mistral: 84% → 25% CV)
- **Safe concurrency: 2-4 requests** — On 16GB M1 Pro with GPU

### Performance on M1 Pro (16GB) with GPU

| Model | Throughput | Safe Concurrency | Latency (p50) |
|-------|-----------|------------------|---------------|
| phi3:mini | 43.8 tok/s | 2-4 | 30s |
| mistral:7b | 25.7 tok/s | 2-4 | 16s |
| llama3.2:3b | 29.6 tok/s | 2-4 | 16s |

**Full results:** See [`docs/experiment_complete.md`](docs/experiment_complete.md) and [`docs/findings/beta_vs_gamma.md`](docs/findings/beta_vs_gamma.md)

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

## Repository Structure

```
llama_lab/
├── src/           # Python source code (benchmarks, analysis)
├── docs/          # Documentation (setup, guides, findings)
├── results/       # Benchmark results
└── Makefile       # Automation commands
```

## Documentation

### Getting Started
- [`docs/setup/gamma_setup.md`](docs/setup/gamma_setup.md) - GPU setup guide
- [`docs/setup/enabling_gpu.md`](docs/setup/enabling_gpu.md) - Why GPU matters
- [`docs/guides/benchmarking.md`](docs/guides/benchmarking.md) - How to run benchmarks

### Experiment Results
- [`docs/experiment_complete.md`](docs/experiment_complete.md) - Complete experiment summary
- [`docs/findings/beta_vs_gamma.md`](docs/findings/beta_vs_gamma.md) - CPU vs GPU comparison
- [`docs/findings/scaling_dynamics.md`](docs/findings/scaling_dynamics.md) - Scaling analysis
- [`docs/findings/postmortem.md`](docs/findings/postmortem.md) - Methodological insights

### Reference
- [`docs/guides/troubleshooting.md`](docs/guides/troubleshooting.md) - Common issues
- [`docs/repository_organization.md`](docs/repository_organization.md) - Repository guide
- [`CLAUDE.md`](CLAUDE.md) - Instructions for Claude Code

Run `make help` to see all available commands.
