"""
Tests for the rule evaluation engine.
"""

import pytest
from aspis_moe.rules import Rule, RuleEngine


class TestRule:
    """Test suite for Rule class."""

    def test_simple_comparison_greater_than(self):
        """Test simple > comparison."""
        rule = Rule(
            name="test",
            condition="value > 10",
            action="block"
        )

        assert rule.evaluate({"value": 15}) is True
        assert rule.evaluate({"value": 5}) is False
        assert rule.evaluate({"value": 10}) is False

    def test_simple_comparison_less_than(self):
        """Test simple < comparison."""
        rule = Rule(
            name="test",
            condition="value < 10",
            action="block"
        )

        assert rule.evaluate({"value": 5}) is True
        assert rule.evaluate({"value": 15}) is False
        assert rule.evaluate({"value": 10}) is False

    def test_comparison_equals(self):
        """Test == comparison."""
        rule = Rule(
            name="test",
            condition="status == active",
            action="allow"
        )

        assert rule.evaluate({"status": "active"}) is True
        assert rule.evaluate({"status": "inactive"}) is False

    def test_nested_metric_path(self):
        """Test dot notation for nested metrics."""
        rule = Rule(
            name="test",
            condition="eval_metrics.fail_rate > 0.02",
            action="block"
        )

        context = {
            "eval_metrics": {
                "fail_rate": 0.03
            }
        }

        assert rule.evaluate(context) is True

    def test_missing_metric(self):
        """Test that missing metrics don't trigger rules."""
        rule = Rule(
            name="test",
            condition="missing_value > 10",
            action="block"
        )

        assert rule.evaluate({}) is False
        assert rule.evaluate({"other_value": 20}) is False

    def test_float_comparison(self):
        """Test float comparisons."""
        rule = Rule(
            name="test",
            condition="rate > 0.95",
            action="block"
        )

        assert rule.evaluate({"rate": 0.96}) is True
        assert rule.evaluate({"rate": 0.94}) is False

    def test_invalid_condition_format(self):
        """Test that invalid conditions don't crash."""
        rule = Rule(
            name="test",
            condition="invalid condition without operator",
            action="block"
        )

        # Should not crash, just return False
        assert rule.evaluate({"value": 10}) is False


class TestRuleEngine:
    """Test suite for RuleEngine."""

    def test_evaluate_all(self):
        """Test evaluating all rules."""
        rules = [
            Rule("rule1", "value > 10", "block"),
            Rule("rule2", "value < 5", "block"),
            Rule("rule3", "value == 7", "allow")
        ]

        engine = RuleEngine(rules)

        results = engine.evaluate_all({"value": 7})

        assert len(results) == 3
        assert results[0][1] is False  # value > 10
        assert results[1][1] is False  # value < 5
        assert results[2][1] is True   # value == 7

    def test_find_triggered_rules(self):
        """Test finding triggered rules."""
        rules = [
            Rule("rule1", "value > 10", "block", priority=10),
            Rule("rule2", "value > 5", "hold", priority=5),
            Rule("rule3", "value == 7", "allow", priority=1)
        ]

        engine = RuleEngine(rules)

        triggered = engine.find_triggered_rules({"value": 15})

        # Rules 1 and 2 should trigger (15 > 10 and 15 > 5)
        assert len(triggered) == 2
        assert "rule1" in [r.name for r in triggered]
        assert "rule2" in [r.name for r in triggered]

    def test_highest_priority_action(self):
        """Test getting highest priority action."""
        rules = [
            Rule("hold_rule", "value > 5", "hold", priority=5),
            Rule("block_rule", "value > 10", "block", priority=10)
        ]

        engine = RuleEngine(rules)

        # Only hold should trigger
        action, triggered = engine.get_highest_priority_action({"value": 7})
        assert action == "hold"
        assert len(triggered) == 1

        # Both should trigger, block should win
        action, triggered = engine.get_highest_priority_action({"value": 15})
        assert action == "block"
        assert len(triggered) == 2

    def test_action_precedence(self):
        """Test that block > hold > allow in precedence."""
        rules = [
            Rule("allow_rule", "value > 0", "allow", priority=1),
            Rule("hold_rule", "value > 5", "hold", priority=1),
            Rule("block_rule", "value > 10", "block", priority=1)
        ]

        engine = RuleEngine(rules)

        # All rules trigger, block should win
        action, triggered = engine.get_highest_priority_action({"value": 15})
        assert action == "block"

        # Only allow and hold trigger, hold should win
        action, triggered = engine.get_highest_priority_action({"value": 7})
        assert action == "hold"

    def test_no_triggered_rules(self):
        """Test behavior when no rules are triggered."""
        rules = [
            Rule("rule1", "value > 100", "block")
        ]

        engine = RuleEngine(rules)

        action, triggered = engine.get_highest_priority_action({"value": 5})

        assert action is None
        assert len(triggered) == 0
