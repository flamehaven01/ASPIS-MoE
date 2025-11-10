"""
Core gate engine for ASPIS-MoE.

The gate engine evaluates metrics against configured rules to determine
whether a deployment should be allowed, held, or rejected.
"""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional
from .config import GateConfig
from .rules import RuleEngine, Rule


@dataclass
class GateResult:
    """Result of a gate evaluation."""
    status: str  # "allow", "hold", or "reject"
    trace: str  # Explanation of the decision
    triggered_rules: List[str]  # Names of rules that fired
    metrics: Dict[str, Any]  # Input metrics for reference
    cost_perf_warnings: List[str]  # Cost/performance warnings

    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            "status": self.status,
            "trace": self.trace,
            "triggered_rules": self.triggered_rules,
            "metrics": self.metrics,
            "cost_perf_warnings": self.cost_perf_warnings
        }


class GateEngine:
    """
    Main gate engine for ASPIS-MoE.

    Evaluates deployment metrics against configured rules and thresholds.
    """

    def __init__(self, config: GateConfig):
        """Initialize the gate engine with configuration."""
        self.config = config

        # Convert config rules to Rule objects
        rules = [
            Rule(
                name=rule.name,
                condition=rule.condition,
                action=rule.action,
                message=rule.message,
                priority=rule.priority
            )
            for rule in config.gate_rules
        ]

        self.rule_engine = RuleEngine(rules)

    def evaluate(self, metrics: Dict[str, Any]) -> GateResult:
        """
        Evaluate the metrics against configured rules.

        Args:
            metrics: Dictionary containing:
                - eval_metrics: Evaluation metrics from tests
                - canary_metrics: Production canary metrics
                - safety_checks: Safety check results
                - human_approval: Optional human approval flag
                - cost_per_1k_requests: Cost metrics
                - p95_latency_ms, p99_latency_ms: Latency metrics
                - success_rate: Success rate metric

        Returns:
            GateResult with decision and explanation
        """
        # Flatten metrics for rule evaluation
        flat_metrics = self._flatten_metrics(metrics)

        # Check human approval if required
        if self.config.require_human_approval:
            if not flat_metrics.get("human_approval", False):
                return GateResult(
                    status="hold",
                    trace="Human approval required but not provided",
                    triggered_rules=[],
                    metrics=metrics,
                    cost_perf_warnings=[]
                )

        # Evaluate rules
        action, triggered_rules = self.rule_engine.get_highest_priority_action(flat_metrics)

        # Check cost/performance thresholds
        cost_perf_warnings = self._check_cost_perf_thresholds(flat_metrics)

        # Determine final status
        if action:
            status = self._normalize_action(action)
            trace = self._build_trace(triggered_rules, cost_perf_warnings)
        else:
            # No rules triggered, check cost/perf warnings
            if cost_perf_warnings:
                status = "hold"
                trace = "Cost/performance thresholds exceeded: " + "; ".join(cost_perf_warnings)
            else:
                status = self.config.default_action
                trace = "No rules triggered, using default action"

        return GateResult(
            status=status,
            trace=trace,
            triggered_rules=[rule.name for rule in triggered_rules],
            metrics=metrics,
            cost_perf_warnings=cost_perf_warnings
        )

    def _flatten_metrics(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Flatten nested metrics dictionary for easier rule evaluation.

        Example:
            {"eval_metrics": {"fail_rate": 0.02}}
            becomes
            {"eval_metrics.fail_rate": 0.02}

        Also adds non-nested keys as-is for compatibility.
        """
        flat = {}

        for key, value in metrics.items():
            if isinstance(value, dict):
                # Flatten nested dict
                for subkey, subvalue in value.items():
                    flat[f"{key}.{subkey}"] = subvalue
                    # Also add short form for convenience
                    flat[subkey] = subvalue
            else:
                flat[key] = value

        return flat

    def _check_cost_perf_thresholds(self, metrics: Dict[str, Any]) -> List[str]:
        """Check cost and performance thresholds."""
        warnings = []
        thresholds = self.config.cost_perf_thresholds

        # Check cost
        if thresholds.cost_per_1k_requests is not None:
            cost = metrics.get("cost_per_1k_requests")
            if cost is not None and cost > thresholds.cost_per_1k_requests:
                warnings.append(
                    f"Cost per 1k requests ({cost}) exceeds threshold ({thresholds.cost_per_1k_requests})"
                )

        # Check P95 latency
        if thresholds.max_p95_latency_ms is not None:
            p95 = metrics.get("p95_latency_ms")
            if p95 is not None and p95 > thresholds.max_p95_latency_ms:
                warnings.append(
                    f"P95 latency ({p95}ms) exceeds threshold ({thresholds.max_p95_latency_ms}ms)"
                )

        # Check P99 latency
        if thresholds.max_p99_latency_ms is not None:
            p99 = metrics.get("p99_latency_ms")
            if p99 is not None and p99 > thresholds.max_p99_latency_ms:
                warnings.append(
                    f"P99 latency ({p99}ms) exceeds threshold ({thresholds.max_p99_latency_ms}ms)"
                )

        # Check success rate
        if thresholds.min_success_rate is not None:
            success_rate = metrics.get("success_rate")
            if success_rate is not None and success_rate < thresholds.min_success_rate:
                warnings.append(
                    f"Success rate ({success_rate}) below threshold ({thresholds.min_success_rate})"
                )

        return warnings

    def _normalize_action(self, action: str) -> str:
        """Normalize action to standard values."""
        action_lower = action.lower()
        if action_lower in ["block", "reject"]:
            return "reject"
        elif action_lower == "hold":
            return "hold"
        else:
            return "allow"

    def _build_trace(self, triggered_rules: List[Rule], cost_perf_warnings: List[str]) -> str:
        """Build explanation trace for the decision."""
        traces = []

        if triggered_rules:
            for rule in triggered_rules:
                msg = rule.message or f"Rule '{rule.name}' triggered: {rule.condition}"
                traces.append(f"[{rule.action.upper()}] {msg}")

        if cost_perf_warnings:
            traces.extend(f"[WARNING] {w}" for w in cost_perf_warnings)

        return "; ".join(traces) if traces else "No issues detected"
