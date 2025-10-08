#!/usr/bin/env python3
"""
Merge multiple trial files into a single results file.
Used after bench-statistical runs trials separately with cold starts.
"""

import json
import argparse
import glob
from pathlib import Path
from datetime import datetime


def merge_trial_files(pattern, output_file):
    """
    Merge multiple trial JSON files into single results file.

    Args:
        pattern: Glob pattern to match trial files (e.g., "results/phi3_mini_trial_*.json")
        output_file: Output file path

    Returns:
        Dict with merged results
    """
    files = sorted(glob.glob(pattern))

    if not files:
        print(f"No files found matching: {pattern}")
        return None

    print(f"Found {len(files)} trial files to merge")

    # Load first file to get structure
    with open(files[0]) as f:
        merged = json.load(f)

    # Extract model and config from first file
    model = merged.get("model", "unknown")
    config = merged.get("configuration", {})

    # Collect all results
    all_results = []
    for i, filepath in enumerate(files, 1):
        print(f"  Loading {filepath}")
        with open(filepath) as f:
            data = json.load(f)

        # Add results with trial number
        for result in data.get("results", []):
            result["trial"] = i
            result["source_file"] = Path(filepath).name
            all_results.append(result)

    # Create merged output
    output = {
        "timestamp": datetime.now().isoformat(),
        "model": model,
        "configuration": config,
        "configuration_note": "Merged from multiple trial runs with cold starts between trials",
        "source_files": [Path(f).name for f in files],
        "results": all_results,
    }

    # Calculate summary statistics
    by_concurrency = {}
    for r in all_results:
        c = r["concurrency"]
        if c not in by_concurrency:
            by_concurrency[c] = []
        by_concurrency[c].append(r)

    import statistics
    output["summary"] = {
        str(c): {
            "trials": len(by_concurrency[c]),
            "mean_p50": statistics.mean([t["p50_latency"] for t in by_concurrency[c]]),
            "mean_p95": statistics.mean([t["p95_latency"] for t in by_concurrency[c]]),
            "mean_tok_per_sec": statistics.mean([t["tok_per_sec"] for t in by_concurrency[c]]),
        }
        for c in sorted(by_concurrency.keys())
    }

    # Write output
    with open(output_file, "w") as f:
        json.dump(output, f, indent=2)

    print(f"\n✓ Merged {len(all_results)} results into {output_file}")

    return output


def main():
    parser = argparse.ArgumentParser(description="Merge trial files into single results file")
    parser.add_argument(
        "pattern",
        help="Glob pattern for trial files (e.g., 'results/phi3_mini_trial_*.json')"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output file path"
    )

    args = parser.parse_args()

    result = merge_trial_files(args.pattern, args.output)

    if result:
        print("\nMerged summary:")
        print(f"  Model: {result['model']}")
        print(f"  Total results: {len(result['results'])}")
        print(f"  Concurrency levels: {sorted(result['summary'].keys())}")


if __name__ == "__main__":
    main()
