#!/usr/bin/env python3
"""
Statistical analysis tools for benchmark results.
Provides confidence intervals, significance testing, and outlier detection.
"""

import json
import statistics
from pathlib import Path
from typing import List, Dict, Any

try:
    import numpy as np
    from scipy import stats as scipy_stats
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False
    print("Warning: scipy not available. Install with: pip install scipy numpy")


def load_results(filepath):
    """Load benchmark results from JSON file."""
    with open(filepath) as f:
        return json.load(f)


def calculate_confidence_interval(data, confidence=0.95):
    """
    Calculate mean and confidence interval for a dataset.

    Args:
        data: List of numeric values
        confidence: Confidence level (default 0.95 for 95% CI)

    Returns:
        Dict with mean, ci_lower, ci_upper, margin_of_error
    """
    if not data:
        return None

    n = len(data)
    mean = statistics.mean(data)

    if n < 2:
        return {
            "mean": mean,
            "ci_lower": mean,
            "ci_upper": mean,
            "margin_of_error": 0,
            "note": "Insufficient samples for CI"
        }

    if HAS_SCIPY:
        # Use scipy for accurate t-distribution
        se = scipy_stats.sem(data)
        margin = se * scipy_stats.t.ppf((1 + confidence) / 2, n - 1)
    else:
        # Fallback: use normal approximation
        stdev = statistics.stdev(data)
        se = stdev / (n ** 0.5)
        # Approximate z-score for 95% CI
        z_score = 1.96 if confidence == 0.95 else 2.576
        margin = se * z_score

    return {
        "mean": mean,
        "ci_lower": mean - margin,
        "ci_upper": mean + margin,
        "margin_of_error": margin,
        "sample_size": n,
        "std_dev": statistics.stdev(data) if n > 1 else 0
    }


def compare_models_ttest(model_a_data, model_b_data):
    """
    Perform two-sample t-test to compare two models.

    Args:
        model_a_data: List of measurements for model A
        model_b_data: List of measurements for model B

    Returns:
        Dict with test results and interpretation
    """
    if not HAS_SCIPY:
        return {
            "error": "scipy required for t-test",
            "install": "pip install scipy"
        }

    if len(model_a_data) < 2 or len(model_b_data) < 2:
        return {
            "error": "Need at least 2 samples per model",
            "samples_a": len(model_a_data),
            "samples_b": len(model_b_data)
        }

    t_stat, p_value = scipy_stats.ttest_ind(model_a_data, model_b_data)

    mean_a = statistics.mean(model_a_data)
    mean_b = statistics.mean(model_b_data)
    diff = mean_a - mean_b
    diff_pct = (diff / mean_b) * 100 if mean_b != 0 else float('inf')

    is_significant = p_value < 0.05

    interpretation = (
        f"Model A {'is significantly' if is_significant else 'is not significantly'} "
        f"different from Model B (p={p_value:.4f}). "
        f"Mean difference: {diff:.2f} ({diff_pct:+.1f}%)"
    )

    return {
        "t_statistic": t_stat,
        "p_value": p_value,
        "significant_at_0.05": is_significant,
        "mean_a": mean_a,
        "mean_b": mean_b,
        "difference": diff,
        "difference_pct": diff_pct,
        "interpretation": interpretation
    }


def detect_outliers(data, method="iqr"):
    """
    Detect outliers using IQR or Z-score method.

    Args:
        data: List of numeric values
        method: "iqr" (Interquartile Range) or "zscore"

    Returns:
        Dict with outlier info and cleaned data
    """
    if len(data) < 4:
        return {
            "outliers": [],
            "outlier_count": 0,
            "outlier_pct": 0.0,
            "cleaned_data": data,
            "note": "Too few samples for outlier detection"
        }

    if method == "iqr":
        q1 = statistics.quantiles(data, n=4)[0]
        q3 = statistics.quantiles(data, n=4)[2]
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = [x for x in data if x < lower or x > upper]

    elif method == "zscore":
        if not HAS_SCIPY:
            return {"error": "scipy required for z-score method"}

        mean = statistics.mean(data)
        stdev = statistics.stdev(data)
        z_scores = [(x - mean) / stdev for x in data]
        outliers = [data[i] for i, z in enumerate(z_scores) if abs(z) > 3]

    else:
        raise ValueError(f"Unknown method: {method}")

    cleaned = [x for x in data if x not in outliers]

    return {
        "outliers": sorted(outliers),
        "outlier_count": len(outliers),
        "outlier_pct": (len(outliers) / len(data)) * 100,
        "cleaned_data": cleaned,
        "method": method
    }


def analyze_trial_variability(results_by_trial):
    """
    Analyze variability across multiple trials.

    Args:
        results_by_trial: List of result dicts, each with same metrics

    Returns:
        Dict with variability analysis
    """
    if len(results_by_trial) < 2:
        return {"error": "Need at least 2 trials for variability analysis"}

    metrics = {}
    for key in ["p50_latency", "p95_latency", "tok_per_sec"]:
        values = [r[key] for r in results_by_trial if key in r]
        if values:
            metrics[key] = {
                "mean": statistics.mean(values),
                "std_dev": statistics.stdev(values) if len(values) > 1 else 0,
                "min": min(values),
                "max": max(values),
                "range": max(values) - min(values),
                "coef_of_variation": (statistics.stdev(values) / statistics.mean(values)) * 100
                                    if len(values) > 1 and statistics.mean(values) != 0 else 0
            }

    return {
        "trials": len(results_by_trial),
        "metrics": metrics,
        "stability_score": _calculate_stability_score(metrics)
    }


def _calculate_stability_score(metrics):
    """
    Calculate overall stability score (0-100, higher = more stable).
    Based on coefficient of variation across metrics.
    """
    cvs = [m["coef_of_variation"] for m in metrics.values() if "coef_of_variation" in m]
    if not cvs:
        return None

    # Lower CV = more stable, convert to 0-100 score
    # CV < 10% is excellent, CV > 50% is poor
    avg_cv = statistics.mean(cvs)
    if avg_cv < 10:
        return 100
    elif avg_cv > 50:
        return max(0, 50 - (avg_cv - 50))
    else:
        return 100 - (avg_cv * 1.25)


def analyze_benchmark_file(filepath, concurrency_level=None):
    """
    Comprehensive analysis of a benchmark results file.

    Args:
        filepath: Path to JSON results file
        concurrency_level: If specified, analyze only this concurrency level

    Returns:
        Dict with full statistical analysis
    """
    data = load_results(filepath)

    if "results" not in data:
        return {"error": "Invalid results file format"}

    results = data["results"]

    # Filter by concurrency if specified
    if concurrency_level is not None:
        results = [r for r in results if r.get("concurrency") == concurrency_level]

    if not results:
        return {"error": "No results found for specified criteria"}

    # Group by concurrency level
    by_concurrency = {}
    for r in results:
        c = r["concurrency"]
        if c not in by_concurrency:
            by_concurrency[c] = []
        by_concurrency[c].append(r)

    analysis = {
        "file": str(filepath),
        "model": data.get("model", "unknown"),
        "timestamp": data.get("timestamp"),
        "total_results": len(results),
        "concurrency_levels": sorted(by_concurrency.keys()),
        "by_concurrency": {}
    }

    # Analyze each concurrency level
    for c, trials in by_concurrency.items():
        p50s = [t["p50_latency"] for t in trials]
        p95s = [t["p95_latency"] for t in trials]
        toks = [t["tok_per_sec"] for t in trials]

        analysis["by_concurrency"][c] = {
            "trials": len(trials),
            "p50_latency": calculate_confidence_interval(p50s),
            "p95_latency": calculate_confidence_interval(p95s),
            "throughput": calculate_confidence_interval(toks),
            "variability": analyze_trial_variability(trials),
            "outliers_p50": detect_outliers(p50s) if len(p50s) >= 4 else None,
        }

    return analysis


def compare_benchmark_files(file_a, file_b, metric="p50_latency"):
    """
    Compare two benchmark files statistically.

    Args:
        file_a: Path to first results file
        file_b: Path to second results file
        metric: Metric to compare (default: p50_latency)

    Returns:
        Dict with comparison results
    """
    data_a = load_results(file_a)
    data_b = load_results(file_b)

    model_a = data_a.get("model", Path(file_a).stem)
    model_b = data_b.get("model", Path(file_b).stem)

    # Extract metric values for each concurrency level
    results_a = data_a["results"]
    results_b = data_b["results"]

    by_conc_a = {}
    by_conc_b = {}

    for r in results_a:
        c = r["concurrency"]
        if c not in by_conc_a:
            by_conc_a[c] = []
        by_conc_a[c].append(r[metric])

    for r in results_b:
        c = r["concurrency"]
        if c not in by_conc_b:
            by_conc_b[c] = []
        by_conc_b[c].append(r[metric])

    # Compare at each concurrency level
    comparisons = {}
    for c in set(by_conc_a.keys()) & set(by_conc_b.keys()):
        comparisons[c] = compare_models_ttest(by_conc_a[c], by_conc_b[c])

    return {
        "model_a": model_a,
        "model_b": model_b,
        "metric": metric,
        "comparisons_by_concurrency": comparisons
    }


def print_analysis_report(analysis):
    """Print a human-readable analysis report."""
    print(f"\n{'='*80}")
    print(f"STATISTICAL ANALYSIS REPORT")
    print(f"{'='*80}")
    print(f"Model: {analysis['model']}")
    print(f"Timestamp: {analysis['timestamp']}")
    print(f"Total results: {analysis['total_results']}")
    print(f"Concurrency levels tested: {analysis['concurrency_levels']}")

    for c, stats in analysis["by_concurrency"].items():
        print(f"\n{'-'*80}")
        print(f"Concurrency Level: {c}")
        print(f"{'-'*80}")
        print(f"Trials: {stats['trials']}")

        if stats["p50_latency"]:
            p50 = stats["p50_latency"]
            print(f"\np50 Latency:")
            print(f"  Mean: {p50['mean']:.2f}s ± {p50['margin_of_error']:.2f}s")
            print(f"  95% CI: [{p50['ci_lower']:.2f}s, {p50['ci_upper']:.2f}s]")

        if stats["throughput"]:
            thr = stats["throughput"]
            print(f"\nThroughput:")
            print(f"  Mean: {thr['mean']:.1f} tok/s ± {thr['margin_of_error']:.1f}")
            print(f"  95% CI: [{thr['ci_lower']:.1f}, {thr['ci_upper']:.1f}] tok/s")

        if stats["variability"]:
            var = stats["variability"]
            print(f"\nVariability:")
            if "metrics" in var and "p50_latency" in var["metrics"]:
                cv = var["metrics"]["p50_latency"]["coef_of_variation"]
                print(f"  Coefficient of Variation: {cv:.1f}%")
            if var.get("stability_score"):
                print(f"  Stability Score: {var['stability_score']:.0f}/100")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python stats_analysis.py <results.json> [concurrency_level]")
        sys.exit(1)

    filepath = sys.argv[1]
    concurrency = int(sys.argv[2]) if len(sys.argv) > 2 else None

    analysis = analyze_benchmark_file(filepath, concurrency)

    if "error" in analysis:
        print(f"Error: {analysis['error']}")
        sys.exit(1)

    print_analysis_report(analysis)
