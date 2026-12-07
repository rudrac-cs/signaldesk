
from typing import Literal
from datetime import timezone

import psycopg
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .database import get_connection
from fraud_detection import evaluate_transaction


app = FastAPI(title="SignalDesk API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "PATCH"],
    allow_headers=["*"],
)


def add_fraud_risk(transaction: dict) -> dict:
    transaction = dict(transaction)

    transaction["amount"] = float(transaction["amount"])

    transaction["timestamp"] = (
        transaction["timestamp"]
        .astimezone(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )

    result = evaluate_transaction(transaction, history=None)

    return {**transaction, **result}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/transactions")
def list_transactions():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, merchant, amount,
                           currency, timestamp, status
                    FROM transactions
                    ORDER BY id
                    """
                )
                transactions = cur.fetchall()

        return [add_fraud_risk(txn) for txn in transactions]

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )


@app.get("/api/transactions/{transaction_id}")
def get_transaction(transaction_id: str):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, merchant, amount,
                           currency, timestamp, status
                    FROM transactions
                    WHERE id = %s
                    """,
                    (transaction_id,)
                )
                transaction = cur.fetchone()

        if transaction is None:
            raise HTTPException(
                status_code=404,
                detail="Transaction not found"
            )

        return add_fraud_risk(transaction)

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )


class ReviewRequest(BaseModel):
    status: Literal["legitimate", "escalated"]


@app.patch("/api/transactions/{transaction_id}/review")
def review_transaction(
    transaction_id: str,
    review: ReviewRequest
):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE transactions
                    SET status = %s
                    WHERE id = %s
                    RETURNING id, merchant, amount,
                              currency, timestamp, status
                    """,
                    (review.status, transaction_id)
                )

                transaction = cur.fetchone()

                if transaction is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Transaction not found"
                    )

                response = add_fraud_risk(transaction)

            conn.commit()

        return response

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )
