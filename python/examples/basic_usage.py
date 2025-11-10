"""
Basic usage example for ASPIS-MoE gate.

Demonstrates how to evaluate metrics against configured rules.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from aspis_moe import GateEngine, GateConfig
import logging
logger = logging.getLogger(__name__)


def example_passing_gate():
    """Example of metrics that pass the gate."""
    logger.info("=" * 60)
    logger.info("Example 1: Metrics that PASS the gate")
    logger.info("=" * 60)

    # Load configuration
    config = GateConfig.from_yaml("../../config/basic_gate.yaml")
    gate = GateEngine(config)

    # Good metrics - should pass
    metrics = {
        "eval_metrics": {
            "accuracy": 0.95,
            "fail_rate": 0.01  # Below threshold (0.02)
        },
        "canary_metrics": {
            "p95_latency_ms": 120,  # Below threshold (200)
            "error_rate": 0.005
        },
        "safety_checks": {
            "violations": 0  # No violations
        }
    }

    result = gate.evaluate(metrics)

    logger.info(f"\nStatus: {result.status}")
    logger.info(f"Trace: {result.trace}")
    logger.info(f"Triggered rules: {result.triggered_rules}")

    if result.status == "allow":
        logger.info("\n✓ Deployment APPROVED")
    else:
        logger.info("\n✗ Deployment BLOCKED or HELD")

    logger.info()


def example_failing_gate():
    """Example of metrics that fail the gate."""
    logger.info("=" * 60)
    logger.info("Example 2: Metrics that FAIL the gate")
    logger.info("=" * 60)

    config = GateConfig.from_yaml("../../config/basic_gate.yaml")
    gate = GateEngine(config)

    # Bad metrics - should be blocked
    metrics = {
        "eval_metrics": {
            "accuracy": 0.85,
            "fail_rate": 0.03  # Above threshold! (0.02)
        },
        "canary_metrics": {
            "p95_latency_ms": 120,
            "error_rate": 0.005
        },
        "safety_checks": {
            "violations": 2  # Safety violations!
        }
    }

    result = gate.evaluate(metrics)

    logger.info(f"\nStatus: {result.status}")
    logger.info(f"Trace: {result.trace}")
    logger.info(f"Triggered rules: {result.triggered_rules}")

    if result.status == "allow":
        logger.info("\n✓ Deployment APPROVED")
    else:
        logger.info("\n✗ Deployment BLOCKED or HELD")
        logger.info("\nReason:")
        for rule_name in result.triggered_rules:
            logger.info(f"  - {rule_name}")

    logger.info()


def example_cost_warnings():
    """Example of cost/performance warnings."""
    logger.info("=" * 60)
    logger.info("Example 3: Cost/Performance Warnings")
    logger.info("=" * 60)

    config = GateConfig.from_yaml("../../config/basic_gate.yaml")
    gate = GateEngine(config)

    # High cost and latency
    metrics = {
        "eval_metrics": {
            "fail_rate": 0.01  # OK
        },
        "safety_checks": {
            "violations": 0  # OK
        },
        "cost_per_1k_requests": 0.75,  # Above threshold (0.50)
        "p95_latency_ms": 250,  # Above threshold (200)
        "success_rate": 0.97  # Below threshold (0.99)
    }

    result = gate.evaluate(metrics)

    logger.info(f"\nStatus: {result.status}")
    logger.info(f"Trace: {result.trace}")
    logger.info(f"\nCost/Performance Warnings:")
    for warning in result.cost_perf_warnings:
        logger.info(f"  ⚠ {warning}")

    logger.info()


def example_custom_config():
    """Example of creating configuration programmatically."""
    logger.info("=" * 60)
    logger.info("Example 4: Programmatic Configuration")
    logger.info("=" * 60)

    # Create config from dict
    config_dict = {
        "gate_rules": [
            {
                "name": "custom_quality_check",
                "condition": "accuracy < 0.90",
                "action": "block",
                "message": "Accuracy below 90%",
                "priority": 10
            }
        ],
        "cost_perf_thresholds": {
            "max_p95_latency_ms": 100
        },
        "default_action": "allow"
    }

    config = GateConfig.from_dict(config_dict)
    gate = GateEngine(config)

    metrics = {
        "accuracy": 0.85,  # Below threshold
        "p95_latency_ms": 95  # OK
    }

    result = gate.evaluate(metrics)

    logger.info(f"\nStatus: {result.status}")
    logger.info(f"Trace: {result.trace}")
    logger.info()


if __name__ == "__main__":
    example_passing_gate()
    example_failing_gate()
    example_cost_warnings()
    example_custom_config()