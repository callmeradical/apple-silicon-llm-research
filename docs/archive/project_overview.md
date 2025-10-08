# Draft Outline: “Running LLaMA Locally: Concurrency and Caching Experiments”

## TL;DR

Most LLM demos show one user talking to one model. Real systems don’t work that
way. I stress-tested a local LLaMA instance under concurrent load to understand
how it handles multiple users, context reuse, and token streaming. The findings
show what it really takes to serve GenAI at scale.

## Why This Experiment

Senior leaders often underestimate the cost of serving AI, not training it.
Even a modest LLaMA-2 model demands massive memory, caching discipline, and
load control to serve concurrent requests without latency spikes or OOM kills.

This post is the lab note version — measuring, not theorizing.

## The Setup

- Hardware: Apple M2 Max / RTX 4090 / A100 comparison
- Model: LLaMA-3-8B (quantized + gguf)
- Serving Stack: ollama + Python client + FastAPI harness
- Metrics: latency, tokens/sec, GPU utilization, memory footprint

(Show diagram: user threads → FastAPI → Ollama → model weights in VRAM + KV cache)

## Test Scenarios

1. Baseline latency – Single user, single prompt.
2. Concurrent requests (N=2–32) – Simulated via asyncio / locust.
3. Context reuse – Repeated questions in same session vs cold start.
4. KV cache reuse – Warm vs cold generation.
5. Streaming vs batch decode – Tradeoffs in responsiveness.

(You’ll show token throughput vs concurrency in a simple matplotlib chart.)

## Key Observations

• Scaling is mostly vertical — memory-bound first, compute-bound second.
• KV cache reuse improves throughput ~3× for same-session requests.
• Beyond 8 concurrent users, latency rises nonlinearly (VRAM paging starts).
• Token streaming stabilizes user-perceived latency but hides queue buildup.
• Context truncation resets efficiency — context management is the new scaling frontier.

## Architectural Takeaways

- Concern Local Model Enterprise Cluster
- Scaling Vertical (GPU memory) Horizontal (distributed inference)
- State In-memory KV cache Sharded across sessions
- Failure Process crash Node rotation, health checks
- Latency mgmt OS scheduling Load balancer + microbatching
- Logging & metrics Ad hoc Centralized observability stack

## Why It Matters

Running your own model isn’t “free.” The cost just shifts from API spend to ops
spend. The concurrency ceiling is set by physics — GPU memory, context size,
and cache invalidation. SaaS providers charge what they do because they’ve
solved these headaches at scale.

This is what I want execs to understand: hosting an LLM is not like hosting a
website. It’s like hosting thousands of tiny simulations, each with its own
short-term memory and probabilistic brain.
