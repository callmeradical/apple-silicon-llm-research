#!/usr/bin/env python3
"""
System resource monitoring for benchmarks.
Tracks CPU, memory, and GPU utilization during LLM inference.
"""

import subprocess
import time
import threading
import statistics
from typing import List, Dict, Any


class SystemMonitor:
    """Monitor system resources during benchmark execution."""

    def __init__(self):
        self.samples: List[Dict[str, Any]] = []
        self.monitoring = False
        self.thread = None

    def start_monitoring(self, interval=1.0):
        """
        Start background monitoring thread.

        Args:
            interval: Sampling interval in seconds
        """
        self.monitoring = True
        self.samples = []
        self.thread = threading.Thread(target=self._monitor_loop, args=(interval,))
        self.thread.daemon = True
        self.thread.start()
        print(f"✓ System monitoring started (interval={interval}s)")

    def stop_monitoring(self):
        """Stop monitoring and return collected samples."""
        if self.thread and self.monitoring:
            self.monitoring = False
            self.thread.join(timeout=5)
            print(f"✓ System monitoring stopped ({len(self.samples)} samples collected)")
        return self.samples

    def _monitor_loop(self, interval):
        """Main monitoring loop running in background thread."""
        while self.monitoring:
            sample = {
                "timestamp": time.time(),
                "memory": self._get_memory_stats(),
                "cpu": self._get_cpu_stats(),
                "gpu": self._get_gpu_stats(),
            }
            self.samples.append(sample)
            time.sleep(interval)

    def _get_memory_stats(self):
        """
        Get memory statistics via vm_stat (macOS).

        Returns dict with memory pressure indicators.
        """
        try:
            result = subprocess.run(
                ["vm_stat"],
                capture_output=True,
                text=True,
                timeout=2
            )

            if result.returncode != 0:
                return {"error": "vm_stat failed"}

            # Parse vm_stat output
            stats = {}
            for line in result.stdout.split("\n"):
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.strip().lower().replace(" ", "_")
                    value = value.strip().rstrip(".")

                    # Extract numeric value
                    try:
                        # vm_stat reports pages, convert to human-readable
                        if value:
                            # Most values are in pages
                            stats[key] = int(value)
                    except ValueError:
                        stats[key] = value

            # Calculate memory pressure indicators
            if "pages_free" in stats and "pages_active" in stats:
                total_managed = stats.get("pages_free", 0) + stats.get("pages_active", 0) + \
                               stats.get("pages_inactive", 0) + stats.get("pages_wired_down", 0)

                if total_managed > 0:
                    stats["memory_pressure_pct"] = (
                        (stats.get("pages_active", 0) + stats.get("pages_wired_down", 0)) /
                        total_managed * 100
                    )

            return stats

        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            return {"error": str(e)}

    def _get_cpu_stats(self):
        """
        Get CPU utilization via top command (macOS).

        Returns dict with CPU usage percentage.
        """
        try:
            result = subprocess.run(
                ["top", "-l", "1", "-n", "0"],
                capture_output=True,
                text=True,
                timeout=2
            )

            if result.returncode != 0:
                return {"error": "top failed"}

            # Parse CPU line: "CPU usage: 12.34% user, 56.78% sys, 30.12% idle"
            for line in result.stdout.split("\n"):
                if "CPU usage" in line:
                    parts = line.split(":")
                    if len(parts) > 1:
                        usage_str = parts[1]
                        # Extract percentages
                        try:
                            user = float(usage_str.split("%")[0].strip())
                            sys_start = usage_str.find("sys") - 10
                            sys = float(usage_str[sys_start:].split("%")[0].strip())
                            idle_start = usage_str.find("idle") - 10
                            idle = float(usage_str[idle_start:].split("%")[0].strip())

                            return {
                                "user_pct": user,
                                "sys_pct": sys,
                                "idle_pct": idle,
                                "total_pct": user + sys
                            }
                        except (ValueError, IndexError):
                            pass

            return {"error": "Could not parse CPU usage"}

        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            return {"error": str(e)}

    def _get_gpu_stats(self):
        """
        Get GPU statistics via powermetrics (macOS, requires sudo).

        Returns dict with GPU power, frequency, and utilization.
        """
        try:
            # Try without sudo first (won't work but fast to fail)
            # Then user can run with sudo if they want GPU metrics
            result = subprocess.run(
                ["powermetrics", "--samplers", "gpu_power", "-i", "1", "-n", "1"],
                capture_output=True,
                text=True,
                timeout=3
            )

            if result.returncode != 0:
                # powermetrics requires sudo, return placeholder
                return {"error": "powermetrics requires sudo", "available": False}

            # Parse powermetrics output
            # Example: "GPU Power: 2514 mW"
            # Example: "GPU Frequency: 389 MHz"
            # Example: "GPU Active Residency: 99.42%"

            stats = {}
            for line in result.stdout.split("\n"):
                if "GPU Power:" in line:
                    # Extract mW and convert to W
                    try:
                        mw = float(line.split(":")[1].strip().split()[0])
                        stats["power_watts"] = mw / 1000.0
                    except (ValueError, IndexError):
                        pass

                elif "GPU Frequency:" in line:
                    # Extract MHz
                    try:
                        mhz = float(line.split(":")[1].strip().split()[0])
                        stats["frequency_mhz"] = mhz
                    except (ValueError, IndexError):
                        pass

                elif "GPU Active Residency:" in line:
                    # Extract percentage
                    try:
                        pct = float(line.split(":")[1].strip().rstrip("%"))
                        stats["active_pct"] = pct
                    except (ValueError, IndexError):
                        pass

            if stats:
                stats["available"] = True
                return stats
            else:
                return {"error": "Could not parse GPU stats", "available": False}

        except subprocess.TimeoutExpired:
            return {"error": "powermetrics timed out", "available": False}
        except FileNotFoundError:
            return {"error": "powermetrics not found", "available": False}
        except Exception as e:
            return {"error": str(e), "available": False}

    def get_summary(self):
        """
        Generate summary statistics from collected samples.

        Returns dict with min/mean/max for key metrics.
        """
        if not self.samples:
            return {"error": "No samples collected"}

        # Extract memory pressure values
        mem_pressures = [
            s["memory"].get("memory_pressure_pct", 0)
            for s in self.samples
            if "memory_pressure_pct" in s.get("memory", {})
        ]

        # Extract CPU utilization values
        cpu_usages = [
            s["cpu"].get("total_pct", 0)
            for s in self.samples
            if "total_pct" in s.get("cpu", {})
        ]

        # Extract page swap counts (indicator of memory pressure)
        pages_swapped = [
            s["memory"].get("swapouts", 0)
            for s in self.samples
            if "swapouts" in s.get("memory", {})
        ]

        summary = {
            "sample_count": len(self.samples),
            "duration_seconds": self.samples[-1]["timestamp"] - self.samples[0]["timestamp"]
                               if len(self.samples) > 1 else 0
        }

        if mem_pressures:
            summary["memory_pressure_pct"] = {
                "min": min(mem_pressures),
                "mean": statistics.mean(mem_pressures),
                "max": max(mem_pressures),
            }

        if cpu_usages:
            summary["cpu_utilization_pct"] = {
                "min": min(cpu_usages),
                "mean": statistics.mean(cpu_usages),
                "max": max(cpu_usages),
            }

        if pages_swapped and len(pages_swapped) > 1:
            # Calculate swap rate (pages/sec)
            first_swaps = pages_swapped[0]
            last_swaps = pages_swapped[-1]
            duration = summary["duration_seconds"]

            if duration > 0:
                summary["swap_rate_pages_per_sec"] = (last_swaps - first_swaps) / duration

        # Extract GPU metrics
        gpu_power = [
            s["gpu"].get("power_watts", 0)
            for s in self.samples
            if s.get("gpu", {}).get("available", False) and "power_watts" in s.get("gpu", {})
        ]
        gpu_freq = [
            s["gpu"].get("frequency_mhz", 0)
            for s in self.samples
            if s.get("gpu", {}).get("available", False) and "frequency_mhz" in s.get("gpu", {})
        ]
        gpu_active = [
            s["gpu"].get("active_pct", 0)
            for s in self.samples
            if s.get("gpu", {}).get("available", False) and "active_pct" in s.get("gpu", {})
        ]

        if gpu_power:
            summary["gpu_power_watts"] = {
                "min": min(gpu_power),
                "mean": statistics.mean(gpu_power),
                "max": max(gpu_power),
            }

        if gpu_freq:
            summary["gpu_frequency_mhz"] = {
                "min": min(gpu_freq),
                "mean": statistics.mean(gpu_freq),
                "max": max(gpu_freq),
            }

        if gpu_active:
            summary["gpu_utilization_pct"] = {
                "min": min(gpu_active),
                "mean": statistics.mean(gpu_active),
                "max": max(gpu_active),
            }

        # Mark GPU availability
        summary["gpu_available"] = len(gpu_power) > 0

        # Diagnose bottlenecks
        summary["bottleneck_analysis"] = self._analyze_bottlenecks(summary)

        return summary

    def _analyze_bottlenecks(self, summary):
        """
        Analyze resource usage to identify likely bottlenecks.

        Returns list of diagnostic messages.
        """
        diagnostics = []

        # Check memory pressure
        if "memory_pressure_pct" in summary:
            mem = summary["memory_pressure_pct"]["mean"]
            if mem > 80:
                diagnostics.append(
                    f"⚠️  High memory pressure ({mem:.0f}%) - likely memory-bound"
                )
            elif mem > 60:
                diagnostics.append(
                    f"⚠️  Moderate memory pressure ({mem:.0f}%)"
                )
            else:
                diagnostics.append(
                    f"✓  Memory pressure normal ({mem:.0f}%)"
                )

        # Check CPU utilization
        if "cpu_utilization_pct" in summary:
            cpu = summary["cpu_utilization_pct"]["mean"]
            if cpu > 80:
                diagnostics.append(
                    f"⚠️  High CPU utilization ({cpu:.0f}%) - may be CPU-bound"
                )
            elif cpu < 30:
                diagnostics.append(
                    f"✓  Low CPU utilization ({cpu:.0f}%) - not CPU-bound"
                )
            else:
                diagnostics.append(
                    f"✓  Moderate CPU utilization ({cpu:.0f}%)"
                )

        # Check swap activity
        if "swap_rate_pages_per_sec" in summary:
            swap_rate = summary["swap_rate_pages_per_sec"]
            if swap_rate > 100:
                diagnostics.append(
                    f"⚠️  High swap activity ({swap_rate:.0f} pages/sec) - memory exhaustion"
                )
            elif swap_rate > 10:
                diagnostics.append(
                    f"⚠️  Moderate swap activity ({swap_rate:.1f} pages/sec)"
                )

        # Check GPU utilization
        if summary.get("gpu_available", False):
            if "gpu_utilization_pct" in summary:
                gpu = summary["gpu_utilization_pct"]["mean"]
                if gpu > 80:
                    diagnostics.append(
                        f"⚠️  High GPU utilization ({gpu:.0f}%) - may be GPU-bound"
                    )
                elif gpu < 30:
                    diagnostics.append(
                        f"✓  Low GPU utilization ({gpu:.0f}%) - not GPU-bound"
                    )
                else:
                    diagnostics.append(
                        f"✓  Moderate GPU utilization ({gpu:.0f}%)"
                    )

            if "gpu_power_watts" in summary:
                power = summary["gpu_power_watts"]["mean"]
                diagnostics.append(
                    f"✓  GPU power: {power:.1f}W avg"
                )
        else:
            diagnostics.append(
                "ℹ️  GPU monitoring unavailable (run with sudo for GPU metrics)"
            )

        return diagnostics

    def print_summary(self):
        """Print human-readable summary of monitoring session."""
        summary = self.get_summary()

        print(f"\n{'='*80}")
        print("SYSTEM RESOURCE SUMMARY")
        print(f"{'='*80}")
        print(f"Sample count: {summary['sample_count']}")
        print(f"Duration: {summary['duration_seconds']:.1f}s")

        if "memory_pressure_pct" in summary:
            mem = summary["memory_pressure_pct"]
            print(f"\nMemory Pressure:")
            print(f"  Mean: {mem['mean']:.1f}%")
            print(f"  Range: [{mem['min']:.1f}%, {mem['max']:.1f}%]")

        if "cpu_utilization_pct" in summary:
            cpu = summary["cpu_utilization_pct"]
            print(f"\nCPU Utilization:")
            print(f"  Mean: {cpu['mean']:.1f}%")
            print(f"  Range: [{cpu['min']:.1f}%, {cpu['max']:.1f}%]")

        if "swap_rate_pages_per_sec" in summary:
            print(f"\nSwap Activity:")
            print(f"  Rate: {summary['swap_rate_pages_per_sec']:.1f} pages/sec")

        if summary.get("gpu_available", False):
            if "gpu_utilization_pct" in summary:
                gpu = summary["gpu_utilization_pct"]
                print(f"\nGPU Utilization:")
                print(f"  Mean: {gpu['mean']:.1f}%")
                print(f"  Range: [{gpu['min']:.1f}%, {gpu['max']:.1f}%]")

            if "gpu_power_watts" in summary:
                power = summary["gpu_power_watts"]
                print(f"\nGPU Power:")
                print(f"  Mean: {power['mean']:.1f}W")
                print(f"  Range: [{power['min']:.1f}W, {power['max']:.1f}W]")

            if "gpu_frequency_mhz" in summary:
                freq = summary["gpu_frequency_mhz"]
                print(f"\nGPU Frequency:")
                print(f"  Mean: {freq['mean']:.0f} MHz")
                print(f"  Range: [{freq['min']:.0f} MHz, {freq['max']:.0f} MHz]")

        if "bottleneck_analysis" in summary:
            print(f"\nBottleneck Analysis:")
            for diag in summary["bottleneck_analysis"]:
                print(f"  {diag}")


if __name__ == "__main__":
    # Demo usage
    print("Starting 10-second monitoring demo...")

    monitor = SystemMonitor()
    monitor.start_monitoring(interval=0.5)

    # Simulate some work
    time.sleep(10)

    samples = monitor.stop_monitoring()
    monitor.print_summary()

    print(f"\nCollected {len(samples)} samples")
    if samples:
        print(f"First sample: {samples[0]}")
        print(f"Last sample: {samples[-1]}")
