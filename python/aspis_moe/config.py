"""
Configuration management for ASPIS-MoE gate.
"""

import yaml
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from pathlib import Path


@dataclass
class GateRule:
    """Represents a single gate rule."""
    name: str
    condition: str
    action: str  # "allow", "hold", or "block"
    message: Optional[str] = None
    priority: int = 0


@dataclass
class CostPerfThresholds:
    """Cost and performance thresholds."""
    cost_per_1k_requests: Optional[float] = None
    max_p95_latency_ms: Optional[float] = None
    max_p99_latency_ms: Optional[float] = None
    min_success_rate: Optional[float] = None


@dataclass
class ResearchConfig:
    """Configuration for research workflows."""
    enabled: bool = False
    expert_variants: List[Dict[str, Any]] = field(default_factory=list)
    allow_experimental: bool = True


@dataclass
class GateConfig:
    """Main configuration for ASPIS-MoE gate."""
    gate_rules: List[GateRule] = field(default_factory=list)
    cost_perf_thresholds: CostPerfThresholds = field(default_factory=CostPerfThresholds)
    research: ResearchConfig = field(default_factory=ResearchConfig)
    require_human_approval: bool = False
    default_action: str = "allow"  # Default if no rules fire

    @classmethod
    def from_yaml(cls, path: str) -> "GateConfig":
        """Load configuration from YAML file."""
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(config_path, 'r') as f:
            data = yaml.safe_load(f)

        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GateConfig":
        """Load configuration from dictionary."""
        # Parse gate rules
        rules = []
        for rule_data in data.get("gate_rules", []):
            rules.append(GateRule(
                name=rule_data["name"],
                condition=rule_data["condition"],
                action=rule_data["action"],
                message=rule_data.get("message"),
                priority=rule_data.get("priority", 0)
            ))

        # Parse cost-perf thresholds
        thresholds_data = data.get("cost_perf_thresholds", {})
        thresholds = CostPerfThresholds(
            cost_per_1k_requests=thresholds_data.get("cost_per_1k_requests"),
            max_p95_latency_ms=thresholds_data.get("max_p95_latency_ms"),
            max_p99_latency_ms=thresholds_data.get("max_p99_latency_ms"),
            min_success_rate=thresholds_data.get("min_success_rate")
        )

        # Parse research config
        research_data = data.get("research", {})
        research = ResearchConfig(
            enabled=research_data.get("enabled", False),
            expert_variants=research_data.get("expert_variants", []),
            allow_experimental=research_data.get("allow_experimental", True)
        )

        return cls(
            gate_rules=rules,
            cost_perf_thresholds=thresholds,
            research=research,
            require_human_approval=data.get("require_human_approval", False),
            default_action=data.get("default_action", "allow")
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "gate_rules": [
                {
                    "name": rule.name,
                    "condition": rule.condition,
                    "action": rule.action,
                    "message": rule.message,
                    "priority": rule.priority
                }
                for rule in self.gate_rules
            ],
            "cost_perf_thresholds": {
                "cost_per_1k_requests": self.cost_perf_thresholds.cost_per_1k_requests,
                "max_p95_latency_ms": self.cost_perf_thresholds.max_p95_latency_ms,
                "max_p99_latency_ms": self.cost_perf_thresholds.max_p99_latency_ms,
                "min_success_rate": self.cost_perf_thresholds.min_success_rate
            },
            "research": {
                "enabled": self.research.enabled,
                "expert_variants": self.research.expert_variants,
                "allow_experimental": self.research.allow_experimental
            },
            "require_human_approval": self.require_human_approval,
            "default_action": self.default_action
        }
