"""Print the Week 3 purchases and an above-threshold synthetic control.

Run from the project root with python -m fraud_detection.demo_fraud.
"""

import json

from .fraud_rules import evaluate_transaction


DEMO_PURCHASES = [
    {
        "id": "TXN-1041",
        "merchant": "Metro Electronics",
        "amount": 2499.00,
        "currency": "USD",
        "timestamp": "2026-10-26T15:30:00Z",
    },
    {
        "id": "TXN-1042",
        "merchant": "Northside Grocers",
        "amount": 58.20,
        "currency": "USD",
        "timestamp": "2026-10-26T14:10:00Z",
    },
    {
        "id": "TXN-DEMO-6000",
        "merchant": "Synthetic above-threshold example",
        "amount": 6000.00,
        "currency": "USD",
        "timestamp": "2026-10-26T16:00:00Z",
    },
]


if __name__ == "__main__":
    results = [
        {**purchase, **evaluate_transaction(purchase)}
        for purchase in DEMO_PURCHASES
    ]
    print(json.dumps(results, indent=2))
