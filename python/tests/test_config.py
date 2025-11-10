"""
Tests for configuration management.
"""

import pytest
import tempfile
import os
from aspis_moe.config import GateConfig, GateRule, CostPerfThresholds


class TestGateConfig:
    """Test suite for GateConfig."""

    def test_from_dict(self):
        """Test loading configuration from dictionary."""
        config_dict = {
            "gate_rules": [
                {
                    "name": "test_rule",
                    "condition": "value > 10",
                    "action": "block",
                    "message": "Value too high",
                    "priority": 5
                }
            ],
            "cost_perf_thresholds": {
                "cost_per_1k_requests": 0.50,
                "max_p95_latency_ms": 200.0,
                "min_success_rate": 0.99
            },
            "require_human_approval": True,
            "default_action": "hold"
        }

        config = GateConfig.from_dict(config_dict)

        assert len(config.gate_rules) == 1
        assert config.gate_rules[0].name == "test_rule"
        assert config.cost_perf_thresholds.cost_per_1k_requests == 0.50
        assert config.require_human_approval is True
        assert config.default_action == "hold"

    def test_from_yaml(self):
        """Test loading configuration from YAML file."""
        yaml_content = """
gate_rules:
  - name: "test_rule"
    condition: "value > 10"
    action: "block"
    message: "Test message"
    priority: 5

cost_perf_thresholds:
  cost_per_1k_requests: 0.50
  max_p95_latency_ms: 200

default_action: "allow"
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            config = GateConfig.from_yaml(temp_path)

            assert len(config.gate_rules) == 1
            assert config.gate_rules[0].name == "test_rule"
            assert config.cost_perf_thresholds.cost_per_1k_requests == 0.50
            assert config.default_action == "allow"
        finally:
            os.unlink(temp_path)

    def test_to_dict(self):
        """Test converting configuration to dictionary."""
        config = GateConfig(
            gate_rules=[
                GateRule(
                    name="test",
                    condition="value > 10",
                    action="block",
                    message="Test",
                    priority=5
                )
            ],
            cost_perf_thresholds=CostPerfThresholds(
                cost_per_1k_requests=0.50
            ),
            default_action="allow"
        )

        config_dict = config.to_dict()

        assert len(config_dict["gate_rules"]) == 1
        assert config_dict["gate_rules"][0]["name"] == "test"
        assert config_dict["cost_perf_thresholds"]["cost_per_1k_requests"] == 0.50
        assert config_dict["default_action"] == "allow"

    def test_default_values(self):
        """Test that default values are set correctly."""
        config_dict = {
            "gate_rules": []
        }

        config = GateConfig.from_dict(config_dict)

        assert config.default_action == "allow"
        assert config.require_human_approval is False
        assert config.research.enabled is False

    def test_research_config(self):
        """Test research configuration parsing."""
        config_dict = {
            "gate_rules": [],
            "research": {
                "enabled": True,
                "allow_experimental": True,
                "expert_variants": [
                    {
                        "name": "variant1",
                        "traffic_fraction": 0.05
                    }
                ]
            }
        }

        config = GateConfig.from_dict(config_dict)

        assert config.research.enabled is True
        assert config.research.allow_experimental is True
        assert len(config.research.expert_variants) == 1
        assert config.research.expert_variants[0]["name"] == "variant1"
