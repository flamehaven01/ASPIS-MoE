"""
ASPIS-MoE: Sidecar-style control layer for CAR-MoE / MCU-like architectures.

No model surgery, only better gates.
"""

__version__ = "0.1.0"

from .gate import GateEngine, GateResult
from .config import GateConfig
from .rules import RuleEngine, Rule

__all__ = [
    "GateEngine",
    "GateResult",
    "GateConfig",
    "RuleEngine",
    "Rule",
]
