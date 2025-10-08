# Concurrency and Hosting LLMs on Apple Silicon: Lessons from Alpha → Beta → Gamma

## TL;DR
Load creates queues. Queues create tails. Tails break UX.  
On Apple Silicon, native Ollama (GPU) sustains higher throughput with lower variance than Docker CPU.  
Cap concurrency before p95 tips, pre-warm models, and watch variance—not just averages.  
Full artifacts live in the repo; this write-up distills what matters.

---

## The Setup
Local inference sounds easy until you push it. Two users hit the endpoint at once, fans spin, and response times stretch like taffy. Apple Silicon made a perfect lab bench—quiet, consistent, and limited enough to expose the mechanics. The goal wasn’t to prove Apple hardware fast or slow. It was to make the invisible visible: how throughput and latency shift as concurrency rises.

---

## Why We Did This
We wanted a clean answer to a simple question: what really happens to throughput and latency as you increase concurrent requests to an LLM?  
Not the marketing answer—the queueing answer.

Apple Silicon gave us a controlled test bed that behaves like a miniature data center node. But the findings generalize. Queueing, cache pressure, and tail risk show up everywhere—cloud GPUs, on-prem CPUs, and serverless endpoints.

---

## From Question to Evidence
We ran three phases:

**Alpha** — exploratory runs to shape instrumentation and spot failure modes.  
**Beta** — reproducible Docker CPU pipeline to stress concurrency and generate comparable plots.  
**Gamma** — native Ollama with Metal GPU to observe the same loads with hardware acceleration.

Across phases, everything else stayed fixed: small and mid-size models (`phi3:mini`, `llama3.2:3b`, `mistral:7b`), concurrency rungs {1, 2, 4}, multiple trials per run. Each produced tokens per second (throughput), latency percentiles (p50 and p95), success rate, and variance. We also flagged cold starts—the first-call penalty after load.

Artifacts, data, and figures live in the repo branches.

---

## How We Measured
We ramped from one to four simultaneous requests, recording throughput in tokens per second and end-to-end latency at p50 and p95. Each trial exported JSON metrics, later merged into per-model summaries. We tracked:
- **Throughput:** tokens/sec across all responses.  
- **Latency:** median (p50) and slow tail (p95).  
- **Variance:** coefficient of variation across runs.  
- **Cold start:** first-request latency when model/container loads fresh.

This approach gave repeatable, comparable curves without synthetic smoothing.

---

## Results

### Throughput
Throughput scaled almost linearly from one to two requests, then flattened at four as memory bandwidth and the model’s KV-cache became bottlenecks.  
Gamma (GPU) runs showed sharper acceleration and higher ceilings than Beta (CPU). Docker CPU flattened early and produced heavier variance.

### Latency
The tail moved first. p95 rose long before the median budged—classic queueing behavior. Once p95 passed ~2× baseline, p50 soon followed.

### Stability
Native GPU runs held steadier under load. Variance fell by half relative to CPU Docker runs. Timeouts and outliers dropped sharply once Metal acceleration took over.

### What Broke First
At high concurrency, Docker CPU didn’t crash—it drifted. Response times lengthened unevenly, queues deepened, and eventually token streams began to stutter.  
GPU runs showed fan spin-ups but recovered cleanly. The failure mode was time, not correctness.

---

### Figures
![Throughput comparison across models (Docker CPU)](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/main/results/beta/throughput_comparison.png)  
_Figure 1 — Throughput vs. concurrency (Docker CPU). Small models scale further; large models taper sooner._

![p50 latency comparison vs concurrency (Docker CPU)](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/main/results/beta/p50_latency_comparison.png)  
_Figure 2 — p50 latency by concurrency. Medians stay polite while tails sharpen._

![p95 latency comparison vs concurrency (Docker CPU)](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/main/results/beta/p95_latency_comparison.png)  
_Figure 3 — p95 latency by concurrency. Where UX actually breaks._

![Alpha: latency vs concurrency (early runs)](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/main/results/alpha/latency_vs_concurrency.png)  
_Figure 4 — Early alpha curve: the first visible bend into queueing._

---

## Patterns in the Noise
- **Tails lead.** p95/p99 rise before means. Scale on averages and you scale into incidents.  
- **Cache pressure sets the ceiling.** KV-cache + memory bandwidth define concurrency limits, regardless of hardware.  
- **Throughput and queueing fight each other.** More inflight work helps until it doesn’t; then it just deepens the queue.  
- **Pre-warm everything.** Containers, allocators, and model weights all benefit from warm paths.

---

## What Generalizes Beyond Apple Silicon
The physics are universal:

**Cloud GPUs** — same curves. Batch and stream smartly, cap tokens and inflight requests, reuse context when safe.  
**CPU/on-prem** — ceilings arrive sooner; pick smaller models and tighter concurrency caps.  
**Serverless** — expect cold-start jitter; use retries and timeout budgets rather than fixed limits.

---

## Boundaries
- Hardware: Apple Silicon (M1/M2) single host, not distributed.  
- Workload: short/medium prompts, default decoding; no retrieval or long context.  
- Models: `phi3:mini`, `llama3.2:3b`, `mistral:7b`.  
- Concurrency: {1, 2, 4}. Higher levels likely show steeper curves.  
- Beta = Docker CPU; Gamma = native Ollama + Metal GPU.  
- External factors (cost, tenancy, SLOs) excluded.

---

## Operational Guidance
- **Run native Metal** when possible; Docker CPU is for baselines only.  
- **Cap concurrency by p95**, not averages; keep queues shallow.  
- **Shape load** with token streaming and backpressure.  
- **Pre-warm models** and reuse context where safe.  
- **Track variance** alongside latency—variance tells you when the system is tiring.

---

## Data & Reproducibility
- **Repo:** [apple-silicon-llm-research](https://github.com/callmeradical/apple-silicon-llm-research)  
- **Artifacts:** JSON results and figures under `results/`  
- **Code:** branches `alpha`, `beta`, and `gamma`  
- **Example inputs:**  
  - `results/beta/phi3_mini_statistical_merged_20251008_015308.json`  
  - `results/beta/llama3_2_3b_statistical_merged_20251008_015308.json`  
  - `results/beta/mistral_7b_statistical_merged_20251008_015308.json`

---

## Closing Thoughts
Every stack breaks somewhere. Apple Silicon just lets you hear it sooner—the fans, the thermal ramp, the pause before the next token. The lessons here aren’t about one chip; they’re about watching a system under tension until it talks back. That’s where understanding starts.
