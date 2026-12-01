"""Standalone explainable rules for SignalDesk's synthetic USD transactions.

Janette can call evaluate_transaction(transaction, history) from the backend.
Amount-only evaluation requires a nonnegative numeric amount. When history is
supplied, each transaction also needs a unique string id, string account_id,
and ISO timestamp with a timezone, such as 2026-11-01T12:00:00Z.
History contains unique transactions available to the backend. The rules filter
it to the same account and exclude the current transaction and future records.
Passing None means history is unavailable; passing [] means a known empty history.
"""

from datetime import datetime, timedelta
from decimal import Decimal


# Illustrative prototype settings, to discuss and adjust with the team.
LARGE_AMOUNT_THRESHOLD = 5000
RAPID_TRANSACTION_COUNT = 5
RAPID_WINDOW = timedelta(minutes=5)
MIN_SPENDING_HISTORY = 5
SPENDING_MULTIPLIER = 3
POINTS_PER_RULE = 40


def _amount(transaction: dict) -> Decimal:
    value = transaction.get("amount")
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError("amount must be a nonnegative number")
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("amount must be finite and nonnegative")
    return amount


def _timestamp(transaction: dict) -> datetime:
    value = transaction.get("timestamp")
    if not isinstance(value, str):
        raise ValueError("timestamp must be an ISO string with a timezone")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("timestamp must be an ISO string with a timezone") from error
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone, such as Z or +00:00")
    return parsed


def _account_history(transaction: dict, history: list[dict]) -> list[dict]:
    """Select distinct records from this account at or before the current time."""
    for field in ("id", "account_id"):
        if not isinstance(transaction.get(field), str) or not transaction[field].strip():
            raise ValueError(f"{field} must be a nonempty string")

    current_time = _timestamp(transaction)
    previous = []
    seen_ids = {transaction["id"]}
    for record in history:
        if record.get("account_id") != transaction["account_id"]:
            continue
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("Each history transaction needs a nonempty string id")
        if record_id in seen_ids:
            continue
        seen_ids.add(record_id)
        if _timestamp(record) <= current_time:
            _amount(record)
            previous.append(record)
    return previous


def large_amount_rule(transaction: dict) -> str | None:
    """Return a reason when the amount is strictly above $5,000."""
    amount = _amount(transaction)
    if amount > LARGE_AMOUNT_THRESHOLD:
        return f"Amount ${amount:,.2f} exceeds the ${LARGE_AMOUNT_THRESHOLD:,.2f} threshold."
    return None


def rapid_transactions_rule(transaction: dict, history: list[dict]) -> str | None:
    """Flag at least five same-account transactions in five minutes, including this one."""
    start = _timestamp(transaction) - RAPID_WINDOW
    previous = _account_history(transaction, history)
    count = 1 + sum(_timestamp(record) >= start for record in previous)
    if count >= RAPID_TRANSACTION_COUNT:
        return f"{count} transactions from this account within 5 minutes, including this one."
    return None


def unusual_spending_rule(transaction: dict, history: list[dict]) -> str | None:
    """Compare with the mean of at least five strictly earlier same-account purchases."""
    current_time = _timestamp(transaction)
    previous = [
        record for record in _account_history(transaction, history)
        if _timestamp(record) < current_time
    ]
    if len(previous) < MIN_SPENDING_HISTORY:
        return None
    historical_total = sum(_amount(record) for record in previous)
    average = historical_total / len(previous)
    if average <= 0:
        return None
    amount = _amount(transaction)
    if amount * len(previous) > SPENDING_MULTIPLIER * historical_total:
        return (
            f"Amount ${amount:,.2f} exceeds {SPENDING_MULTIPLIER} times this account's "
            f"average of ${average:,.2f} across {len(previous)} earlier transactions."
        )
    return None


def evaluate_transaction(transaction: dict, history: list[dict] | None = None) -> dict:
    """Return JSON-compatible scores, explanations, rule names, and skipped-check notes.

    Risk is low for zero triggered rules, medium for one, and high for two or three.
    Each triggered rule adds 40 points, capped at 100. Only supplied historical
    information is evaluated. The result's evaluation_notes explain skipped checks.
    """
    amount = _amount(transaction)
    checks = [("large_amount", large_amount_rule(transaction))]
    notes = []

    if history is None:
        notes.append("Rapid-transactions and unusual-spending checks skipped: history unavailable.")
    else:
        previous = _account_history(transaction, history)
        checks.append(("rapid_transactions", rapid_transactions_rule(transaction, previous)))
        earlier = [record for record in previous if _timestamp(record) < _timestamp(transaction)]
        if len(earlier) < MIN_SPENDING_HISTORY:
            notes.append(
                f"Unusual-spending check skipped: needs at least {MIN_SPENDING_HISTORY} "
                f"earlier transactions from this account; received {len(earlier)}."
            )
        elif sum(_amount(record) for record in earlier) == 0:
            notes.append("Unusual-spending check skipped: historical average is zero.")
        else:
            checks.append(("unusual_spending", unusual_spending_rule(transaction, earlier)))

    triggered = [name for name, reason in checks if reason is not None]
    reasons = [reason for name, reason in checks if reason is not None]
    if "large_amount" not in triggered:
        reasons.insert(
            0,
            f"Amount ${amount:,.2f} does not exceed the ${LARGE_AMOUNT_THRESHOLD:,.2f} "
            "threshold. The amount rule did not trigger.",
        )
    levels = {0: "low", 1: "medium", 2: "high", 3: "high"}
    return {
        "risk_score": min(len(triggered) * POINTS_PER_RULE, 100),
        "risk_level": levels[len(triggered)],
        "reasons": reasons,
        "triggered_rules": triggered,
        "evaluation_notes": notes,
    }
