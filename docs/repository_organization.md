# Repository Organization

**Date:** October 8, 2025
**Status:** Reorganized and cleaned up

---

## Overview

This document describes the organization of the llama_lab repository after the cleanup and restructuring completed on October 8, 2025.

The repository has been reorganized to separate source code, documentation, findings, and guides into logical directories, making it easier to navigate and maintain.

---

## Directory Structure

```
llama_lab/
├── README.md                    # Project overview and quick start
├── CLAUDE.md                    # Claude Code instructions (REQUIRED in root)
├── Makefile                     # Build and benchmark automation
├── Dockerfile                   # Docker image definition (case-sensitive)
├── docker-compose.yml           # Docker services configuration
├── requirements.txt             # Python dependencies
│
├── src/                         # Source code
│   ├── bench_improved.py        # Main benchmark script (beta/gamma)
│   ├── bench_m1_concurrency.py  # Legacy alpha benchmark
│   ├── merge_trials.py          # Merge trial results
│   ├── plot_results.py          # Generate comparison plots
│   ├── stats_analysis.py        # Statistical analysis
│   ├── system_monitor.py        # System resource monitoring
│   └── prompts.py               # Prompt library (50+ prompts)
│
├── docs/                        # Documentation
│   ├── experiment_complete.md   # Final experiment summary
│   ├── repository_organization.md  # This file
│   │
│   ├── setup/                   # Setup and configuration guides
│   │   ├── enabling_gpu.md      # GPU acceleration guide
│   │   ├── gamma_setup.md       # Gamma phase setup
│   │   └── gamma_run.md         # Gamma phase run guide
│   │
│   ├── guides/                  # User guides and references
│   │   ├── benchmarking.md      # How to run benchmarks
│   │   ├── timeout_rationale.md # Timeout design decisions
│   │   └── troubleshooting.md   # Common issues and solutions
│   │
│   ├── findings/                # Experiment results and analysis
│   │   ├── beta_vs_gamma.md     # CPU vs GPU comparison
│   │   ├── scaling_dynamics.md  # Scaling analysis
│   │   ├── statistical.md       # Statistical findings
│   │   ├── validation.md        # Validation results
│   │   ├── postmortem.md        # Methodological issues
│   │   ├── alpha_critique.md    # Alpha phase critique
│   │   └── analysis_gap.md      # Analysis gaps identified
│   │
│   └── archive/                 # Deprecated/historical docs
│       ├── experiment_changelog.md
│       ├── experiment_improvements.md
│       ├── FINDINGS.md
│       ├── IMPLEMENTATION_SUMMARY.md
│       ├── project_details.md
│       └── project_overview.md
│
└── results/                     # Benchmark results
    ├── gamma/                   # Gamma (GPU) results
    │   ├── *_merged_*.json      # Merged trial results
    │   └── *_trial_*.json       # Individual trials
    └── *.json                   # Beta (CPU) results
```

---

## Key Files

### Entry Points

- **README.md** - Start here for project overview and quick start
- **CLAUDE.md** - Project instructions for Claude Code sessions
- **docs/experiment_complete.md** - Complete summary of all experiment phases
- **Makefile** - All available commands (run `make help`)

### Source Code (`src/`)

All Python scripts are now in the `src/` directory:

- `bench_improved.py` - Primary benchmark script used for beta and gamma phases
- `system_monitor.py` - Resource monitoring (CPU, memory, GPU)
- `stats_analysis.py` - Statistical analysis with confidence intervals
- `merge_trials.py` - Combine multiple trial results
- `prompts.py` - Library of 50+ diverse prompts for testing

### Documentation (`docs/`)

Documentation is organized into four categories:

1. **setup/** - Getting started guides
   - GPU acceleration setup
   - Gamma phase configuration
   - Run instructions

2. **guides/** - User reference guides
   - Benchmarking guide
   - Timeout rationale
   - Troubleshooting

3. **findings/** - Experiment results
   - CPU vs GPU comparison
   - Scaling analysis
   - Statistical findings
   - Methodological issues

4. **archive/** - Historical documents
   - Old experiment logs
   - Superseded documentation

---

## Common Commands

All commands use `make` - run `make help` to see all options.

### Recommended (Gamma/GPU)

```bash
make gamma-quick    # Quick GPU test (~10-15 min)
make gamma-bench    # Full GPU benchmark (~45-60 min)
make gamma-all      # Complete suite
```

### Legacy (Beta/Docker CPU)

```bash
make build          # Build Docker images
make bench          # Run Docker benchmark
```

### Analysis

```bash
make plot           # Generate comparison plots
make analyze        # Statistical analysis
```

---

## Navigation Guide

### "I want to..."

- **Run a quick test** → `make gamma-quick`
- **Set up GPU acceleration** → `docs/setup/enabling_gpu.md`
- **See experiment results** → `docs/findings/beta_vs_gamma.md`
- **Understand the findings** → `docs/experiment_complete.md`
- **Run benchmarks** → `docs/guides/benchmarking.md`
- **Fix an issue** → `docs/guides/troubleshooting.md`
- **Modify the code** → `src/bench_improved.py`
- **Add new prompts** → `src/prompts.py`

### "I'm looking for..."

- **GPU setup instructions** → `docs/setup/gamma_setup.md`
- **Performance comparison** → `docs/findings/beta_vs_gamma.md`
- **Scaling analysis** → `docs/findings/scaling_dynamics.md`
- **Methodological issues** → `docs/findings/postmortem.md`
- **Benchmark results** → `results/` or `results/gamma/`

---

## Changes from Previous Organization

### What Changed

**Before reorganization:**
- Python scripts scattered in root directory
- 11+ markdown files in root
- No clear separation of findings vs guides
- Hard to find specific documentation

**After reorganization:**
- All code in `src/`
- Documentation organized by purpose
- Clear hierarchy: setup → guides → findings
- Root directory kept minimal

### Files Moved

**To `src/`:**
- All `.py` files (7 scripts)

**To `docs/setup/`:**
- `GAMMA_SETUP_GPU.md` → `gamma_setup.md`
- `GAMMA_RUN_GUIDE.md` → `gamma_run.md`
- `enabling_gpu_acceleration.md` → `enabling_gpu.md`

**To `docs/guides/`:**
- `improved_benchmarks_guide.md` → `benchmarking.md`
- `timeout_rationale.md` (already in docs/)
- `troubleshooting.md` (already in docs/)

**To `docs/findings/`:**
- `BETA_VS_GAMMA_COMPARISON.md` → `beta_vs_gamma.md`
- `FINDINGS_SCALING_DYNAMICS.md` → `scaling_dynamics.md`
- `STATISTICAL_FINDINGS.md` → `statistical.md`
- `VALIDATION_FINDINGS.md` → `validation.md`
- `EXPERIMENT_POSTMORTEM.md` → `postmortem.md`
- `EXPERIMENT_CRITIQUE.md` → `alpha_critique.md`
- `ANALYSIS_GAP_CPU_GPU.md` → `analysis_gap.md`

**To `docs/archive/`:**
- Old experiment logs
- Deprecated documentation
- Historical project overviews

### Updated References

The following files were updated to reference new paths:
- `Makefile` - All Python script references now use `src/`
- `Dockerfile` - Updated to copy `src/` directory
- `CLAUDE.md` - Updated script path in example
- `docs/experiment_complete.md` - Updated all file references
- `docs/repository_organization.md` - Updated directory structure

---

## For Future Contributors

### Adding New Code

- Python scripts → `src/`
- Tests (if added) → `src/tests/`
- Keep source code separate from documentation

### Adding New Documentation

- Setup guides → `docs/setup/`
- User guides → `docs/guides/`
- Experiment results → `docs/findings/`
- Outdated docs → `docs/archive/`

### Naming Conventions

- Use lowercase with underscores for Python: `my_script.py`
- Use lowercase with underscores for docs: `my_guide.md`
- Use descriptive names: `beta_vs_gamma.md` not `comparison.md`

### Required File Names and Locations

**IMPORTANT:** Some files require specific names/locations:

- **`CLAUDE.md`** - MUST be in root directory with this exact name (Claude Code requirement)
- **`README.md`** - Uppercase convention (standard)
- **`Dockerfile`** - Case-sensitive (Docker requirement)
- **`Makefile`** - Case-sensitive (make requirement)
- **`docker-compose.yml`** - Lowercase (Docker Compose requirement)
- **`requirements.txt`** - Lowercase (pip requirement)

**Do not rename or move these files** - they are required by their respective tools.

---

## Maintenance Notes

### Clean Structure Benefits

1. **Easier onboarding** - New users can find docs quickly
2. **Better git history** - Changes grouped by category
3. **Clearer purpose** - Each directory has single responsibility
4. **Scalable** - Easy to add new findings or guides

### Structure Principles

- **Root is minimal** - Only essential files
- **Code is separate** - All scripts in `src/`
- **Docs are organized** - By purpose, not chronology
- **Archive exists** - Old docs preserved but separated

---

## Repository Statistics

**After reorganization:**

```
Total files: ~60
  Source code: 7 files (src/)
  Documentation: 16 files (docs/)
  Results: 30+ data files (results/)
  Config: 5 files (root)
```

**Directory sizes:**
- `src/` - 7 Python scripts
- `docs/setup/` - 3 setup guides
- `docs/guides/` - 3 user guides
- `docs/findings/` - 7 analysis documents
- `docs/archive/` - 6 historical documents
- `results/` - 30+ benchmark results

---

## Summary

The repository is now organized with a clear separation of concerns:

- **Root** - Essential files only (README, Makefile, configs)
- **src/** - All source code
- **docs/** - All documentation, organized by purpose
- **results/** - All benchmark data

This structure makes it easy to:
1. Find what you need quickly
2. Understand the project layout
3. Contribute new code or documentation
4. Maintain the codebase over time

**Status:** ✅ Repository cleanup complete and documented

---

**Last updated:** October 8, 2025
