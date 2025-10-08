# Enabling GPU Acceleration on M1 Mac

**TL;DR:** You **cannot** get GPU acceleration with Ollama inside Docker on macOS. You must run Ollama natively.

---

## The Problem

**Docker Desktop on macOS does NOT support Metal GPU passthrough.**

From our Ollama logs:
```
time=2025-10-07T18:17:27.795Z level=INFO source=gpu.go:396
msg="no compatible GPUs were discovered"

library=cpu layers.offload=0
```

**Why?**
- Docker containers on Mac run in a Linux VM
- The Linux VM only sees CPU cores, not the Metal GPU
- Apple's Metal API is macOS-specific and can't be virtualized into Linux containers
- NVIDIA CUDA has better container support than Metal

**Result:** All our benchmarks run CPU-only, at ~1/5th the speed of native Ollama.

---

## The Solution: Run Ollama Natively

### Option A: Native Ollama (Recommended for GPU)

**Step 1: Install Ollama natively on macOS**
```bash
# Stop Docker version
docker-compose down

# Install native Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Or use Homebrew
brew install ollama
```

**Step 2: Start Ollama service**
```bash
# Run in background
ollama serve &

# Or use system service
# Ollama installs as a LaunchAgent and starts automatically
```

**Step 3: Pull models**
```bash
ollama pull llama3.2:3b
ollama pull mistral:7b
ollama pull phi3:mini
```

**Step 4: Update benchmark script**
```python
# In bench_improved.py, change:
# OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
# To:
OLLAMA_HOST = "http://localhost:11434"  # Native Ollama on host

# Run benchmarks directly on host (not in Docker)
python bench_improved.py --model llama3.2:3b --concurrency 1,2,4 --trials 5
```

**Advantages:**
- ✅ Full Metal GPU acceleration (5-6× faster)
- ✅ All macOS monitoring tools work (vm_stat, powermetrics)
- ✅ Can measure GPU utilization
- ✅ True production performance

**Disadvantages:**
- ❌ Breaks Docker-based reproducibility
- ❌ Need Python dependencies installed on host
- ❌ Can't share exact environment via docker-compose

---

### Option B: Hybrid Setup (Best of Both Worlds)

Run Ollama natively for GPU, but benchmark from Docker.

**Step 1: Install native Ollama**
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve
```

**Step 2: Update docker-compose.yml**
```yaml
services:
  # Remove ollama service entirely
  # ollama:
  #   image: ollama/ollama:latest
  #   ...

  benchmark:
    build: .
    environment:
      # Point to host's Ollama (not container)
      - OLLAMA_HOST=http://host.docker.internal:11434
    volumes:
      - ./results:/app/results
    # Remove depends_on: ollama
```

**Step 3: Run benchmarks**
```bash
# Ollama runs natively on host (with GPU)
# Benchmark runs in Docker (for reproducibility)
docker-compose up -d benchmark
docker-compose exec benchmark python bench_improved.py \
  --model llama3.2:3b --concurrency 1,2,4 --trials 5
```

**Advantages:**
- ✅ GPU acceleration (native Ollama)
- ✅ Reproducible benchmarks (Docker)
- ✅ Easy to share setup

**Disadvantages:**
- ⚠️ Network overhead (host.docker.internal routing)
- ⚠️ Need to manage Ollama separately
- ⚠️ Can't monitor from inside container (but can monitor from host)

---

### Option C: Keep Docker (No GPU)

Stay with current setup if GPU isn't needed.

**When to use:**
- Testing queue behavior (OLLAMA_NUM_PARALLEL)
- Comparing models on equal footing (all CPU)
- Reproducible research (exact Docker environment)
- Don't care about absolute performance

**Accept:**
- CPU-only inference (~5-6× slower than GPU)
- No Metal acceleration
- No GPU metrics

---

## Performance Comparison

### Expected Throughput Difference

Based on web search findings: **Native Ollama is 5-6× faster than Docker.**

**Our current results (CPU-only in Docker):**
```
Model          Throughput (1x)
─────────────────────────────
phi3:mini      8.0 tok/s
mistral:7b     2.7 tok/s
llama3.2:3b    5.5 tok/s
```

**Expected with GPU acceleration (native):**
```
Model          CPU (Docker)    GPU (Native)    Speedup
──────────────────────────────────────────────────────
phi3:mini      8.0 tok/s       40-48 tok/s     5-6×
mistral:7b     2.7 tok/s       13-16 tok/s     5-6×
llama3.2:3b    5.5 tok/s       28-33 tok/s     5-6×
```

**Why the speedup?**
- Metal GPU handles matrix operations much faster
- Unified memory architecture (no CPU↔GPU copy overhead)
- Optimized Metal Performance Shaders (MPS)

---

## Monitoring with GPU

### Native Ollama Enables Full Monitoring

**CPU/Memory (works now):**
```bash
# These work on macOS host
vm_stat
top -l 1
```

**GPU Monitoring (requires native):**
```bash
# Requires sudo
sudo powermetrics --samplers gpu_power -i 1000

# Output:
# GPU Power: 15.2W
# GPU Frequency: 1296 MHz
# GPU Active Residency: 95.2%
```

**Integrated monitoring:**
```python
# system_monitor.py can now measure GPU
import subprocess

def _get_gpu_stats(self):
    result = subprocess.run(
        ["sudo", "powermetrics", "--samplers", "gpu_power", "-n", "1"],
        capture_output=True, text=True, timeout=5
    )
    # Parse GPU utilization, power, frequency
    return gpu_stats
```

---

## Migration Guide

### From Docker to Native

**1. Export current configuration**
```bash
# Save current settings
docker-compose exec ollama env | grep OLLAMA > ollama_config.env
```

**2. Install native Ollama**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**3. Apply configuration**
```bash
# Create ~/.ollama/config (or use launchctl setenv)
export OLLAMA_NUM_PARALLEL=2
export OLLAMA_NUM_CTX=2048
export OLLAMA_NUM_BATCH=512
export OLLAMA_KEEP_ALIVE=5m

# Restart Ollama to apply
killall ollama
ollama serve
```

**4. Pull models**
```bash
ollama pull llama3.2:3b
ollama pull mistral:7b
ollama pull phi3:mini
```

**5. Update benchmark scripts**
```bash
# Install Python dependencies on host
pip install -r requirements.txt

# Run benchmarks natively
python bench_improved.py --model llama3.2:3b ...
```

**6. Verify GPU is active**
```bash
# Check Ollama logs
tail -f ~/.ollama/logs/server.log | grep -i "metal\|gpu"

# Should see:
# library=metal layers.offload=33
# msg="metal GPU detected"
```

---

### From Native Back to Docker

**If you need reproducibility:**

```bash
# Stop native Ollama
killall ollama

# Start Docker version
docker-compose up -d

# Models are separate, need to re-pull
docker-compose exec ollama ollama pull llama3.2:3b
```

---

## Comparison Table

| Aspect | Docker (Current) | Native (GPU) | Hybrid |
|--------|------------------|--------------|--------|
| **GPU Acceleration** | ❌ No | ✅ Yes (5-6× faster) | ✅ Yes |
| **Reproducibility** | ✅ High | ❌ Low | 🟡 Medium |
| **Monitoring** | ❌ Limited | ✅ Full | ✅ Full (host-side) |
| **Setup Complexity** | ✅ Simple | ✅ Simple | 🟡 Moderate |
| **Network Overhead** | ✅ None | ✅ None | ⚠️ Minimal |
| **Production Ready** | 🟡 Yes (slow) | ✅ Yes (fast) | ✅ Yes |

---

## Recommendation

### For This Experiment

**Stay with Docker (CPU-only)** because:
1. All existing data is CPU-based (consistent comparison)
2. We're studying **scaling dynamics**, not absolute performance
3. Switching now invalidates all beta results
4. Docker environment is fully documented and reproducible

**Document limitation:**
> "Benchmarks run CPU-only (Docker limitation). Native Ollama with Metal GPU
> would be 5-6× faster but with different scaling characteristics."

---

### For Future Work

**Switch to native Ollama** to:
1. Measure true production performance (with GPU)
2. Enable full system monitoring (CPU, GPU, memory)
3. Test if GPU changes scaling dynamics (does concurrency still degrade?)
4. Measure Metal-specific optimizations

**Gamma Phase Experiment:**
```bash
# Re-run key benchmarks natively
ollama serve
python bench_improved.py --model llama3.2:3b --concurrency 1,2,4 --trials 5

# Compare to Docker (CPU) results
# Question: Does GPU change which model scales best?
```

---

### For Production Deployment

**Always use native Ollama:**
- 5-6× faster throughput
- Lower latency
- Better user experience
- Full hardware utilization

**Never use Docker for production Ollama on macOS** (unless you need isolation more than performance).

---

## Technical Deep Dive

### Why Docker Can't Access Metal

**Architecture mismatch:**
```
macOS Host:
  └─ Metal GPU (Apple Silicon)
       └─ Metal API (macOS framework)

Docker Desktop:
  └─ Linux VM
       └─ Linux Kernel
            └─ No Metal drivers
                 └─ Ollama sees: "no compatible GPUs"
```

**What Docker CAN passthrough:**
- CPU cores (ARM64)
- Memory
- Network
- Storage

**What Docker CANNOT passthrough:**
- Metal GPU
- macOS frameworks (Metal, CoreML, Accelerate)
- Hardware acceleration APIs

---

### CUDA vs Metal in Containers

**NVIDIA GPUs (CUDA):**
```
CUDA has native Linux support
Docker can passthrough /dev/nvidia*
Container sees GPU, runs accelerated
→ Works in Docker ✅
```

**Apple GPUs (Metal):**
```
Metal is macOS-only
No Linux Metal drivers
Docker Linux VM can't access GPU
→ Doesn't work in Docker ❌
```

**Future:** Apple might support GPU passthrough to VMs, but not currently.

---

## FAQ

**Q: Can I use NVIDIA GPU instead?**
A: Not on M1 Mac. Need actual NVIDIA GPU + Linux host.

**Q: What about Rosetta emulation?**
A: Rosetta only translates x86→ARM CPU instructions. Doesn't help with GPU.

**Q: Will this change in future Docker versions?**
A: Unlikely. Fundamental architecture limitation, not Docker bug.

**Q: Can I use Vulkan instead of Metal?**
A: Experimental. Some projects (llama.cpp) support Vulkan on macOS, but not Ollama.

**Q: What about cloud GPU (AWS, GCP)?**
A: Works fine! NVIDIA GPUs have proper Docker support. This is macOS-specific issue.

---

## Bottom Line

**To get GPU acceleration on M1 Mac:**

1. **Stop Docker:** `docker-compose down`
2. **Install native Ollama:** `curl -fsSL https://ollama.com/install.sh | sh`
3. **Start service:** `ollama serve`
4. **Verify GPU active:** Check logs for `library=metal layers.offload=33`

**Expected result:** 5-6× faster inference, full Metal GPU utilization.

**Trade-off:** Lose Docker-based reproducibility, but gain production performance.
