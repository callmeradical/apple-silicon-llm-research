# Repository Guidelines

## Project Structure & Module Organization
- Repository: https://github.com/callmeradical/apple-silicon-llm-research
- `src/`: Python benchmarking and analysis scripts (e.g., `bench_improved.py`, `bench_m1_concurrency.py`, `plot_results.py`, `stats_analysis.py`, `merge_trials.py`, `system_monitor.py`).
- `results/`: JSON outputs and generated plots (Gamma/Beta runs create timestamped files).
- `docs/`: Setup, guides, and findings (see `docs/repository_organization.md`).
- Orchestration: `Makefile`, `Dockerfile`, `docker-compose.yml` for Beta (Docker CPU) and Gamma (native GPU via Ollama) workflows.

## Build, Test, and Development Commands
- `make help`: List available tasks and groups.
- Beta (Docker CPU): `make build`, `make up`, `make bench-improved`, `make bench-quick`, `make bench-statistical`, `make plot`, `make down`.
- Gamma (Native GPU): `make gamma-quick` (smoke), `make gamma-bench` (full), `make gamma-merge`, `make gamma-analyze`, `make gamma-all`.
- Examples:
  - Run quick GPU validation: `make gamma-quick`
  - Full Docker benchmark suite: `make bench-improved`
  - Merge and analyze: `make merge-trials && make analyze`

## Coding Style & Naming Conventions
- Python 3.x, PEP 8, 4-space indentation; keep functions small and script entry points in `src/*.py`.
- Use snake_case for files, functions, and variables. Prefer explicit args over globals.
- Result filenames follow pattern: `results/<model>_<variant>_<timestamp>.json` (e.g., `results/gamma/llama3_2_3b_trial_20240101_120000.json`).

## Testing Guidelines
- No formal unit test suite yet; validate via smoke/bench runs:
  - Quick check: `make gamma-quick` (preferred on Apple Silicon with GPU) or `make bench-quick` (Docker).
  - Verify new metrics appear correctly in JSON and plots: `make plot`.
- For analysis code, test with a small sample JSON from `results/` and confirm stats output is consistent.

## Commit & Pull Request Guidelines
- Commits: concise, imperative subject; include scope when helpful (e.g., `bench: improve timeout handling`).
- Use GitHub issues and keywords to auto-link/close (e.g., `Fixes #123`).
- Branch naming: `feature/<short-desc>` or `fix/<short-desc>`; keep focused.
- PRs: include purpose, key changes, how to reproduce, and links to related issues. Attach representative result JSON and plots (paths under `results/`).
- Prefer Draft PRs early for feedback; convert to Ready for Review when plots/metrics are attached.
- Keep changes minimal and script-scoped; update `README.md` or `docs/` if behavior or commands change.

## Security & Configuration Tips
- Prefer Gamma (native) on Apple Silicon with Ollama GPU acceleration; ensure models are locally cached before long runs.
- Docker (Beta) requires `docker` and `docker-compose`; use `make clean-all` cautiously (removes volumes/model data).
- Pin Python deps in `requirements.txt`; avoid adding network calls in benchmarking loops.
