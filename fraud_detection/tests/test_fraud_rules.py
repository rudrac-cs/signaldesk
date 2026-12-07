"""Synthetic checks. Run from the project root using the README's test command."""

import json
import unittest
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fraud_detection.fraud_rules import (
    evaluate_transaction,
    large_amount_rule,
    rapid_transactions_rule,
    unusual_spending_rule,
)


NOW = datetime(2026, 11, 1, 12, tzinfo=timezone.utc)


def transaction(identifier="current", amount=100, minutes_ago=0, account="ACCOUNT-A"):
    return {
        "id": identifier,
        "account_id": account,
        "amount": amount,
        "timestamp": (NOW - timedelta(minutes=minutes_ago)).isoformat(),
    }


def normal_history(amount=100):
    return [transaction(f"old-{index}", amount, (index + 1) * 60) for index in range(5)]


class FraudRulesTests(unittest.TestCase):
    def test_large_amount_boundaries(self):
        for amount, expected in [(4999.99, False), (5000, False), (5000.01, True)]:
            with self.subTest(amount=amount):
                self.assertEqual(large_amount_rule(transaction(amount=amount)) is not None, expected)

    def test_rapid_rule_includes_current_purchase_and_window_boundary(self):
        history = [transaction(f"recent-{index}", minutes_ago=index) for index in (1, 2, 3, 5)]
        self.assertIn("5 transactions", rapid_transactions_rule(transaction(), history))
        self.assertIsNone(rapid_transactions_rule(transaction(), history[:-1]))

    def test_history_from_other_accounts_is_excluded(self):
        history = [transaction(f"other-{index}", 1, 1, "ACCOUNT-B") for index in range(6)]
        self.assertIsNone(rapid_transactions_rule(transaction(), history))
        self.assertIsNone(unusual_spending_rule(transaction(amount=1000), history))

    def test_future_transactions_are_excluded(self):
        history = [transaction(f"future-{index}", 1, -1) for index in range(6)]
        self.assertIsNone(rapid_transactions_rule(transaction(), history))
        self.assertIsNone(unusual_spending_rule(transaction(amount=1000), history))

    def test_events_older_than_five_minutes_do_not_trigger_rapid_rule(self):
        history = [transaction(f"old-{index}", minutes_ago=6 + index) for index in range(5)]
        self.assertIsNone(rapid_transactions_rule(transaction(), history))

    def test_duplicates_and_current_id_do_not_inflate_count(self):
        previous = transaction("previous", minutes_ago=1)
        history = [previous] * 5 + [transaction()]
        self.assertIsNone(rapid_transactions_rule(transaction(), history))

    def test_distinct_events_at_same_timestamp_count_for_rapid_rule(self):
        history = [transaction(f"same-time-{index}") for index in range(4)]
        self.assertIsNotNone(rapid_transactions_rule(transaction(), history))
        self.assertIsNone(unusual_spending_rule(transaction(amount=1000), history))

    def test_unusual_spending_requires_five_prior_records(self):
        self.assertIsNone(unusual_spending_rule(transaction(amount=1000), normal_history()[:4]))
        self.assertIsNotNone(unusual_spending_rule(transaction(amount=1000), normal_history()))

    def test_unusual_spending_multiplier_boundary(self):
        self.assertIsNone(unusual_spending_rule(transaction(amount=300), normal_history()))
        self.assertIsNotNone(unusual_spending_rule(transaction(amount=300.01), normal_history()))

    def test_cent_amounts_at_multiplier_boundary(self):
        history = normal_history(amount=100.01)
        self.assertIsNone(unusual_spending_rule(transaction(amount=300.03), history))
        self.assertIsNotNone(unusual_spending_rule(transaction(amount=300.04), history))

    def test_current_purchase_cannot_change_its_own_average(self):
        current = transaction(amount=400)
        history = normal_history() + [current]
        self.assertIn("$100.00", unusual_spending_rule(current, history))

    def test_zero_average_is_skipped_with_explanation(self):
        result = evaluate_transaction(transaction(amount=100), normal_history(amount=0))
        self.assertEqual(result["risk_level"], "low")
        self.assertIn("zero", result["evaluation_notes"][0])

    def test_low_risk_normal_purchase(self):
        result = evaluate_transaction(transaction(), normal_history())
        self.assertEqual((result["risk_score"], result["risk_level"]), (0, "low"))
        self.assertEqual(result["triggered_rules"], [])
        self.assertEqual(result["evaluation_notes"], [])
        self.assertTrue(result["reasons"])

    def test_medium_risk_large_amount_only(self):
        result = evaluate_transaction(transaction(amount=6000), normal_history(amount=3000))
        self.assertEqual((result["risk_score"], result["risk_level"]), (40, "medium"))
        self.assertEqual(result["triggered_rules"], ["large_amount"])
        self.assertIn("$6,000.00", result["reasons"][0])

    def test_medium_risk_rapid_transactions_only(self):
        recent = [transaction(f"recent-{index}", minutes_ago=index) for index in range(1, 5)]
        result = evaluate_transaction(transaction(), normal_history() + recent)
        self.assertEqual((result["risk_score"], result["risk_level"]), (40, "medium"))
        self.assertEqual(result["triggered_rules"], ["rapid_transactions"])

    def test_medium_risk_unusual_spending_only(self):
        result = evaluate_transaction(transaction(amount=400), normal_history())
        self.assertEqual((result["risk_score"], result["risk_level"]), (40, "medium"))
        self.assertEqual(result["triggered_rules"], ["unusual_spending"])

    def test_high_risk_two_rules(self):
        result = evaluate_transaction(transaction(amount=6000), normal_history())
        self.assertEqual((result["risk_score"], result["risk_level"]), (80, "high"))
        self.assertEqual(len(result["reasons"]), 2)

    def test_high_risk_three_rules_caps_score_at_100(self):
        recent = [transaction(f"recent-{index}", minutes_ago=index) for index in range(1, 5)]
        result = evaluate_transaction(transaction(amount=6000), normal_history() + recent)
        self.assertEqual((result["risk_score"], result["risk_level"]), (100, "high"))
        self.assertEqual(len(result["triggered_rules"]), 3)
        self.assertEqual(len(result["reasons"]), 3)

    def test_insufficient_history_is_reported(self):
        result = evaluate_transaction(transaction(), [])
        self.assertIn("received 0", result["evaluation_notes"][0])

    def test_unavailable_history_is_reported_separately(self):
        result = evaluate_transaction(transaction(amount=6000))
        self.assertEqual(result["risk_level"], "medium")
        self.assertIn("history unavailable", result["evaluation_notes"][0])

    def test_week_three_demo_purchases_have_verifiable_nontrigger_reasons(self):
        for identifier, amount, formatted in [
            ("TXN-1041", 2499, "$2,499.00"),
            ("TXN-1042", 58.20, "$58.20"),
        ]:
            with self.subTest(transaction_id=identifier):
                result = evaluate_transaction({"id": identifier, "amount": amount})
                self.assertEqual((result["risk_score"], result["risk_level"]), (0, "low"))
                self.assertIn(formatted, result["reasons"][0])
                self.assertIn("$5,000.00", result["reasons"][0])
                self.assertIn("amount rule did not trigger", result["reasons"][0])
                self.assertEqual(result["triggered_rules"], [])

    def test_above_threshold_explanation_contains_amount_and_threshold(self):
        result = evaluate_transaction({"id": "TXN-DEMO-6000", "amount": 6000})
        self.assertEqual((result["risk_score"], result["risk_level"]), (40, "medium"))
        self.assertIn("$6,000.00", result["reasons"][0])
        self.assertIn("$5,000.00", result["reasons"][0])
        self.assertEqual(result["triggered_rules"], ["large_amount"])

    def test_exact_threshold_has_nontrigger_explanation(self):
        result = evaluate_transaction({"amount": 5000})
        self.assertEqual(result["risk_score"], 0)
        self.assertIn("amount rule did not trigger", result["reasons"][0])

    def test_missing_history_cannot_produce_a_spending_spike_claim(self):
        result = evaluate_transaction({"amount": 2499})
        self.assertEqual(result["triggered_rules"], [])
        self.assertTrue(all("average" not in reason for reason in result["reasons"]))
        self.assertIn("history unavailable", result["evaluation_notes"][0])

    def test_explanations_do_not_count_as_triggered_rules(self):
        result = evaluate_transaction(transaction(amount=400), normal_history())
        self.assertEqual(result["triggered_rules"], ["unusual_spending"])
        self.assertEqual(result["risk_score"], 40)
        self.assertEqual(len(result["reasons"]), 2)

    def test_risk_evaluation_preserves_review_status(self):
        for status in ("pending_review", "legitimate", "escalated"):
            with self.subTest(status=status):
                current = {**transaction(amount=6000), "status": status}
                result = evaluate_transaction(current)
                self.assertNotIn("status", result)
                self.assertEqual({**current, **result}["status"], status)

    def test_invalid_amounts_raise_clear_errors(self):
        for amount in [-1, float("nan"), float("inf"), "100", True, None]:
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    evaluate_transaction(transaction(amount=amount), [])

    def test_database_decimal_amount_is_supported(self):
        result = evaluate_transaction({"amount": Decimal("5000.01")})
        self.assertEqual(result["risk_score"], 40)
        self.assertIn("$5,000.01", result["reasons"][0])
        json.dumps(result)

    def test_missing_account_id_is_rejected(self):
        current = transaction()
        del current["account_id"]
        with self.assertRaisesRegex(ValueError, "account_id"):
            evaluate_transaction(current, [])

    def test_timezone_is_required_and_z_is_supported(self):
        current = transaction()
        current["timestamp"] = "2026-11-01T12:00:00"
        with self.assertRaisesRegex(ValueError, "timezone"):
            evaluate_transaction(current, [])
        current["timestamp"] = "2026-11-01T12:00:00Z"
        self.assertEqual(evaluate_transaction(current, [])["risk_level"], "low")

    def test_equivalent_timezone_offsets_are_compared_correctly(self):
        history = [transaction(f"offset-{index}") for index in range(4)]
        for record in history:
            record["timestamp"] = "2026-11-01T06:58:00-05:00"
        self.assertIsNotNone(rapid_transactions_rule(transaction(), history))

    def test_evaluation_preserves_inputs_and_returns_serializable_data(self):
        current = transaction(amount=6000)
        history = list(reversed(normal_history()))
        before = deepcopy((current, history))
        result = evaluate_transaction(current, history)
        self.assertEqual((current, history), before)
        self.assertEqual(json.loads(json.dumps(result)), result)


if __name__ == "__main__":
    unittest.main()
