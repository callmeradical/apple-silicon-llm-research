.PHONY: help build up down pull-models bench bench-all bench-improved bench-statistical bench-quick analyze merge-trials plot clean clean-all logs

help:
	@echo "LLaMA Lab - Docker Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make build        Build Docker images"
	@echo "  make up           Start all services"
	@echo "  make pull-models  Download all benchmark models"
	@echo ""
	@echo "Benchmarking (Original):"
	@echo "  make bench        Run concurrency benchmark (mistral, default)"
	@echo "  make bench-all    Run benchmarks on all models"
	@echo ""
	@echo "Benchmarking (Improved):"
	@echo "  make bench-improved       Run improved benchmark with timeouts (5 trials)"
	@echo "  make bench-statistical    Run statistical benchmark (5 trials, cold starts)"
	@echo "  make bench-quick          Quick test (1 trial, 2 concurrency levels)"
	@echo "  make merge-trials         Merge separate trial files into combined results"
	@echo ""
	@echo "Analysis:"
	@echo "  make analyze      Run statistical analysis on latest results"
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

bench-improved:
	@echo "Running improved benchmark on all models (5 trials, timeout=180s)..."
	@for model in phi3:mini mistral:7b llama3.2:3b; do \
		echo "\n=== Benchmarking $$model ==="; \
		docker-compose exec benchmark python bench_improved.py \
			--model $$model \
			--concurrency 1,2,4,8 \
			--trials 5 \
			--timeout 180 \
			--prompt-category medium_technical \
			--prompts-per-trial 20 \
			--output results/$$(echo $$model | tr ':' '_' | tr '.' '_')_improved_$$(date +%Y%m%d_%H%M%S).json; \
		sleep 3; \
	done
	@echo "✓ Improved benchmark complete for all models"

bench-statistical:
	@echo "Running statistical benchmark with cold starts (all models, 5 trials)..."
	@for model in phi3:mini mistral:7b llama3.2:3b; do \
		echo "\n=== Benchmarking $$model (with cold starts between trials) ==="; \
		for trial in 1 2 3 4 5; do \
			echo "Trial $$trial/5"; \
			if [ $$trial -gt 1 ]; then \
				echo "🔄 Restarting Ollama for cold start..."; \
				docker-compose restart ollama; \
				echo "Waiting for Ollama to be ready..."; \
				for i in {1..30}; do \
					if docker-compose exec ollama curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then \
						echo "✓ Ollama ready"; \
						break; \
					fi; \
					sleep 2; \
				done; \
			fi; \
			docker-compose exec benchmark python bench_improved.py \
				--model $$model \
				--concurrency 1,2,4,8 \
				--trials 1 \
				--timeout 600 \
				--prompt-category mixed \
				--prompts-per-trial 20 \
				--output results/$$(echo $$model | tr ':' '_' | tr '.' '_')_trial_$$trial_$$(date +%Y%m%d_%H%M%S).json; \
		done; \
	done
	@echo "✓ Statistical benchmarks complete"

bench-quick:
	@echo "Running quick validation benchmark on all models (1 trial, concurrency 1,2)..."
	@for model in phi3:mini mistral:7b llama3.2:3b; do \
		echo "\n=== Quick test: $$model ==="; \
		docker-compose exec benchmark python bench_improved.py \
			--model $$model \
			--concurrency 1,2 \
			--trials 1 \
			--timeout 180 \
			--prompts-per-trial 5 \
			--output results/quick_$$(echo $$model | tr ':' '_' | tr '.' '_')_$$(date +%Y%m%d_%H%M%S).json; \
	done
	@echo "✓ Quick test complete for all models"

merge-trials:
	@echo "Merging trial files into combined results..."
	@for model in phi3_mini mistral_7b llama3_2_3b; do \
		pattern="results/$${model}_trial_*.json"; \
		if ls $$pattern 1> /dev/null 2>&1; then \
			echo "Merging $$model trials..."; \
			docker-compose exec benchmark python merge_trials.py \
				"$$pattern" \
				--output results/$${model}_statistical_merged_$$(date +%Y%m%d_%H%M%S).json; \
		fi; \
	done
	@echo "✓ Trial merging complete"

analyze:
	@echo "Running statistical analysis on latest results..."
	@latest=$$(ls -t results/*_statistical_*.json results/*_merged_*.json 2>/dev/null | head -1); \
	if [ -z "$$latest" ]; then \
		latest=$$(ls -t results/*.json 2>/dev/null | head -1); \
	fi; \
	if [ -z "$$latest" ]; then \
		echo "Error: No results found"; \
		exit 1; \
	fi; \
	echo "Analyzing: $$latest"; \
	docker-compose exec benchmark python stats_analysis.py "$$latest"

clean:
	@echo "Stopping services and removing containers..."
	docker-compose down
	@echo "✓ Cleanup complete"

clean-all:
	@echo "Stopping services, removing containers and volumes..."
	docker-compose down -v
	@echo "✓ Full cleanup complete (model data removed)"
