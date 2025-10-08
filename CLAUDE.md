# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an experimental lab for benchmarking local LLM inference under concurrent load. The project explores the operational reality of serving language models locally, focusing on concurrency limits, KV cache reuse, context management, and real-world scaling constraints.

**Key insight**: This is about measuring production-level serving costs and constraints, not just single-user inference demos.

## Development Stack

- **Runtime**: Ollama (using Metal via llama.cpp on Apple Silicon)
- **Models**:
  - `phi3:mini` (fast, lightweight)
  - `mistral:7b` (baseline, 7B parameters)
  - `llama3.2:3b` (lightweight LLaMA variant)
- **Client**: Python asyncio harness using aiohttp to hit Ollama's HTTP API
- **Primary Platform**: M1/M2 MacBook Pro (with guidance for GPU scale-up)

## Common Commands

All commands use Docker via `docker-compose`. Run `make help` to see all available commands.

### Setup

```bash
make build        # Build Docker images
make up           # Start all services (ollama + benchmark)
make pull-models  # Download all benchmark models (one time)
```

### Benchmarking

```bash
make bench        # Run concurrency benchmark on mistral (default)
make bench-all    # Run benchmarks on all models (phi3, mistral, llama3)
make plot         # Generate comparison plots from all benchmark results
```

Results are saved to `results/` with timestamps. `make plot` generates comparison charts:
- `throughput_comparison.png` - All models' tokens/sec vs concurrency
- `p50_latency_comparison.png` - p50 latency comparison across models
- `p95_latency_comparison.png` - p95 latency comparison across models

You can also plot a single result file:
```bash
docker-compose exec benchmark python src/plot_results.py results/model_name.json
```

### Management

```bash
make logs         # Show Ollama service logs (Ctrl+C to exit)
make down         # Stop all services
make clean        # Stop services and remove containers
make clean-all    # Stop services, remove containers AND volumes (deletes models)
```

### Ollama Configuration

Edit environment variables in `docker-compose.yml`:
```yaml
environment:
  - OLLAMA_NUM_PARALLEL=2    # Increase to 3-4 for higher concurrency
  - OLLAMA_NUM_CTX=2048      # Keep KV cache small for concurrency
  - OLLAMA_NUM_BATCH=512     # Increase if stable; reduce if latency spikes
```

After config changes: `make down && make up`

## Benchmark Experiments

The project focuses on these measurement scenarios:

1. **Baseline throughput** per model and quantization level
2. **Concurrency sweep** (1, 2, 4, 8 concurrent users) measuring p50/p95 latency and aggregate tok/s
3. **Context length impact** (1k vs 2k vs 4k) on latency and stability
4. **Streaming on/off** and perceived latency differences
5. **KV cache reuse**: same-session follow-ups vs cold start

## Architecture Insights

- **Scaling direction**: Vertical first (memory-bound), then horizontal
- **Performance bottlenecks**: GPU memory, KV cache size, context window
- **Safe concurrency rule**: Divide measured tok/s by 5-10 tok/s per user budget
- **Breaking points**: Context too long, batch too big, num-parallel too high

## Expected Performance (M1/M2)

- **Phi-3 mini Q4**: Very responsive, safe concurrency 2-4
- **Mistral 7B Q4**: ~10-40 tok/s single stream, safe concurrency 2-6
- **Llama 3 8B Q4**: Slower, single user or light concurrency only

## Key Technical Concepts

- **KV cache reuse**: Improves throughput ~3× for same-session requests
- **Context truncation**: Resets efficiency; context management is critical for scaling
- **Token streaming**: Stabilizes user-perceived latency but can hide queue buildup
- **VRAM paging**: Starts beyond ~8 concurrent users, causing nonlinear latency rise
