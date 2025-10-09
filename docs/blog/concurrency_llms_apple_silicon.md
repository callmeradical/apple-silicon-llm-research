# Concurrency and Hosting LLMs Locally

I wanted to understand what actually happens when you push a local LLM past its limits. Not the theoretical limits—the real ones. The kind you hear when the fans spin up, when response times stretch, when the queue forms and you can see it happening in real time.

What I found: you can push a local LLM until the queue forms. After that, you're just making people wait longer. The tail latency breaks before the average does. Memory bandwidth and KV cache size set a ceiling today. These dynamics show up across different hardware configurations, from consumer devices to cloud GPUs.

The more interesting finding is what this means for agentic workflows at the edge. Even with small models on capable hardware, concurrency is a constraint. An agent making multiple concurrent calls—checking context, reasoning about options, drafting responses—hits limits faster than many teams expect.

A single user running an agentic workflow locally can saturate capable hardware with just a handful of concurrent inference calls. Meanwhile, centralized architectures pool resources across many users, amortizing the cost and smoothing out load. Right now, physics and economics pull intelligence toward the cloud. Those forces may not be permanent. The next wave of optimization—paged attention, KV offloading, smarter orchestration, specialized models—could shift the balance. But the timing is uncertain.

The question isn't whether local inference works—it does. The question is what happens when call volume from agentic workflows outpaces the rate at which hardware and software optimizations improve. That gap will likely determine whether local-first architectures stay viable or whether the industry converges on thin clients by default.

---

## What the Data Revealed

I ran three phases of tests on local hardware—Alpha for exploration, Beta for reproducible CPU baselines, and Gamma for native GPU acceleration. Three models (`phi3:mini`, `llama3.2:3b`, `mistral:7b`), concurrency from 1 to 4 simultaneous requests, multiple trials per configuration.

The pattern was consistent across every model and setup. Throughput scaled almost linearly from one request to two. By four requests, the curve flattened. Memory bandwidth and KV cache became the bottlenecks.

But the interesting part wasn't throughput. It was latency. The tail moved first. p95 latency started climbing while p50 stayed flat—classic queueing behavior. Once p95 crossed roughly twice the baseline, the queue had formed. At that point, adding more concurrent requests just deepened the queue and made everyone wait longer.

![p95 latency comparison](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/gamma/results/gamma/p95_latency_comparison.png)
_p95 latency by concurrency. Where UX actually breaks._

Native GPU acceleration gave me more headroom and lower variance than CPU-only configurations. Variance dropped by roughly half. Timeouts and outliers decreased. The system stayed more predictable under load. But the curves had the same shape. The physics didn't change—just where the ceiling sat.

The failure mode at high concurrency wasn't dramatic. The CPU setup didn't crash. It drifted. Response times stretched unevenly. Queues deepened. Token streams started to stutter. The GPU runs showed fan spin-ups and thermal ramping, but they recovered cleanly. The failure mode was time, not correctness.

Three patterns held regardless of configuration:

**Tails lead.** p95 and p99 latency rise before the mean. If you scale based on averages, you're scaling into incidents. Users experience the wait, not the mean.

**Cache pressure sets a ceiling that moves, but doesn't disappear.** KV cache size plus memory bandwidth determines concurrency limits today. Paged attention and offloading techniques push that boundary outward, but they trade one constraint for another—memory for latency, throughput for complexity.

**Pre-warming matters.** Cold starts show up as latency spikes in the first request. Containers, allocators, and model weights all benefit from warm paths.

The full dataset, methodology, and code are in the [repository](https://github.com/callmeradical/apple-silicon-llm-research). But the findings aren't really about one platform. They're about what happens when you host intelligence locally at any scale.

---

## The Constraint for Local Agentic Workflows

The constraint becomes more visible when you think about agentic workflows running at the edge or in local contexts. An agent doesn't make one call per user interaction. It makes several. It checks retrieved context. It reasons about options. It drafts a response. It evaluates whether that response meets the goal. Each of those steps might be a separate inference call.

Even with small models—3B parameters, efficient quantization, optimized serving—concurrency becomes the bottleneck faster than most teams expect. Four concurrent user sessions don't mean four inference requests. They mean twelve, sixteen, or more, depending on how the agent is architected.

The ceiling shows up quickly. On a 16GB M1 Pro with GPU acceleration, queue formation started at just two concurrent threads running through optimized models. That's two simultaneous inference calls, not two users. In an agentic workflow where one user interaction spawns four or five reasoning steps, that ceiling arrives immediately.

The problem appears to compound over time. Call volume from agentic workflows seems to be growing faster than inference optimizations can keep up. Orchestration frameworks can reduce redundant calls, but that introduces latency trade-offs—batching, deferral, eventual consistency. You're trading call count for time. Meanwhile, paged attention and KV offloading help, but they don't eliminate the constraint. They move it.

Hardware improvements raise the ceiling, but chips, memory, and power remain supply-constrained. Edge economics depend on availability at scale, and the thermodynamics are fixed. A device running inference locally burns watts continuously. A shared service amortizes that cost across hundreds of users. The utilization gap is structural.

The asymmetry becomes clear when you compare local versus centralized architectures. A local agent running on consumer hardware can barely serve a single user when agentic workflows require multiple concurrent inference calls. A centralized service pools resources across thousands of users, smoothing out load spikes and achieving utilization rates no local deployment can match. The economics favor thin clients and SaaS solutions—not because the model quality is better, but because the operational and physical constraints make local-first agentic applications hard to deliver with acceptable performance.

The implication: if you're building AI-native software with agentic workflows, the architecture you choose—local-first versus web-based thin client—isn't just a deployment preference. It's a fundamental constraint on what you can deliver and to whom. Local inference works well for single-shot queries. It struggles when agentic workflows amplify concurrency demands faster than hardware and software optimizations can keep pace.

---

## Design Implications: Deterministic First, Intelligence Last

The data makes a case for a specific architectural principle: treat the model as the last tool you reach for, not the first.

In production systems, run your logic. Check your cache. Query your retrieval system. If those get you to an answer, stop there. Only call the model when the problem is genuinely ambiguous and you've exhausted cheaper paths. This keeps costs manageable, turns p95 latency into a design constraint instead of a surprise, and means your system degrades gracefully—it works without the model and improves when inference is available.

The reliable pattern is straightforward. Normalize and validate your inputs. Apply rules, lookups, retrieval systems, and small classifiers. If those produce a clear result, stop there. Only invoke the model at the fuzzy edge—with a tight prompt, strict token and time budgets, and a defined success criterion. If the model doesn't improve the outcome under those constraints, fall back to the deterministic result and log the decision.

Operationally, that means explicit SLOs per inference call. Hard concurrency caps based on p95, not averages. Circuit breakers and aggressive caching. Structured outputs with schemas instead of free-form text. Observability that captures the full decision path. Idempotent retries and graceful degradation when the model is slow or unavailable. Above all, it means choosing the smallest capable model for each task and reserving large models for the rare cases that actually need them.

This leads to a broader principle: **code deterministically until you can't.**

Engineers will have to write systems that push determinism as far as it can go—up to the point where the next move can't be computed, only chosen. That's where intelligence belongs. The rest of the stack should be mechanical, auditable, and cheap to run. That's the separation of concerns: deterministic software for everything that can be reasoned about, probabilistic inference for the few places that can't.

This principle matters more as call volume grows. Every inference call you can eliminate through deterministic logic buys time before the queue forms. It doesn't eliminate the constraint, but it delays it. If agentic workflows continue to multiply faster than optimization can compensate, that delay may be the difference between viable and broken.

The practical takeaways for local inference follow from this:

**Cap concurrency based on p95, not averages.** Keep queues shallow. Once p95 starts climbing, adding more concurrent requests just makes everyone wait longer.

**Stream tokens and add backpressure.** Stream tokens so users see progress. Add backpressure mechanisms to prevent request queues from growing unbounded.

**Pre-warm models and reuse context where safe.** Cold starts add latency. If you can pre-load models and reuse KV cache across requests, do it.

**Track variance alongside latency.** Variance tells you when the system is under stress. Rising variance is an early warning that you're approaching capacity.

---

## The Economics of Hosting Intelligence

Even if you master concurrency, caching, and cold starts, there's a deeper constraint: economics and physics.

LLMs and agentic systems have a gravity that pulls toward centralization. The hardware requirements—GPU memory, RAM headroom, sustained power—create a wall between what's possible locally and what's practical at scale. The supply of those resources is limited. Chips, high-bandwidth memory, and power are all bottlenecks. Edge economics depend on hardware availability at volume, and that volume may take years to materialize.

Thermodynamics compounds the problem. A device running local inference burns watts continuously. A shared service amortizes that power cost across hundreds of users. The utilization gap is structural, not easily addressed with better chips alone.

That's where the build-versus-buy calculus flips.

Historically, "buy" meant outsourcing capability. Today it means outsourcing the cost of running intelligence. The operational load—queue management, pre-warming, fault isolation, telemetry—quickly outweighs the cost of model access itself.

At small scale, "build" is a learning tool. You see the queue form, the tail drift, the fans spin. You understand the mechanics. At production scale, it becomes a liability. The dominant strategy shifts to buy, not for access to superior models but for relief from thermodynamics and toil.

The economics become more stark when you consider agentic workflows. A centralized service serving 1,000 users can pool inference capacity and smooth out load. A local deployment serving one user per device needs each device to have enough capacity for that user's peak agentic workflow demands. The utilization is poor. The cost per user is higher. The user experience suffers because the queue forms faster. And the hardware may not be available at scale even if economics permitted it.

This is likely why the industry appears to be converging on thin clients and web-based agentic applications. The architecture isn't just a preference—it's a response to the economics, physics, and supply constraints of local inference for agentic workflows.

But buying isn't a substitute for design discipline. The same constraints—queueing, cache pressure, tail latency—still exist behind the API. You just can't see them anymore. Treat every call as expensive and finite. Design for the tail, not the mean. The architectural principles don't change whether you host or buy. Only the operational burden shifts.

---

## User Control and Local-First Principles

The economic gravity toward centralization is real. The performance constraints are real. The supply constraints are real. But they don't have to determine everything about how we build agentic software.

One question worth considering is whether software respects the hardware someone already owns. A well-designed agent might run locally when it can, fall back to the cloud only with user consent, and make those transitions visible. If a feature only appears after a hardware purchase or a subscription upgrade, that's a sales pitch, not agency.

The constraints from this research don't ask you to buy new hardware. They ask software developers to be honest about what works locally and what doesn't. For single-shot queries—search, summarization, simple Q&A—small quantized models running locally work well on existing consumer hardware. For agentic workflows that spawn multiple concurrent inference calls, the ceiling arrives fast. That's when hybrid architectures matter: run simple queries locally, route complex agentic workflows to centralized services when needed, and give users visibility and control over that routing.

Portability matters. Small and mid-size models in portable formats run well on a wide range of hardware with quantization for single-shot inference. That gives people real choice for simple tasks. But as soon as an agent needs to coordinate multiple reasoning steps concurrently, local hardware becomes the bottleneck. A good agent should support both modes and be transparent about when it crosses the boundary.

On local hardware, the priorities are privacy, battery life, and predictability. A well-designed agent favors small quantized models that fit in available memory for tasks that don't require multiple concurrent inference calls. It streams tokens so users see progress instead of waiting for a complete response. It pre-warms models so the first interaction is fast. It logs what ran where so the user knows when their data left the device.

Agentic software should expand what a computer can do, not turn that computer into a shopping cart for cloud services. But it should also be honest about the constraints. The curves in this study are a design brief. Build for the median and the tail. Keep queues shallow. Give users control over what runs where. And be transparent when local capacity isn't enough for what they're asking.

---

## The Strategic Boundary

Every system breaks somewhere. Local hardware just lets you hear it sooner. The fans spin up. Thermal throttling kicks in. There's a pause before the next token arrives. The lessons here aren't about one platform. They're about watching a system under tension until it shows you where the limits are. That's where understanding starts.

Local tests like these aren't nostalgia for self-hosting. They're a reminder of where the limits live. You can watch the queue form. You can hear the fans spin. You can see the shape of the bottleneck before it hides behind a cloud abstraction. That's the kind of understanding that lets you build systems that scale sanely, spend wisely, and degrade gracefully.

The constraint for local agentic workflows is real. The economic and physical gravity toward thin clients and SaaS solutions is real. Call volume from agentic workflows appears to be growing faster than optimization can compensate. The hardware supply chain may not deliver enough chips, memory, and power to make edge deployment viable at scale in the near term. Right now, that seems to point toward centralization by default.

But the value of local-first architectures for privacy, control, and offline capability is also real. The future likely belongs to teams that know where each architecture works, where it doesn't, and how to build hybrid systems that give users the benefits of both. That means being honest about the boundary.

Build systems that work without the model and improve when it's available. Know the economics and the physics. Respect user control. Design for the tail, not the mean. Be honest about what works locally and what requires centralized resources. And watch the gap between call volume and optimization rates. That gap may be the strategic boundary.

---

## Methodology

The work happened in three phases. Alpha was exploration—rough instrumentation, identifying failure modes, watching what broke first. Beta was the reproducible pipeline: Docker CPU, controlled concurrency ramps, comparable output. Gamma was the same tests running on native Ollama with Metal GPU acceleration.

Variables held constant: three models (`phi3:mini`, `llama3.2:3b`, `mistral:7b`), concurrency levels (1, 2, 4 simultaneous requests), multiple trials per configuration. Each run captured throughput in tokens per second, latency at p50 and p95, success rate, and variance across trials. I also tracked cold starts—the latency penalty when the model or container loaded fresh.

Metrics tracked:
- **Throughput:** Total tokens per second across all concurrent responses
- **Latency:** Median (p50) and tail (p95) end-to-end times
- **Variance:** Coefficient of variation across repeated runs
- **Cold start penalty:** First-request latency when loading from scratch

No synthetic smoothing. No cherry-picking outliers. Repeatable, comparable curves from measured data.

### Boundaries

Hardware was local GPU-accelerated system, single host, not distributed. Workloads were short to medium prompts with default decoding. No retrieval augmentation. No long-context stress tests. Concurrency levels were 1, 2, and 4. Higher concurrency likely produces steeper curves, but I didn't test that. External factors like cost, multi-tenancy, and SLOs weren't part of the scope.

### Data and Code

Full experiment details, scripts, and raw data: [apple-silicon-llm-research](https://github.com/callmeradical/apple-silicon-llm-research)

Additional figures:

![Throughput comparison](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/gamma/results/gamma/throughput_comparison.png)
_Throughput vs. concurrency. Small models scale further; large models taper sooner._

![p50 latency comparison](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/gamma/results/gamma/p50_latency_comparison.png)
_p50 latency by concurrency. Medians stay polite while tails sharpen._

![Alpha latency curve](https://raw.githubusercontent.com/callmeradical/apple-silicon-llm-research/main/results/alpha/latency_vs_concurrency.png)
_Early alpha curve: the first visible bend into queueing._
