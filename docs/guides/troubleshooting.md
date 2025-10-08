# Troubleshooting Guide

Common issues and solutions for the LLaMA Lab benchmark suite.

## Cold Start Issues

### Problem: "Connection refused" after Ollama restart

**Symptom:**
```
🔄 Restarting Ollama for cold start...
Error in request: client_error: ClientConnectionError
```

**Cause:** Benchmark tried to send requests before Ollama finished starting.

**Solution:** The script now includes automatic health checks. If you still see this:

1. Increase the health check timeout:
```python
# In bench_improved.py, line with wait_for_ollama()
if not await wait_for_ollama(max_attempts=60, interval=2):  # Increase from 30 to 60
```

2. Or add manual delay in Makefile:
```makefile
bench-statistical:
    ...
    --cold-start \
    --output results/...
    sleep 10  # Add extra delay between models
```

### Problem: "Ollama may not be ready" warning

**Symptom:**
```
Waiting for Ollama to be ready.......................⚠️ Warning: Ollama may not be ready
```

**Cause:** Health check endpoint not responding within timeout (60 seconds).

**Possible reasons:**
1. Docker daemon is slow
2. System under heavy load
3. Ollama container has issues

**Solutions:**

1. Check Ollama container status:
```bash
docker-compose logs ollama --tail 50
docker-compose ps
```

2. Manually restart and verify:
```bash
make down
make up
# Wait 10 seconds
docker-compose exec ollama ollama list
```

3. Check system resources:
```bash
docker stats llama_lab_ollama
```

## Timeout Issues

### Problem: High timeout rates

**Symptom:**
```
error_breakdown: {"timeout": 5}
Timeout rate: 50%
```

**Solutions:**

1. **For bench-quick:** Increase timeout to 300s
```bash
# Edit Makefile
--timeout 300  # Change from 180
```

2. **For bench-statistical:** Already at 600s, check if:
   - System is under load (close other apps)
   - Disk is slow (check I/O with `iostat`)
   - Memory pressure (check with `vm_stat`)

3. **Check if timeouts are legitimate:**
```bash
# Analyze which concurrency level times out
make analyze

# If only concurrency=8 times out, that's expected
# If concurrency=1 or 2 times out, increase timeout
```

### Problem: All requests timing out

**Symptom:**
```
concurrency=1 - All requests failed
error_breakdown: {"timeout": 1}
```

**Cause:** Timeout is way too short OR Ollama is not responding.

**Solutions:**

1. Check Ollama is running:
```bash
curl http://localhost:11434/api/tags
```

2. Test manually:
```bash
docker-compose exec ollama ollama run phi3:mini "Hello"
```

3. If manual test works but benchmark times out, increase timeout significantly:
```bash
docker-compose exec benchmark python bench_improved.py \
  --model phi3:mini \
  --concurrency 1 \
  --trials 1 \
  --timeout 900  # 15 minutes
```

## Model Loading Issues

### Problem: "Model not found"

**Symptom:**
```
Error in request: error: ...
```

**Solution:**

1. Check models are downloaded:
```bash
docker-compose exec ollama ollama list
```

2. If missing, pull them:
```bash
make pull-models
```

3. Or pull specific model:
```bash
docker-compose exec ollama ollama pull phi3:mini
```

### Problem: Out of memory during model load

**Symptom:**
```
Error in request: ...
Killed
```

**Cause:** Not enough RAM/VRAM for model.

**Solutions:**

1. Check available memory:
```bash
vm_stat | grep "Pages free"
```

2. Close other applications

3. Test with smallest model first:
```bash
make bench-quick  # Uses phi3:mini which is smallest
```

4. Consider smaller quantization (if available):
```bash
docker-compose exec ollama ollama pull phi3:mini-q2  # Lower quantization
```

## Docker Issues

### Problem: "docker-compose: command not found"

**Solutions:**

1. Install Docker Desktop for Mac

2. Or use `docker compose` (without hyphen) for newer Docker versions:
```bash
# Edit Makefile, replace all instances:
docker-compose → docker compose
```

### Problem: Permission denied accessing Docker

**Symptom:**
```
permission denied while trying to connect to Docker daemon
```

**Solution:**

1. Ensure Docker Desktop is running

2. Or add user to docker group (Linux):
```bash
sudo usermod -aG docker $USER
# Log out and back in
```

### Problem: Container keeps restarting

**Symptom:**
```
docker-compose ps
# Shows "Restarting"
```

**Solution:**

1. Check logs:
```bash
docker-compose logs ollama
docker-compose logs benchmark
```

2. Remove and recreate:
```bash
make clean-all
make build
make up
```

## Analysis Issues

### Problem: "No results found"

**Symptom:**
```
make analyze
Error: No results found
```

**Cause:** No benchmark results in `results/` directory.

**Solution:**

1. Check results directory:
```bash
ls -la results/*.json
```

2. Run a benchmark first:
```bash
make bench-quick
```

3. If results exist but not found, check pattern:
```bash
# Makefile looks for *_statistical_*.json
# Make sure your results match this pattern
ls -t results/*_statistical_*.json
```

### Problem: "scipy not available"

**Symptom:**
```
Warning: scipy not available. Install with: pip install scipy numpy
```

**Cause:** Requirements not installed in Docker image.

**Solution:**

1. Rebuild Docker image:
```bash
make build
```

2. Verify inside container:
```bash
docker-compose exec benchmark pip list | grep scipy
```

## Plotting Issues

### Problem: "No benchmark results found"

**Symptom:**
```
make plot
Error: No benchmark results found in results/
```

**Solution:**

1. Ensure results exist:
```bash
ls results/*.json
```

2. If no results, run benchmarks first:
```bash
make bench-quick
make plot
```

### Problem: Plots show no data or errors

**Cause:** Invalid JSON or incompatible result format.

**Solution:**

1. Validate JSON:
```bash
cat results/latest.json | jq .
```

2. Check format matches expected structure:
```bash
cat results/latest.json | jq '.results[0]'
# Should show: concurrency, p50_latency, p95_latency, etc.
```

## Performance Issues

### Problem: Benchmarks take much longer than expected

**Expected vs Actual:**
- bench-quick: ~15-20 min expected, taking 1+ hour
- bench-statistical: ~3-4 hours expected, taking 8+ hours

**Causes and Solutions:**

1. **System under load:**
```bash
# Check CPU/memory usage
top -l 1 | head -20

# Close unnecessary apps
# Close browsers, IDEs, etc.
```

2. **Disk I/O bottleneck:**
```bash
# Check disk activity
iostat -d 1

# If high, close apps doing disk I/O
# Or run benchmark when system is idle
```

3. **Thermal throttling (MacBooks):**
```bash
# Check if CPU is thermal throttling
sudo powermetrics --samplers smc | grep -i temp

# If temps > 90°C, let system cool down
# Use laptop on hard surface, not blanket/pillow
```

4. **Too many concurrent tasks:**
```bash
# Reduce concurrency in Ollama
OLLAMA_NUM_PARALLEL=1 make up

# Run benchmarks with lower concurrency
docker-compose exec benchmark python bench_improved.py \
  --concurrency 1,2  # Skip 4,8
```

## Statistical Analysis Issues

### Problem: "Insufficient samples for CI"

**Symptom:**
```
p50 Latency:
  Mean: 151.3s
  Note: Insufficient samples for CI
```

**Cause:** Only 1 trial completed (need at least 2 for confidence intervals).

**Solution:**

1. Ensure you're running multiple trials:
```bash
# Not this:
make bench-quick  # Only 1 trial

# Use this:
make bench-improved  # 5 trials
```

2. Or run custom benchmark with more trials:
```bash
docker-compose exec benchmark python bench_improved.py \
  --model phi3:mini \
  --concurrency 1,2 \
  --trials 5
```

### Problem: "No significant difference detected" but results look different

**Symptom:**
```
p_value: 0.0742
significant_at_0.05: false
```

**Cause:** High variance, insufficient statistical power, or truly no difference.

**Solutions:**

1. Increase trials for more statistical power:
```bash
docker-compose exec benchmark python bench_improved.py \
  --trials 10  # More trials = more power
```

2. Check coefficient of variation:
```
If CV > 20%, results are too variable for reliable comparison
```

3. Consider if difference is practically significant:
```
p=0.0742 is close to significance threshold
If mean difference is large (>20%), may be practically significant
```

## Network Issues

### Problem: Cannot reach Ollama from benchmark container

**Symptom:**
```
Error in request: client_error: ClientConnectorError
Cannot connect to host ollama:11434
```

**Cause:** Docker networking issue.

**Solutions:**

1. Check containers are on same network:
```bash
docker network inspect llama_lab_default
# Should show both ollama and benchmark containers
```

2. Restart services:
```bash
make down
make up
```

3. Test connectivity:
```bash
docker-compose exec benchmark ping ollama
docker-compose exec benchmark curl http://ollama:11434/api/tags
```

## Getting Help

If issue persists after trying solutions above:

1. **Check logs:**
```bash
docker-compose logs ollama --tail 100
docker-compose logs benchmark --tail 100
```

2. **Capture system info:**
```bash
# Hardware
system_profiler SPHardwareDataType

# Docker version
docker --version
docker-compose --version

# Disk space
df -h

# Memory
vm_stat
```

3. **Create minimal reproduction:**
```bash
# Single request test
docker-compose exec benchmark python -c "
import asyncio
import aiohttp

async def test():
    async with aiohttp.ClientSession() as session:
        async with session.post(
            'http://ollama:11434/api/generate',
            json={'model': 'phi3:mini', 'prompt': 'Hi', 'stream': False}
        ) as response:
            print(await response.json())

asyncio.run(test())
"
```

4. **Report issue:**
   - Include error message
   - Include system info
   - Include minimal reproduction
   - Check existing issues first
