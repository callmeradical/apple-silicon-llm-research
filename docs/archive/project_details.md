Got it. We’ll drop the 2018 mini and center the builder post on your M1 MBP, with a clear path to “what it takes to scale” if you later move to a small GPU box.

Builder plan on M1 MBP

Goal: show how to serve and benchmark an LLM locally, measure concurrency, and explain the scaling knobs.

Stack
• Runtime: Ollama (Metal via llama.cpp on Apple Silicon)
• Models: phi3:mini-4k-instruct-q4_K_M (fast), mistral:7b-instruct-q4_K_M (baseline), llama3:8b-instruct-q4_K_M (heavier)
• Client: simple Python asyncio harness that hits the HTTP API

Install

brew install ollama
ollama serve &
ollama pull phi3:mini-4k-instruct-q4_K_M
ollama pull mistral:7b-instruct-q4_K_M
ollama pull llama3:8b-instruct-q4_K_M

Ollama config for M1

~/.ollama/config.yaml

num-parallel: 2 # start at 2; try 3–4 on M1 Max
num-ctx: 2048 # keep KV small for concurrency
num-batch: 512 # increase if stable; reduce if spiky
num-thread: 0 # let runtime pick cores

Restart: pkill ollama && ollama serve &

Sanity checks

time ollama run mistral:7b-instruct-q4_K_M "One paragraph on CAP."
OLLAMA_NO_STREAM=1 ollama run phi3:mini-4k-instruct-q4_K_M "Explain Raft."

Minimal concurrency bench

# bench_m1_concurrency.py

import asyncio, aiohttp, time, statistics as stats, json
URL="http://localhost:11434/api/generate"
MODEL="mistral:7b-instruct-q4_K_M"
PROMPT="In ~120 tokens, explain eventual consistency to an SRE."

async def one(session):
t0=time.time(); toks=0
async with session.post(URL, json={"model": MODEL, "prompt": PROMPT, "stream": True}) as r:
async for line in r.content:
if not line.strip(): continue
msg=json.loads(line)
if msg.get("done"): break
if "response" in msg: toks += 1
return time.time()-t0, toks

async def run(n):
async with aiohttp.ClientSession() as s:
t0=time.time()
res=await asyncio.gather(*[one(s) for _ in range(n)])
total=time.time()-t0
lats=[x[0] for x in res]; tok=sum(x[1] for x in res)
p95=sorted(lats)[int(.95*len(lats))-1]
print(f"concurrency={n} p50={stats.median(lats):.2f}s p95={p95:.2f}s tok/s={tok/total:.1f}")

if **name**=="**main**":
for n in [1,2,4,8]:
asyncio.run(run(n))

What to expect on M1
• Phi-3 mini Q4: very responsive, safe concurrency 2–4
• Mistral 7B Q4: single stream ~10–40 tok/s depending on M1 variant, safe concurrency 2–6
• Llama 3 8B Q4: slower, single user or light concurrency

Use 5–10 tok/s per active user as a chat budget. Divide measured tok/s by that to estimate safe concurrency.

Experiments for the post 1. Baseline throughput per model and quant. Report tok/s. 2. Concurrency sweep 1, 2, 4, 8. Show p50 and p95 latency and aggregate tok/s. 3. Context length impact 1k vs 2k vs 4k on latency and stability. 4. Streaming on vs off and perceived latency. 5. KV cache reuse. Same session follow-ups vs cold start.

Talking points leaders care about
• It scales up and out. You need memory bandwidth and VRAM to scale up, and more replicas with a scheduler to scale out.
• The heavy costs are KV cache, quant choice, and context length. These drive memory and p95.
• Concurrency on a single node is bounded by tokens per second and cache size. Real systems use a router, batching, and speculative decoding to raise throughput.

If you want a GPU step-up later
• A single 24 GB GPU (e.g., 4090) can handle 7B Q4 with higher tok/s and modest batching.
• Add a request router with batch-first scheduling, set max new tokens, cap context, and use streaming.
• Add a small vector store only if you demonstrate RAG. Keep ACLs tight and measure added latency.

Deliverables for the post
• Markdown with setup, config, code, and your measured tables.
• Two charts: throughput vs concurrency, and p95 latency vs concurrency.
• A short “what breaks first” section: context too long, batch too big, num-parallel too high.

If you want, I can package this as a ready-to-paste Markdown section and include a tiny matplotlib script to plot your bench results.
