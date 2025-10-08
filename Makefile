.PHONY: help plot-dual-gamma plot-dual-beta plot-dual-all

help:
	@echo "Plotting targets"
	@echo "  make plot-dual-gamma  # Regenerate gamma figures with model markers + trial colors"
	@echo "  make plot-dual-beta   # Regenerate beta figures with model markers + trial colors"
	@echo "  make plot-dual-all    # Regenerate both"
	@echo ""
	@echo "Tip: use conda and a headless backend to avoid GUI/BLAS issues:"
	@echo "  conda create -n llm-plots python=3.11 -y -c conda-forge && conda activate llm-plots"
	@echo "  conda install -y -c conda-forge numpy matplotlib"
	@echo "  MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 make plot-dual-gamma"

plot-env:
	@:

plot-dual-gamma: plot-env
	@echo "Regenerating gamma figures..."
	python plot_dual_legend.py results/gamma results/gamma
	@echo "✓ Wrote results/gamma/*_comparison.png"

plot-dual-beta: plot-env
	@echo "Regenerating beta figures..."
	python plot_dual_legend.py results/beta results/beta
	@echo "✓ Wrote results/beta/*_comparison.png"

plot-dual-all: plot-dual-gamma plot-dual-beta
	@echo "✓ All figures regenerated"

