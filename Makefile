.PHONY: help build up down pull-models bench bench-all plot clean clean-all logs

help:
	@echo "LLaMA Lab - Docker Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make build        Build Docker images"
	@echo "  make up           Start all services"
	@echo "  make pull-models  Download all benchmark models"
	@echo ""
	@echo "Benchmarking:"
	@echo "  make bench        Run concurrency benchmark (mistral, default)"
	@echo "  make bench-all    Run benchmarks on all models"
	@echo "  make plot         Generate comparison plots from all results"
	@echo ""
	@echo "Management:"
	@echo "  make logs         Show Ollama service logs"
	@echo "  make down         Stop all services"
	@echo "  make clean        Stop services and remove containers"
	@echo "  make clean-all    Stop services, remove containers and volumes"

build:
	@echo "Building Docker images..."
	docker-compose build

up:
	@echo "Starting services..."
	docker-compose up -d
	@echo "Waiting for Ollama to start..."
	@sleep 5
	@echo "✓ Services started. Ollama available at http://localhost:11434"

down:
	@echo "Stopping services..."
	docker-compose down

pull-models:
	@echo "Pulling benchmark models (this may take a while)..."
	@echo "Pulling phi3:mini..."
	docker-compose exec ollama ollama pull phi3:mini
	@echo "Pulling mistral:7b..."
	docker-compose exec ollama ollama pull mistral:7b
	@echo "Pulling llama3.2:3b..."
	docker-compose exec ollama ollama pull llama3.2:3b
	@echo "✓ All models pulled successfully"

logs:
	@echo "Showing Ollama service logs (Ctrl+C to exit)..."
	docker-compose logs -f ollama

bench:
	@echo "Running concurrency benchmark on mistral:7b..."
	docker-compose exec benchmark python bench_m1_concurrency.py \
		--model mistral:7b \
		--concurrency 1,2,4,8 \
		--output results/mistral_7b_$$(date +%Y%m%d_%H%M%S).json
	@echo "✓ Benchmark complete. Results saved in results/"

bench-all:
	@echo "Running benchmarks on all models..."
	@echo ""
	@echo "=== Benchmarking Phi-3 Mini ==="
	docker-compose exec benchmark python bench_m1_concurrency.py \
		--model phi3:mini \
		--concurrency 1,2,4,8 \
		--output results/phi3_mini_$$(date +%Y%m%d_%H%M%S).json
	@sleep 2
	@echo ""
	@echo "=== Benchmarking Mistral 7B ==="
	docker-compose exec benchmark python bench_m1_concurrency.py \
		--model mistral:7b \
		--concurrency 1,2,4,8 \
		--output results/mistral_7b_$$(date +%Y%m%d_%H%M%S).json
	@sleep 2
	@echo ""
	@echo "=== Benchmarking LLaMA 3.2 3B ==="
	docker-compose exec benchmark python bench_m1_concurrency.py \
		--model llama3.2:3b \
		--concurrency 1,2,4,8 \
		--output results/llama3_3b_$$(date +%Y%m%d_%H%M%S).json
	@echo ""
	@echo "✓ All benchmarks complete. Results saved in results/"

plot:
	@echo "Generating comparison plots from all results..."
	@if [ -z "$$(ls -t results/*.json 2>/dev/null | head -1)" ]; then \
		echo "Error: No benchmark results found in results/"; \
		echo "Run 'make bench' or 'make bench-all' first"; \
		exit 1; \
	fi
	docker-compose exec benchmark python plot_results.py --all --output-dir results
	@echo "✓ Comparison plots generated in results/"

clean:
	@echo "Stopping services and removing containers..."
	docker-compose down
	@echo "✓ Cleanup complete"

clean-all:
	@echo "Stopping services, removing containers and volumes..."
	docker-compose down -v
	@echo "✓ Full cleanup complete (model data removed)"
