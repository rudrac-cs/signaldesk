
import pytest

from app.database import get_connection
from app.sample_data import TRANSACTIONS


@pytest.fixture(autouse=True)
def setup_test_database(monkeypatch):
    monkeypatch.setenv("DB_NAME", "signaldesk_test")

    with get_connection() as conn:
        if conn.info.dbname != "signaldesk_test":
            raise RuntimeError(
                "Tests must only run on signaldesk_test"
            )

        with conn.cursor() as cur:
            cur.execute("DELETE FROM transactions")

            for transaction in TRANSACTIONS:
                cur.execute(
                    """
                    INSERT INTO transactions
                    (id, merchant, amount, currency,
                     timestamp, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        transaction["id"],
                        transaction["merchant"],
                        transaction["amount"],
                        transaction["currency"],
                        transaction["timestamp"],
                        "pending_review",
                    ),
                )

        conn.commit()

    yield
