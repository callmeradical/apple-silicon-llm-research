FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# Set working directory
WORKDIR /app

# Copy Python requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY bench_m1_concurrency.py .
COPY bench_improved.py .
COPY plot_results.py .
COPY prompts.py .
COPY stats_analysis.py .
COPY system_monitor.py .
COPY merge_trials.py .

# Create results directory
RUN mkdir -p /app/results

# Default command
CMD ["bash"]
