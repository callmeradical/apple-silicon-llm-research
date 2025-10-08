# Gamma Phase: GPU-Accelerated Native Ollama Setup

**Objective:** Re-run experiments with Metal GPU acceleration to measure true production performance.

**Status:** 🟡 In Progress

---

## Migration Checklist

### Phase 1: Teardown Docker Environment

- [ ] Stop Docker containers: `docker-compose down`
- [ ] (Optional) Remove Docker volumes if clean slate needed: `docker-compose down -v`
- [ ] Verify Docker is stopped: `docker ps` (should be empty)

### Phase 2: Install Native Ollama

- [ ] Download and install Ollama: `curl -fsSL https://ollama.com/install.sh | sh`
- [ ] Verify installation: `ollama --version`
- [ ] Start Ollama service: `ollama serve` (or it auto-starts)
- [ ] Verify service running: `curl http://localhost:11434/api/tags`

### Phase 3: Configuration

- [ ] Set environment variables to match Docker config:
  - `OLLAMA_NUM_PARALLEL=2`
  - `OLLAMA_NUM_CTX=2048`
  - `OLLAMA_NUM_BATCH=512`
  - `OLLAMA_KEEP_ALIVE=5m`
- [ ] Verify configuration applied
- [ ] Restart Ollama to apply settings

### Phase 4: Model Setup

- [ ] Pull llama3.2:3b: `ollama pull llama3.2:3b`
- [ ] Pull mistral:7b: `ollama pull mistral:7b`
- [ ] Pull phi3:mini: `ollama pull phi3:mini`
- [ ] Verify models: `ollama list`

### Phase 5: GPU Verification

- [ ] Check Ollama logs for Metal activation
- [ ] Look for `library=metal` in logs
- [ ] Verify `layers.offload > 0` (not 0 like Docker)
- [ ] Run test inference and monitor GPU with Activity Monitor

### Phase 6: Host Python Environment

- [ ] Check Python version: `python --version` (need 3.11+)
- [ ] Install dependencies: `pip install -r requirements.txt`
- [ ] Test imports: `python -c "import aiohttp, scipy, numpy"`
- [ ] Verify system_monitor works: `python system_monitor.py`

### Phase 7: Validation

- [ ] Run quick test: `python bench_improved.py --model llama3.2:3b --concurrency 1 --trials 1 --prompts-per-trial 2 --timeout 60`
- [ ] Verify throughput is ~5-6× higher than Docker
- [ ] Verify monitoring captures data (CPU, memory, GPU if added)
- [ ] Check results file is created properly

### Phase 8: Full Benchmark Suite

- [ ] Run gamma-quick: Same as beta bench-quick but native
- [ ] Run gamma-main: All 3 models, 1x/2x/4x concurrency, 5 trials
- [ ] Compare to beta (CPU) results
- [ ] Document GPU vs CPU performance differences

---

## Commands Reference

### Stop Docker
```bash
cd /Users/lars/Dev/llama_lab
docker-compose down
docker ps  # Verify empty
```

### Install Native Ollama
```bash
curl -fsSL https://ollama.com/install.sh | sh

# Or via Homebrew
brew install ollama
```

### Configure Ollama
```bash
# Option A: Environment variables (temporary)
export OLLAMA_NUM_PARALLEL=2
export OLLAMA_NUM_CTX=2048
export OLLAMA_NUM_BATCH=512
export OLLAMA_KEEP_ALIVE=5m

# Option B: LaunchAgent (persistent)
# Edit ~/Library/LaunchAgents/com.ollama.ollama.plist
# Add environment variables to plist

# Restart Ollama
killall ollama
ollama serve &
```

### Pull Models
```bash
ollama pull llama3.2:3b
ollama pull mistral:7b
ollama pull phi3:mini

ollama list  # Verify all 3 models present
```

### Verify GPU Activation
```bash
# Check logs
tail -f ~/.ollama/logs/server.log | grep -i "metal\|gpu\|offload"

# Expected to see:
# library=metal
# layers.offload=33 (or similar, not 0)
# msg="Metal GPU detected"

# Monitor GPU in real-time
sudo powermetrics --samplers gpu_power -i 1000
```

### Install Python Dependencies
```bash
cd /Users/lars/Dev/llama_lab

# Check Python version
python --version  # Should be 3.11+

# Install dependencies
pip install -r requirements.txt

# Verify
python -c "import aiohttp, scipy, numpy; print('OK')"
```

### Test Benchmark
```bash
# Quick validation test (should complete in ~30s with GPU)
python bench_improved.py \
  --model llama3.2:3b \
  --concurrency 1 \
  --trials 1 \
  --prompts-per-trial 2 \
  --timeout 60 \
  --output results/gamma_test.json

# Check throughput in output
# Expected: ~25-35 tok/s (vs ~5-6 tok/s in Docker)
```

### Full Benchmark Suite
```bash
# Gamma Quick Test (~15-20 min with GPU, faster than beta)
python bench_improved.py \
  --model llama3.2:3b \
  --concurrency 1,2 \
  --trials 3 \
  --prompts-per-trial 5 \
  --timeout 120 \
  --output results/gamma_llama_quick_$(date +%Y%m%d_%H%M%S).json

# Gamma Full (all models, 5 trials each)
for model in llama3.2:3b mistral:7b phi3:mini; do
  echo "=== Benchmarking $model with GPU ==="
  python bench_improved.py \
    --model $model \
    --concurrency 1,2,4 \
    --trials 5 \
    --prompts-per-trial 10 \
    --timeout 180 \
    --output results/gamma_${model//:/_}_$(date +%Y%m%d_%H%M%S).json
  sleep 30  # Cool down between models
done
```

---

## Expected Results

### Throughput Comparison (Beta CPU vs Gamma GPU)

| Model | Beta (Docker CPU) | Gamma (Native GPU) | Expected Speedup |
|-------|-------------------|-------------------|------------------|
| **llama3.2:3b @ 1x** | 5.5 tok/s | 28-33 tok/s | 5-6× |
| **mistral:7b @ 1x** | 2.7 tok/s | 13-16 tok/s | 5-6× |
| **phi3:mini @ 1x** | 8.0 tok/s | 40-48 tok/s | 5-6× |

### Concurrency Scaling

**Question:** Does GPU change scaling dynamics?

**Hypothesis A:** GPU saturates at lower concurrency
- GPU has fixed VRAM/compute
- May hit GPU limits before memory limits
- Scaling might degrade faster than CPU

**Hypothesis B:** GPU scales better than CPU
- GPU parallelizes matrix ops better
- Unified memory reduces bottleneck
- Scaling might be more linear

**Test:** Compare throughput scaling patterns between beta (CPU) and gamma (GPU)

---

## Monitoring Differences

### Beta (Docker CPU)
- ❌ No GPU metrics
- ⚠️ Limited CPU/memory (container tools don't work)
- ❌ No powermetrics access

### Gamma (Native GPU)
- ✅ Full GPU utilization via `powermetrics`
- ✅ CPU utilization via `top`
- ✅ Memory pressure via `vm_stat`
- ✅ Can measure true bottleneck

**system_monitor.py will now capture:**
- CPU: user%, sys%, idle%
- Memory: active, wired, free, swap
- GPU: power (W), frequency (MHz), utilization (%)

---

## File Organization

### Beta Results (Keep for Comparison)
```
results/
├── phi3_mini_statistical_merged_20251008_015308.json
├── mistral_7b_statistical_merged_20251008_015308.json
└── llama3_2_3b_statistical_merged_20251008_015308.json
```

### Gamma Results (New)
```
results/gamma/
├── llama3_2_3b_gpu_20251008_*.json
├── mistral_7b_gpu_20251008_*.json
└── phi3_mini_gpu_20251008_*.json
```

### Comparison Outputs
```
docs/
├── BETA_VS_GAMMA_COMPARISON.md
└── GPU_ACCELERATION_IMPACT.md
```

---

## Troubleshooting

### Ollama Won't Start
```bash
# Check if already running
ps aux | grep ollama

# Kill existing process
killall ollama

# Start fresh
ollama serve
```

### GPU Not Detected
```bash
# Check system info
system_profiler SPDisplaysDataType

# Should show: Chipset Model: Apple M1 Pro

# Check Ollama logs
tail -f ~/.ollama/logs/server.log

# If still showing library=cpu, reinstall:
brew uninstall ollama
brew install ollama
```

### Models Not Found
```bash
# Check model location
ls -lh ~/.ollama/models/manifests/registry.ollama.ai/library/

# Re-pull if missing
ollama pull llama3.2:3b
```

### Python Import Errors
```bash
# Check which Python
which python
python --version

# Install in correct environment
pip install --user -r requirements.txt

# Or use virtual environment
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Benchmark Fails
```bash
# Test Ollama connectivity
curl http://localhost:11434/api/tags

# Test single inference
ollama run llama3.2:3b "Hello"

# Test benchmark with verbose errors
python bench_improved.py --model llama3.2:3b --concurrency 1 --trials 1 --prompts-per-trial 1 --timeout 30
```

---

## Success Criteria

Before proceeding to full benchmark:

1. ✅ Ollama logs show `library=metal` (not `library=cpu`)
2. ✅ Ollama logs show `layers.offload > 0` (not `layers.offload=0`)
3. ✅ Quick test shows ~5-6× throughput improvement
4. ✅ Python benchmark script runs without errors
5. ✅ system_monitor.py captures data (CPU, memory at minimum)
6. ✅ Results JSON file created successfully

**When all criteria met:** Proceed with full gamma benchmark suite.

---

## Next Steps After Setup

1. Run gamma-quick validation (3 trials, 2 concurrency levels)
2. Analyze quick results vs beta
3. If GPU speedup confirmed, run full suite (5 trials, 3 concurrency levels)
4. Create comparison analysis (beta CPU vs gamma GPU)
5. Update findings documents with GPU insights
6. Document whether GPU changes scaling dynamics

---

## Notes

- Keep beta results intact (don't delete)
- Gamma is a separate experiment (GPU vs CPU)
- Direct comparison will show hardware acceleration impact
- May discover GPU has different bottleneck than CPU
- This is the "production performance" baseline

