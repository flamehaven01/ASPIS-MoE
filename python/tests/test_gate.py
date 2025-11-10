"""
Tests for the gate engine.
"""

import pytest
from aspis_moe import GateEngine, GateConfig
from aspis_moe.config import GateRule, CostPerfThresholds


class TestGateEngine:
    """Test suite for GateEngine."""

    def test_passing_gate(self):
        """Test that good metrics pass the gate."""
        config = GateConfig(
            gate_rules=[
                GateRule(
                    name="fail_rate_check",
                    condition="fail_rate > 0.02",
                    action="block"
                )
            ]
        )

        engine = GateEngine(config)

        metrics = {
            "fail_rate": 0.01  # Below threshold
        }

        result = engine.evaluate(metrics)

        assert result.status == "allow"
        assert len(result.triggered_rules) == 0

    def test_failing_gate(self):
        """Test that bad metrics are blocked."""
        config = GateConfig(
            gate_rules=[
                GateRule(
                    name="fail_rate_check",
                    condition="fail_rate > 0.02",
                    action="block",
                    message="Fail rate too high"
                )
            ]
        )

        engine = GateEngine(config)

        metrics = {
            "fail_rate": 0.03  # Above threshold
        }

        result = engine.evaluate(metrics)

        assert result.status == "reject"
        assert "fail_rate_check" in result.triggered_rules
        assert "Fail rate too high" in result.trace

    def test_nested_metrics(self):
        """Test evaluation with nested metric structure."""
        config = GateConfig(
            gate_rules=[
                GateRule(
                    name="eval_check",
                    condition="fail_rate > 0.02",
                    action="block"
                )
            ]
        )

        engine = GateEngine(config)

        metrics = {
            "eval_metrics": {
                "accuracy": 0.95,
                "fail_rate": 0.03  # Above threshold
            }
        }

        result = engine.evaluate(metrics)

        assert result.status == "reject"
        assert "eval_check" in result.triggered_rules

    def test_multiple_rules_priority(self):
        """Test that higher priority rules take precedence."""
        config = GateConfig(
            gate_rules=[
                GateRule(
                    name="low_priority",
                    condition="accuracy < 0.95",
                    action="hold",
                    priority=5
                ),
                GateRule(
                    name="high_priority",
                    condition="safety_violations > 0",
                    action="block",
                    priority=10
                )
            ]
        )

        engine = GateEngine(config)

        metrics = {
            "accuracy": 0.90,
            "safety_violations": 1
        }

        result = engine.evaluate(metrics)

        # Block action should win over hold
        assert result.status == "reject"

    def test_cost_perf_thresholds(self):
        """Test cost and performance threshold checking."""
        config = GateConfig(
            gate_rules=[],
            cost_perf_thresholds=CostPerfThresholds(
                cost_per_1k_requests=0.50,
                max_p95_latency_ms=200.0,
                min_success_rate=0.99
            )
        )

        engine = GateEngine(config)

        metrics = {
            "cost_per_1k_requests": 0.75,  # Above threshold
            "p95_latency_ms": 250.0,  # Above threshold
            "success_rate": 0.97  # Below threshold
        }

        result = engine.evaluate(metrics)

        assert result.status == "hold"
        assert len(result.cost_perf_warnings) == 3

    def test_human_approval_required(self):
        """Test that human approval can be required."""
        config = GateConfig(
            gate_rules=[],
            require_human_approval=True
        )

        engine = GateEngine(config)

        # No human approval provided
        metrics = {"fail_rate": 0.01}
        result = engine.evaluate(metrics)

        assert result.status == "hold"
        assert "Human approval required" in result.trace

        # With human approval
        metrics = {
            "fail_rate": 0.01,
            "human_approval": True
        }
        result = engine.evaluate(metrics)

        assert result.status == "allow"

    def test_default_action(self):
        """Test that default action is used when no rules trigger."""
        config = GateConfig(
            gate_rules=[],
            default_action="allow"
        )

        engine = GateEngine(config)

        result = engine.evaluate({})

        assert result.status == "allow"
        assert "default action" in result.trace.lower()
