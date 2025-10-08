#!/usr/bin/env python3
"""
Plot benchmark results from concurrency tests.
Creates throughput vs concurrency and latency vs concurrency charts.
Can plot single file or compare multiple models.
"""

import json
import argparse
import matplotlib.pyplot as plt
from pathlib import Path
import glob


def load_results(results_file):
    """Load results from a single JSON file."""
    with open(results_file) as f:
        return json.load(f)


def plot_single(results_file, output_dir=None):
    """Generate plots from a single benchmark result."""
    data = load_results(results_file)
    results = data["results"]
    model = data["model"]
    timestamp = data["timestamp"]

    concurrency = [r["concurrency"] for r in results]
    tok_per_sec = [r["tok_per_sec"] for r in results]
    p50_latency = [r["p50_latency"] for r in results]
    p95_latency = [r["p95_latency"] for r in results]

    # Create output directory if specified
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    else:
        output_dir = Path(".")

    # Plot 1: Throughput vs Concurrency
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(concurrency, tok_per_sec, marker='o', linewidth=2, markersize=8)
    ax.set_xlabel("Concurrent Requests", fontsize=12)
    ax.set_ylabel("Tokens per Second", fontsize=12)
    ax.set_title(f"Throughput vs Concurrency\n{model}", fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.set_xticks(concurrency)

    # Add value labels on points
    for x, y in zip(concurrency, tok_per_sec):
        ax.annotate(f'{y:.1f}', (x, y), textcoords="offset points",
                   xytext=(0, 10), ha='center', fontsize=9)

    throughput_plot = output_dir / "throughput_vs_concurrency.png"
    plt.tight_layout()
    plt.savefig(throughput_plot, dpi=150)
    print(f"Saved: {throughput_plot}")
    plt.close()

    # Plot 2: Latency vs Concurrency (p50 and p95)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(concurrency, p50_latency, marker='o', linewidth=2, markersize=8,
            label='p50 latency', color='#2ecc71')
    ax.plot(concurrency, p95_latency, marker='s', linewidth=2, markersize=8,
            label='p95 latency', color='#e74c3c')
    ax.set_xlabel("Concurrent Requests", fontsize=12)
    ax.set_ylabel("Latency (seconds)", fontsize=12)
    ax.set_title(f"Latency vs Concurrency\n{model}", fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.set_xticks(concurrency)
    ax.legend(fontsize=11)

    # Add value labels on points
    for x, y in zip(concurrency, p50_latency):
        ax.annotate(f'{y:.2f}s', (x, y), textcoords="offset points",
                   xytext=(0, -15), ha='center', fontsize=9)
    for x, y in zip(concurrency, p95_latency):
        ax.annotate(f'{y:.2f}s', (x, y), textcoords="offset points",
                   xytext=(0, 10), ha='center', fontsize=9)

    latency_plot = output_dir / "latency_vs_concurrency.png"
    plt.tight_layout()
    plt.savefig(latency_plot, dpi=150)
    print(f"Saved: {latency_plot}")
    plt.close()

    # Print summary table
    print("\nBenchmark Summary:")
    print(f"Model: {model}")
    print(f"Timestamp: {timestamp}")
    print("-" * 70)
    print(f"{'Concurrency':>12} {'p50 (s)':>10} {'p95 (s)':>10} {'tok/s':>10}")
    print("-" * 70)
    for r in results:
        print(f"{r['concurrency']:>12} {r['p50_latency']:>10.2f} "
              f"{r['p95_latency']:>10.2f} {r['tok_per_sec']:>10.1f}")


def plot_all(results_dir, output_dir=None):
    """Generate comparison plots from all benchmark results in directory."""
    results_dir = Path(results_dir)
    json_files = sorted(results_dir.glob("*.json"))

    if not json_files:
        print(f"No benchmark results found in {results_dir}")
        return

    # Load all results
    all_data = []
    for f in json_files:
        data = load_results(f)
        all_data.append(data)

    if not all_data:
        print("No valid benchmark data found")
        return

    # Create output directory
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
    else:
        output_dir = Path(".")

    # Define colors for different models
    colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6', '#1abc9c']
    markers = ['o', 's', '^', 'D', 'v', 'p']

    # Plot 1: Throughput comparison
    fig, ax = plt.subplots(figsize=(12, 7))

    for idx, data in enumerate(all_data):
        model = data["model"]
        results = data["results"]
        concurrency = [r["concurrency"] for r in results]
        tok_per_sec = [r["tok_per_sec"] for r in results]

        color = colors[idx % len(colors)]
        marker = markers[idx % len(markers)]
        ax.plot(concurrency, tok_per_sec, marker=marker, linewidth=2,
                markersize=8, label=model, color=color)

    ax.set_xlabel("Concurrent Requests", fontsize=12)
    ax.set_ylabel("Tokens per Second", fontsize=12)
    ax.set_title("Throughput vs Concurrency - All Models", fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10, loc='best')

    throughput_plot = output_dir / "throughput_comparison.png"
    plt.tight_layout()
    plt.savefig(throughput_plot, dpi=150)
    print(f"Saved: {throughput_plot}")
    plt.close()

    # Plot 2: p50 Latency comparison
    fig, ax = plt.subplots(figsize=(12, 7))

    for idx, data in enumerate(all_data):
        model = data["model"]
        results = data["results"]
        concurrency = [r["concurrency"] for r in results]
        p50_latency = [r["p50_latency"] for r in results]

        color = colors[idx % len(colors)]
        marker = markers[idx % len(markers)]
        ax.plot(concurrency, p50_latency, marker=marker, linewidth=2,
                markersize=8, label=model, color=color)

    ax.set_xlabel("Concurrent Requests", fontsize=12)
    ax.set_ylabel("p50 Latency (seconds)", fontsize=12)
    ax.set_title("p50 Latency vs Concurrency - All Models", fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10, loc='best')

    p50_plot = output_dir / "p50_latency_comparison.png"
    plt.tight_layout()
    plt.savefig(p50_plot, dpi=150)
    print(f"Saved: {p50_plot}")
    plt.close()

    # Plot 3: p95 Latency comparison
    fig, ax = plt.subplots(figsize=(12, 7))

    for idx, data in enumerate(all_data):
        model = data["model"]
        results = data["results"]
        concurrency = [r["concurrency"] for r in results]
        p95_latency = [r["p95_latency"] for r in results]

        color = colors[idx % len(colors)]
        marker = markers[idx % len(markers)]
        ax.plot(concurrency, p95_latency, marker=marker, linewidth=2,
                markersize=8, label=model, color=color)

    ax.set_xlabel("Concurrent Requests", fontsize=12)
    ax.set_ylabel("p95 Latency (seconds)", fontsize=12)
    ax.set_title("p95 Latency vs Concurrency - All Models", fontsize=14, fontweight='bold')
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=10, loc='best')

    p95_plot = output_dir / "p95_latency_comparison.png"
    plt.tight_layout()
    plt.savefig(p95_plot, dpi=150)
    print(f"Saved: {p95_plot}")
    plt.close()

    # Print comparison table
    print("\n" + "=" * 90)
    print("BENCHMARK COMPARISON - ALL MODELS")
    print("=" * 90)

    for data in all_data:
        model = data["model"]
        results = data["results"]
        print(f"\n{model}:")
        print("-" * 70)
        print(f"{'Concurrency':>12} {'p50 (s)':>10} {'p95 (s)':>10} {'tok/s':>10}")
        print("-" * 70)
        for r in results:
            print(f"{r['concurrency']:>12} {r['p50_latency']:>10.2f} "
                  f"{r['p95_latency']:>10.2f} {r['tok_per_sec']:>10.1f}")


def main():
    parser = argparse.ArgumentParser(description="Plot benchmark results")
    parser.add_argument(
        "input",
        nargs='?',
        help="JSON results file or directory (default: results/)"
    )
    parser.add_argument(
        "--output-dir",
        default="results",
        help="Directory to save plots (default: results)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Plot all results in directory for comparison"
    )

    args = parser.parse_args()

    # Determine input
    if args.input:
        input_path = Path(args.input)
    else:
        input_path = Path("results")

    # Plot all or single
    if args.all or (input_path.is_dir()):
        plot_all(input_path, args.output_dir)
    elif input_path.is_file():
        plot_single(input_path, args.output_dir)
    else:
        print(f"Error: {input_path} not found")
        return 1


if __name__ == "__main__":
    main()
