# Concurrency and Hosting LLMs on Apple Silicon: Lessons from Alpha → Beta → Gamma

> Draft outline for synthesis post. Replace TODOs with final numbers/figures.

## Executive Summary
- Concurrency scales throughput non‑linearly; p95 latency rises sooner than expected as queueing begins.
- GPU‑accelerated native Ollama (Gamma) outperforms Docker CPU (Beta) in both throughput and stability on Apple Silicon.
- Practical hosting guidance: cap concurrency to avoid tail‑latency explosions, pre‑warm models, monitor variance, and shape load.

## Background & Setup
- Hardware: Apple Silicon (M1/M2 class). Runtime modes:
  - Alpha: early experiments and methodology shaping.
  - Beta: Docker CPU pipeline (legacy, reproducible).
  - Gamma: native Ollama with Metal GPU acceleration (recommended).
- Models: `llama3.2:3b`, `mistral:7b`, `phi3:mini`.
- Benchmarks: `src/bench_improved.py` with concurrency `1,2,4(,8 if feasible)`, multiple trials, JSON outputs in `results/`.
- Related docs: see `docs/findings/*.md` and `docs/setup/enabling_gpu.md`.

## Methodology
- Commands
  - GPU quick validation: `make gamma-quick`
  - Full GPU benchmark: `make gamma-bench && make gamma-merge && make gamma-analyze`
  - Docker suite: `make build && make up && make bench-improved && make plot`
- Metrics captured: throughput (tok/s), p50/p95 latency, success rate/timeouts, variance (CoV), and cold‑start penalties.

## Key Findings
- Throughput vs concurrency: linear-ish from 1→2; diminishing returns by 4 as memory bandwidth and KV-cache pressure grow. See `docs/findings/scaling_dynamics.md`.
- Tail latency: p95 climbs faster than p50 as queue depth grows; user experience degrades before average metrics suggest.
- Stability: Gamma runs reduce variance vs Beta; fewer timeouts and smoother latency under the same load.
- Model differences: smaller models sustain higher concurrency ceilings; larger models prefer careful shaping and longer timeouts.

## Figures (to insert)
- Concurrency vs throughput (per model) → TODO: link to `results/gamma/*_merged_*.json` plot exported by `src/plot_results.py`.
- p50/p95 latency vs concurrency → TODO: attach generated PNGs under `docs/blog/images/`.
- Cold-start penalty histogram (if using `bench-statistical`) → TODO: add.

## Hosting Guidance (Actionable)
- Pick runtime: prefer native Ollama with GPU on Apple Silicon (Gamma path).
- Choose model by concurrency budget: start with `phi3:mini` or `llama3.2:3b`; evaluate `mistral:7b` if memory headroom exists.
- Shape load: cap active requests to avoid queueing; stream tokens; use backpressure.
- Timeouts & retries: set per‑request ceilings; retry idempotently with jitter; pre‑warm models.
- Observability: track p95/p99, success rate, and GPU/CPU residency; alert on variance spikes.

## Reproducibility
- Regenerate results and plots
  - `make gamma-bench` (or `make bench-improved` for Docker)
  - `make gamma-merge && make gamma-analyze` (or `make merge-trials && make analyze`)
  - `make plot` to produce comparison figures
- Embed figure paths and cite the exact JSON filenames with timestamps in this post.

## Appendix
- Scripts: `src/bench_improved.py`, `src/plot_results.py`, `src/stats_analysis.py`, `src/merge_trials.py`.
- Repo map: `docs/repository_organization.md`.
- Troubleshooting: `docs/guides/troubleshooting.md`.

