"""
Rule evaluation engine for ASPIS-MoE gate.

Supports safe evaluation of conditions against metric inputs.
"""

import re
from typing import Any, Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging
logger = logging.getLogger(__name__)


@dataclass
class Rule:
    """Represents a gate rule with evaluation logic."""
    name: str
    condition: str
    action: str
    message: Optional[str] = None
    priority: int = 0

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """
        Safely evaluate the rule condition against the provided context.

        Returns True if the rule condition is met, False otherwise.
        """
        try:
            return self._safe_eval(self.condition, context)
        except Exception as e:
            # Log error but don't fail the gate
            logger.info(f"Error evaluating rule {self.name}: {e}")
            return False

    def _safe_eval(self, condition: str, context: Dict[str, Any]) -> bool:
        """
        Safely evaluate a condition string against the context.

        Supports simple comparisons like:
        - eval_fail_rate > 0.02
        - safety_violations > 0
        - p95_latency_ms > 200
        - success_rate < 0.99
        """
        # Parse the condition
        # Support: <metric> <operator> <value>
        pattern = r'^(\w+(?:\.\w+)*)\s*([><=!]+)\s*(.+)$'
        match = re.match(pattern, condition.strip())

        if not match:
            raise ValueError(f"Invalid condition format: {condition}")

        metric_path, operator, value_str = match.groups()

        # Get the metric value from context
        metric_value = self._get_nested_value(context, metric_path)

        if metric_value is None:
            # Metric not found in context, condition does not apply
            return False

        # Parse the comparison value
        try:
            comparison_value = float(value_str.strip())
        except ValueError:
            # Try as string
            comparison_value = value_str.strip().strip('"').strip("'")

        # Perform comparison
        return self._compare(metric_value, operator, comparison_value)

    def _get_nested_value(self, data: Dict[str, Any], path: str) -> Any:
        """
        Get a nested value from a dictionary using dot notation.

        Example: "eval_metrics.fail_rate" -> data["eval_metrics"]["fail_rate"]
        """
        parts = path.split('.')
        current = data

        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None

        return current

    def _compare(self, left: Any, operator: str, right: Any) -> bool:
        """Perform safe comparison between two values."""
        try:
            if operator == '>':
                return float(left) > float(right)
            elif operator == '>=':
                return float(left) >= float(right)
            elif operator == '<':
                return float(left) < float(right)
            elif operator == '<=':
                return float(left) <= float(right)
            elif operator == '==':
                return left == right
            elif operator == '!=':
                return left != right
            else:
                raise ValueError(f"Unsupported operator: {operator}")
        except (ValueError, TypeError) as e:
            logger.info(f"Comparison error: {e}")
            return False


class RuleEngine:
    """Engine for evaluating multiple rules against context."""

    def __init__(self, rules: List[Rule]):
        """Initialize with a list of rules."""
        self.rules = sorted(rules, key=lambda r: r.priority, reverse=True)

    def evaluate_all(self, context: Dict[str, Any]) -> List[Tuple[Rule, bool]]:
        """
        Evaluate all rules against the context.

        Returns a list of (rule, result) tuples.
        """
        results = []
        for rule in self.rules:
            result = rule.evaluate(context)
            results.append((rule, result))
        return results

    def find_triggered_rules(self, context: Dict[str, Any]) -> List[Rule]:
        """
        Find all rules that are triggered (evaluate to True).

        Returns a list of triggered rules, sorted by priority.
        """
        triggered = []
        for rule in self.rules:
            if rule.evaluate(context):
                triggered.append(rule)
        return triggered

    def get_highest_priority_action(self, context: Dict[str, Any]) -> Tuple[Optional[str], List[Rule]]:
        """
        Get the highest priority action based on triggered rules.

        Returns (action, triggered_rules) tuple.
        Action precedence: "block" > "hold" > "allow"
        """
        triggered = self.find_triggered_rules(context)

        if not triggered:
            return None, []

        # Sort by action precedence
        action_priority = {"block": 3, "reject": 3, "hold": 2, "allow": 1}

        # Find highest priority action
        highest_action = max(
            triggered,
            key=lambda r: action_priority.get(r.action.lower(), 0)
        )

        return highest_action.action, triggered