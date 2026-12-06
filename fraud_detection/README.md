# Abijay's fraud detection component

This component belongs in the top-level fraud_detection folder of the existing
SignalDesk repository, alongside backend, frontend, and docs. Work on the
feature/abijay-fraud branch. Its rules, tests, demo, and documentation are all
inside this folder. The component runs independently with Python 3.10 or newer.

## Add it to the project

Extract the download into a separate location. Copy its fraud_detection folder
into your existing signaldesk project folder. If you previously added copies at
backend/app/fraud_rules.py and backend/tests/test_fraud_rules.py, move those own
files outside the repository as a backup before removing their old locations.
Do the same for backend/demo_fraud.py if you added it. Keep teammates' files in
place. The new package contains the updated versions with the correct imports.

Run all commands below from the signaldesk project root. In PowerShell, the
prompt should end in signaldesk>, with backend and fraud_detection beneath it.

## Run tests and the Week 3 demo

```powershell
py -3 -m unittest discover -s fraud_detection/tests -p test_fraud_rules.py -v
py -3 -m fraud_detection.demo_fraud
```

On macOS/Linux, replace py -3 with python3. With a project virtual environment,
use its Python executable. The module, demo, and tests use the standard library.
The prepared package passes 32 tests. They cover rule thresholds, account and
time filtering, unavailable history, risk levels, and Week 3 explanations.

## Catch up on the three plans

| Plan | Deliverable in this component |
|---|---|
| Week 1 | A working amount rule, understandable explanation, and above/below tests |
| Week 2 | Three separate rules, risk scores and levels, explanations, and sample scenarios |
| Week 3 | Verifiable Metro/Northside explanations, above/below checks, missing-history notes, and this backend handoff |

Run and understand the tests locally, agree on demo settings with Janette,
and verify the displayed explanation during the team demo. Commit the files on
your feature branch, push it, and open a pull request for review. Include the
relevant GitHub Issue, test result, and a short demonstration recording.

## Rules and proposed settings

| Function | Trigger |
|---|---|
| large_amount_rule | Amount strictly above $5,000 |
| rapid_transactions_rule | At least 5 transactions from one account within 5 minutes, including the current purchase |
| unusual_spending_rule | Amount strictly above 3 times the mean of at least 5 strictly earlier purchases from that account |

The amount example is from the assignment. The count, time window, minimum
history, multiplier, and score weights are proposed demo settings to agree on
with the team. Constants at the top of fraud_rules.py control these choices.

The recent window includes its lower boundary and distinct events with equal
timestamps. The spending average uses strictly earlier timestamps. Both history
rules exclude the current ID, future records, and other accounts. Repeated IDs
are counted once. Supply unique IDs and resolve conflicting duplicates first.

## Scores and explanations

| Triggered rules | Score | Risk level |
|---|---|---|
| 0 | 0 | low |
| 1 | 40 | medium |
| 2 | 80 | high |
| 3 | 100 | high |

Each triggered rule contributes an explanation. A non-triggering amount rule
also receives an explanation with the amount and threshold. Use triggered_rules
to count triggered conditions. evaluation_notes identifies skipped checks.
Risk reflects the rules that could be evaluated from the supplied information.
The tests verify the designed synthetic scenarios. Discuss false alarms and
missed low-value suspicious activity when explaining the prototype's limits.

## Week 3 example results

The default remains strictly above $5,000. Agree on the final demo threshold
with Janette. At this setting, and with unavailable history, the demo returns
these results.

| Purchase | Amount | Score | Risk level |
|---|---|---|---|
| Metro Electronics, TXN-1041 | $2,499.00 | 0 | low |
| Northside Grocers, TXN-1042 | $58.20 | 0 | low |
| Synthetic control, TXN-DEMO-6000 | $6,000.00 | 40 | medium |

Both named purchases receive an explanation that the amount rule did not
trigger. Missing history produces an explicit skipped-check note. Any later
spending-spike claim must use an actual sufficient account history.

## Contract for integration with Janette

From the project root, the public import and an amount-only call are as follows.

```python
from fraud_detection import evaluate_transaction

transaction = {"id": "TXN-1041", "amount": 2499.00}
result = evaluate_transaction(transaction)
transaction_with_risk = {**transaction, **result}
```

Expected output follows.

```json
{
  "risk_score": 0,
  "risk_level": "low",
  "reasons": [
    "Amount $2,499.00 does not exceed the $5,000.00 threshold. The amount rule did not trigger."
  ],
  "triggered_rules": [],
  "evaluation_notes": [
    "Rapid-transactions and unusual-spending checks skipped: history unavailable."
  ]
}
```

For history-based checks, call evaluate_transaction(transaction, history).
Each record needs a unique string id, string account_id, nonnegative numeric
amount, and a timezone-aware ISO timestamp such as 2026-11-01T12:00:00Z. Amounts
accept int, float, or Decimal, including values returned by a database driver.
Use synthetic USD records for this prototype. Invalid required input raises
ValueError, which the backend should handle through its input validation.

None means history is unavailable. An empty list means a known empty history.
The function filters the supplied history by account and time. Agree on the
completeness of that history and any lookback policy with Janette.

This package returns risk fields, explanations, and notes. Its result can be
merged into a transaction response while preserving review status. During
integration, coordinate the import path and startup command with Janette.
One supported layout is to start her existing FastAPI app from the project root
using the following command in the team's configured Python environment.

```powershell
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

Python's -m invocation from the root makes fraud_detection importable, while
--app-dir backend locates her existing app package. Confirm the current backend
structure before applying this startup example. The package has been tested
independently; API and dashboard integration still require the team's code.

For the team demo, verify that the displayed amount and threshold match the
actual rule. Janette and Marvel handle persistence. Check with them that risk
evaluation preserves Metro's escalated review status and leaves Northside's
pending_review status intact after restarting the backend.
