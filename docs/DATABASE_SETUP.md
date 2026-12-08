
# SignalDesk — Week 3 Database Setup

## Overview

The FastAPI backend now retrieves transactions from PostgreSQL
and permanently stores reviewer decisions.

### Backend Features

- PostgreSQL-backed transaction retrieval
- Persistent legitimate and escalated review statuses
- Fraud detection scoring and readable explanations
- Parameterized SQL queries
- Database error handling
- CORS support for frontend GET and PATCH requests
- Isolated PostgreSQL database for automated API tests

## Database Configuration

The project uses PostgreSQL 16.

Docker users can start PostgreSQL with:

    docker compose up -d db

Docker is configured to use local port 5435.

Postgres.app users can use port 5432 instead.

Postgres.app was used during local development because
the current Docker Desktop release was incompatible with
the developer's macOS version.

## Environment Variables

Create backend/.env or add the following database settings
to your existing file:

    DB_HOST=localhost
    DB_PORT=5435
    DB_NAME=signaldesk
    DB_USER=signaldesk
    DB_PASSWORD=your_local_password

Postgres.app users should change DB_PORT to 5432.

Never commit actual credentials or the .env file.

## Provisional Database Schema

The following local schema was created to allow backend
development to continue while the official database schema
was pending.

    CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        merchant TEXT NOT NULL,
        amount NUMERIC(12,2) NOT NULL,
        currency VARCHAR(3) NOT NULL,
        timestamp TIMESTAMPTZ NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending_review',
        CHECK (status IN (
            'pending_review',
            'legitimate',
            'escalated'
        ))
    );

## Synthetic Seed Data

Run the following SQL in the signaldesk development database:

    INSERT INTO transactions
        (id, merchant, amount, currency, timestamp, status)
    VALUES
        ('TXN-1041', 'Metro Electronics', 2499.00, 'USD',
         '2026-10-26T15:30:00Z', 'pending_review'),
        ('TXN-1042', 'Northside Grocers', 58.20, 'USD',
         '2026-10-26T14:10:00Z', 'pending_review'),
        ('TXN-1043', 'Brightline Travel', 860.50, 'USD',
         '2026-10-25T22:45:00Z', 'pending_review'),
        ('TXN-1044', 'Lakeside Market', 120.00, 'USD',
         '2026-10-25T18:05:00Z', 'pending_review'),
        ('TXN-1045', 'Summit Digital', 1750.00, 'USD',
         '2026-10-25T10:20:00Z', 'pending_review'),
        ('TXN-DEMO-6000', 'Synthetic Control Store', 6000.00,
         'USD', '2026-10-26T16:00:00Z', 'pending_review')
    ON CONFLICT (id) DO NOTHING;

The seed command preserves existing review decisions and
prevents duplicate transaction IDs.

## Running the Backend

From the project root, activate your Python environment
and install the dependencies:

    python -m pip install -r backend/requirements.txt

Start FastAPI:

    python -m uvicorn app.main:app --app-dir backend --reload --port 8000

Swagger documentation:

    http://localhost:8000/docs

## API Endpoints

- GET /health
- GET /api/transactions
- GET /api/transactions/{transaction_id}
- PATCH /api/transactions/{transaction_id}/review

Example review request:

    {"status": "escalated"}

## Automated Testing

Create a separate database named signaldesk_test,
owned by the signaldesk database user.

Run the transaction table creation SQL in that database.

The pytest fixture automatically seeds and resets
the testing records before each test.

Run backend tests from the project root:

    PYTHONPATH=backend:. python -m pytest backend/tests -v

Run fraud detection tests:

    python -m unittest discover -s fraud_detection/tests -p test_fraud_rules.py -v

Verified results:

- Backend API tests: 10 passed
- Fraud detection tests: 32 passed
- Total: 42 passed
- CORS preflight: HTTP 200
- Development database isolation: passed

## Review Status Verification

Metro Electronics (TXN-1041): escalated

Northside Grocers (TXN-1042): pending_review

The saved database records were verified directly
using PostgreSQL.

### Server Restart Verification

- FastAPI was restarted without reseeding PostgreSQL.
- TXN-1041 retained its escalated status.
- TXN-1042 remained pending_review.
- All 42 automated tests passed.
- Development database isolation was verified.

Result: Persistent review storage successfully verified.

## Remaining Integration Tasks

- Complete frontend-to-backend review button testing.
- Reconcile the provisional schema with Marvel's official schema.
- Complete the team demonstration.
- Integrate Jack Henry Garden sandbox data as a future stretch goal.

All current demonstration transactions are synthetic.

## Week 3 Final Team Integration Verification

### Database Integration
- Integrated Marvel's official Database/transactions.sql.
- Verified all six synthetic transaction records and timestamps.
- Confirmed seed script prevents duplicates and preserves review decisions.
- Tested using an isolated signaldesk_integration database.

### Frontend Integration
- Integrated Arnav's frontend review buttons.
- Verified browser GET requests return HTTP 200.
- Verified CORS preflight and both review requests return HTTP 200.
- Confirmed frontend review decisions update PostgreSQL records.

### End-to-End Persistence
- Successfully marked Metro Electronics as legitimate through the dashboard.
- Flagged Metro Electronics for investigation.
- Restarted FastAPI without reseeding PostgreSQL.
- Confirmed TXN-1041 remained escalated.
- Confirmed TXN-1042 remained pending_review.
- Fraud risk scores and explanations remained intact.

### Automated Testing
- Backend API tests: 10/10 passed after team code merge.
- Fraud detection tests: 32/32 passed after team code merge.
- Total: 42/42 tests passed.

Result: Core Week 3 end-to-end team integration successfully verified.

### Known Limitations
- Fraud evaluation currently uses amount-based scoring because account history is unavailable.
- Jack Henry FastAPI integration remains an optional stretch goal.
- Team demonstration and PR approval remain outstanding.