# Gamma Benchmark - Quick Run Guide

**Status:** ✅ Ready to run
**GPU:** Metal acceleration active
**Models:** llama3.2:3b, mistral:7b, phi3:mini loaded

---

## Quick Commands

### Option 1: Quick Test (Recommended to start)
```bash
make gamma-quick
```
- **Duration:** ~10-15 minutes
- **Trials:** 3 per model
- **Concurrency:** 1x, 2x
- **Use case:** Validate GPU speedup vs beta

### Option 2: Full Benchmark
```bash
make gamma-bench
```
- **Duration:** ~45-60 minutes
- **Trials:** 5 per model
- **Concurrency:** 1x, 2x, 4x
- **Use case:** Full statistical comparison

### Option 3: Complete Suite (with analysis)
```bash
make gamma-all
```
- Runs: gamma-bench → gamma-merge → gamma-analyze
- **Duration:** ~60-75 minutes
- **Output:** Full analysis with confidence intervals

---

## Manual Run (for another terminal)

If you want to run manually in a separate terminal:

```bash
# Quick test - single model
python bench_improved.py \
  --model llama3.2:3b \
  --concurrency 1,2 \
  --trials 3 \
  --prompts-per-trial 5 \
  --timeout 120 \
  --output results/gamma/llama3_2_3b_quick.json

# Full benchmark - single model
python bench_improved.py \
  --model llama3.2:3b \
  --concurrency 1,2,4 \
  --trials 5 \
  --prompts-per-trial 10 \
  --timeout 180 \
  --output results/gamma/llama3_2_3b_full.json
```

---

## What You'll See

### Expected Throughput (vs Beta CPU)

| Model | Beta (CPU) | Gamma (GPU) | Speedup |
|-------|-----------|-------------|---------|
| **llama3.2:3b** | 5.5 tok/s | ~40-50 tok/s | 7-9× |
| **mistral:7b** | 2.7 tok/s | ~20-25 tok/s | 7-9× |
| **phi3:mini** | 8.0 tok/s | ~50-60 tok/s | 6-8× |

### Progress Output

```
🚀 Running Gamma Quick Test (GPU accelerated)
   3 trials, concurrency 1,2, all models
   Expected duration: ~10-15 minutes

=== Testing llama3.2:3b with GPU ===
Improved Concurrency Benchmark
======================================================================
Model: llama3.2:3b
...
concurrency= 1 p50=  5.2s p95=  5.2s tok/s= 52.1 success=1/1 timeouts=0
...
✅ Gamma quick test complete!
```

---

## After Completion

### View Results
```bash
# List results
ls -lh results/gamma/

# View latest result
cat results/gamma/$(ls -t results/gamma/*.json | head -1) | jq .
```

### Merge Trial Results
```bash
make gamma-merge
```

### Analyze with Statistics
```bash
make gamma-analyze
```

### Compare Beta vs Gamma
```bash
# Generate comparison plots
make plot

# Or manually compare:
python -c "
import json

# Beta CPU
with open('results/llama3_2_3b_statistical_merged_20251008_015308.json') as f:
    beta = json.load(f)

# Gamma GPU
with open('results/gamma/llama3_2_3b_merged_*.json') as f:
    gamma = json.load(f)

print(f'Beta CPU:  {beta[\"summary\"][\"1\"][\"mean_tok_per_sec\"]:.1f} tok/s')
print(f'Gamma GPU: {gamma[\"summary\"][\"1\"][\"mean_tok_per_sec\"]:.1f} tok/s')
"
```

---

## Monitoring

### Watch GPU Activity
```bash
# In another terminal (requires sudo)
sudo powermetrics --samplers gpu_power -i 1000
```

### Watch Ollama Logs
```bash
tail -f ~/.ollama/logs/server.log | grep -i "metal\|gpu\|performance"
```

### System Monitor
```bash
# CPU/Memory (built into benchmark)
# Check results JSON for "system_monitoring" section
```

---

## Troubleshooting

### If Ollama Stops
```bash
# Check if running
ps aux | grep ollama

# Restart with config
OLLAMA_NUM_PARALLEL=2 OLLAMA_NUM_CTX=2048 ollama serve &
sleep 5
```

### If Benchmark Fails
```bash
# Check connectivity
curl http://localhost:11434/api/tags

# Test single inference
ollama run llama3.2:3b "test"

# Run with verbose errors
python bench_improved.py --model llama3.2:3b --concurrency 1 --trials 1 --prompts-per-trial 1
```

### If GPU Not Active
```bash
# Check logs for Metal
tail -50 ~/.ollama/logs/server.log | grep -i metal

# Should see:
# ggml_metal_init: GPU family: MTLGPUFamilyMetal3
# llama_kv_cache_unified: Metal KV buffer size = ...

# If showing library=cpu, restart Ollama
killall ollama
ollama serve
```

---

## Expected File Structure

```
results/gamma/
├── llama3_2_3b_trial_1_*.json
├── llama3_2_3b_trial_2_*.json
├── llama3_2_3b_trial_3_*.json
├── llama3_2_3b_trial_4_*.json
├── llama3_2_3b_trial_5_*.json
├── llama3_2_3b_merged_*.json      # After make gamma-merge
├── mistral_7b_trial_*.json
├── mistral_7b_merged_*.json
├── phi3_mini_trial_*.json
└── phi3_mini_merged_*.json
```

---

## Next Steps After Run

1. **Merge results:** `make gamma-merge`
2. **Analyze:** `make gamma-analyze`
3. **Compare beta vs gamma:** Create comparison document
4. **Update findings:** Document GPU vs CPU scaling differences
5. **Generate plots:** `make plot` (if plot_results.py supports gamma)

---

## Recommended Approach

**For first run:**
```bash
# Terminal 1: Monitor GPU
sudo powermetrics --samplers gpu_power -i 1000

# Terminal 2: Run benchmark
make gamma-quick

# After completion, check results look good
ls -lh results/gamma/

# If good, run full suite
make gamma-all
```

**For production data:**
```bash
# Run full benchmark
make gamma-bench

# Takes ~60 min, you can check progress:
ls -lh results/gamma/  # See files appearing

# When done, merge and analyze
make gamma-merge
make gamma-analyze
```

---

## Success Criteria

✅ GPU active (Metal in logs)
✅ Throughput 5-9× faster than beta
✅ All 3 models complete successfully
✅ Monitoring data captured
✅ Results saved in results/gamma/

**When all criteria met:** Proceed to beta vs gamma comparison analysis!
