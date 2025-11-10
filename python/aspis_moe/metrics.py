"""
Metrics collection and aggregation for ASPIS-MoE.

Provides utilities to collect and compute cost/performance metrics.
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from collections import defaultdict
import time


@dataclass
class MetricSample:
    """A single metric sample."""
    timestamp: float
    value: float
    labels: Dict[str, str]


class MetricsCollector:
    """
    Collects and aggregates metrics for gate evaluation.

    This is a simple in-memory collector. For production use,
    integrate with your existing metrics backend (Prometheus, Datadog, etc.).
    """

    def __init__(self):
        """Initialize the metrics collector."""
        self.samples: Dict[str, List[MetricSample]] = defaultdict(list)
        self.counters: Dict[str, float] = defaultdict(float)

    def record_latency(self, latency_ms: float, labels: Optional[Dict[str, str]] = None):
        """Record a latency measurement."""
        self.samples["latency_ms"].append(
            MetricSample(
                timestamp=time.time(),
                value=latency_ms,
                labels=labels or {}
            )
        )

    def record_cost(self, cost: float, labels: Optional[Dict[str, str]] = None):
        """Record a cost measurement."""
        self.samples["cost"].append(
            MetricSample(
                timestamp=time.time(),
                value=cost,
                labels=labels or {}
            )
        )

    def increment_counter(self, name: str, value: float = 1.0):
        """Increment a counter."""
        self.counters[name] += value

    def get_percentile(self, metric_name: str, percentile: float) -> Optional[float]:
        """
        Calculate percentile for a metric.

        Args:
            metric_name: Name of the metric
            percentile: Percentile to calculate (0-100)

        Returns:
            Percentile value or None if no samples
        """
        samples = self.samples.get(metric_name, [])
        if not samples:
            return None

        values = sorted([s.value for s in samples])
        idx = int(len(values) * percentile / 100)
        idx = min(idx, len(values) - 1)

        return values[idx]

    def get_success_rate(self, window_seconds: Optional[float] = None) -> Optional[float]:
        """
        Calculate success rate.

        Args:
            window_seconds: Time window to consider (None for all time)

        Returns:
            Success rate (0-1) or None if no data
        """
        total = self.counters.get("requests_total", 0)
        failures = self.counters.get("requests_failed", 0)

        if total == 0:
            return None

        return (total - failures) / total

    def get_cost_per_1k_requests(self) -> Optional[float]:
        """
        Calculate average cost per 1000 requests.

        Returns:
            Cost per 1k requests or None if no data
        """
        total_cost = sum(s.value for s in self.samples.get("cost", []))
        total_requests = self.counters.get("requests_total", 0)

        if total_requests == 0:
            return None

        return (total_cost / total_requests) * 1000

    def aggregate_for_gate(self) -> Dict[str, Any]:
        """
        Aggregate all metrics into a format suitable for gate evaluation.

        Returns:
            Dictionary with aggregated metrics
        """
        return {
            "p95_latency_ms": self.get_percentile("latency_ms", 95),
            "p99_latency_ms": self.get_percentile("latency_ms", 99),
            "success_rate": self.get_success_rate(),
            "cost_per_1k_requests": self.get_cost_per_1k_requests(),
            "total_requests": self.counters.get("requests_total", 0),
            "failed_requests": self.counters.get("requests_failed", 0)
        }

    def reset(self):
        """Reset all metrics."""
        self.samples.clear()
        self.counters.clear()


# Global singleton collector
_global_collector = MetricsCollector()


def get_global_collector() -> MetricsCollector:
    """Get the global metrics collector instance."""
    return _global_collector
