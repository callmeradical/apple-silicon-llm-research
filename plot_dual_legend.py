#!/usr/bin/env python3
"""
Plot benchmark results with a clear, consistent key:
- Model → line style (one style per model across all plots)
- Trial → color (one color per trial across models)

Usage:
  python plot_dual_legend.py <input_dir> <output_dir>

Notes:
- Set a non-interactive backend and cap BLAS threads to avoid crashes on macOS:
    MPLBACKEND=Agg OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
      python plot_dual_legend.py results/gamma results/gamma
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import matplotlib

# Default to a headless backend if none provided by environment
if matplotlib.get_backend().lower() not in {"agg", "pdf", "svg"}:
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


def _load(path: Path) -> dict:
    with open(path, "r") as f:
        return json.load(f)


def _trial_label(name: str) -> str:
    m = re.search(r"trial_(\d+)", name)
    if m:
        return f"Trial {m.group(1)}"
    if "merged" in name:
        return "Merged"
    if "validation" in name:
        return "Validation"
    return "Run"


def _collect(input_dir: Path) -> dict[str, list[tuple[str, dict]]]:
    grouped: dict[str, list[tuple[str, dict]]] = {}
    for p in sorted(input_dir.glob("*.json")):
        data = _load(p)
        model = data.get("model", "unknown")
        grouped.setdefault(model, []).append((_trial_label(p.name), data))
    return grouped


# One marker shape per model (line style stays solid)
MODEL_MARKERS = {
    "phi3:mini": "o",     # circle
    "llama3.2:3b": "s",   # square
    "mistral:7b": "^",    # triangle up
}
DEFAULT_MARKERS = ["o", "s", "^", "D", "v", "P"]


# One color per trial (numbered trials only by default)
TRIAL_NAMES = ["Trial 1", "Trial 2", "Trial 3", "Trial 4", "Trial 5"]
TRIAL_COLORS = {
    "Trial 1": "#1f77b4",
    "Trial 2": "#ff7f0e",
    "Trial 3": "#2ca02c",
    "Trial 4": "#d62728",
    "Trial 5": "#9467bd",
}

# Optional extras (disabled by default)
EXTRA_ORDER = ["Merged", "Validation", "Run"]
EXTRA_COLORS = {
    "Merged": "#000000",
    "Validation": "#17becf",
    "Run": "#7f7f7f",
}


def _marker_for_model(model: str, idx: int) -> str:
    return MODEL_MARKERS.get(model, DEFAULT_MARKERS[idx % len(DEFAULT_MARKERS)])


def _color_for_label(label: str) -> str:
    if label in TRIAL_COLORS:
        return TRIAL_COLORS[label]
    if label in EXTRA_COLORS:
        return EXTRA_COLORS[label]
    return "#7f7f7f"


def _series_xy(data: dict, key: str) -> tuple[list[int], list[float]]:
    results = data.get("results", [])
    xs = [int(r["concurrency"]) for r in results]
    ys = [float(r[key]) for r in results]
    return xs, ys


def _add_dual_legend(ax, grouped, order_labels):
    present_trials = []
    for t in order_labels:
        if any(any(tr == t for tr, _ in items) for items in grouped.values()):
            present_trials.append(t)

    trial_handles = [
        Line2D([0], [0], color=_color_for_label(t), lw=2, label=t) for t in present_trials
    ]
    leg1 = ax.legend(handles=trial_handles, title="Trials", loc="upper left", frameon=False)
    ax.add_artist(leg1)

    model_handles = []
    for idx, m in enumerate(grouped.keys()):
        mk = _marker_for_model(m, idx)
        model_handles.append(
            Line2D([0], [0], color="#333333", lw=0, marker=mk, markersize=8,
                   markerfacecolor="none", label=m)
        )
    ax.legend(handles=model_handles, title="Models", loc="lower right", frameon=False)


def _plot(grouped, key: str, ylabel: str, title: str, out_png: Path, order_labels) -> None:
    fig, ax = plt.subplots(figsize=(12, 7))
    for idx, (model, items) in enumerate(grouped.items()):
        mk = _marker_for_model(model, idx)
        sort_index = {name: i for i, name in enumerate(order_labels)}
        items_sorted = sorted(items, key=lambda x: sort_index.get(x[0], 999))
        for trial, data in items_sorted:
            # Skip extras unless included in order_labels
            if trial not in order_labels:
                continue
            xs, ys = _series_xy(data, key)
            ax.plot(
                xs, ys,
                linestyle="-",
                color=_color_for_label(trial),
                linewidth=2,
                marker=mk,
                markersize=7,
                markerfacecolor="none",
                markeredgecolor=_color_for_label(trial),
                markevery=1,
                label="_nolegend_",
            )
    ax.set_xlabel("Concurrent Requests")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    _add_dual_legend(ax, grouped, order_labels)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Saved: {out_png}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot LLM concurrency results with model markers and trial colors")
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--include-merged", action="store_true", help="Include merged lines in the Trials legend and plots")
    parser.add_argument("--include-validation", action="store_true", help="Include validation lines in the Trials legend and plots")
    parser.add_argument("--include-run", action="store_true", help="Include generic run lines in the Trials legend and plots")
    parser.add_argument("--include-extras", action="store_true", help="Include all extras: merged, validation, and run")
    args = parser.parse_args()

    input_dir = args.input_dir
    output_dir = args.output_dir
    if not input_dir.is_dir():
        print(f"No benchmark results found in {input_dir}")
        return 1
    output_dir.mkdir(parents=True, exist_ok=True)

    grouped = _collect(input_dir)
    if not grouped:
        print(f"No valid benchmark data found in {input_dir}")
        return 1

    order_labels = list(TRIAL_NAMES)
    if args.include_extras or args.include_merged:
        order_labels.append("Merged")
    if args.include_extras or args.include_validation:
        order_labels.append("Validation")
    if args.include_extras or args.include_run:
        order_labels.append("Run")

    _plot(grouped, "tok_per_sec", "Tokens per Second", "Throughput vs Concurrency", output_dir / "throughput_comparison.png", order_labels)
    _plot(grouped, "p50_latency", "p50 Latency (seconds)", "p50 Latency vs Concurrency", output_dir / "p50_latency_comparison.png", order_labels)
    _plot(grouped, "p95_latency", "p95 Latency (seconds)", "p95 Latency vs Concurrency", output_dir / "p95_latency_comparison.png", order_labels)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
