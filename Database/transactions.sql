CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY,
    merchant TEXT NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    timestamp TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_review'
        CHECK (status IN (
            'pending_review',
            'legitimate',
            'escalated'
        ))
);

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

    ('TXN-DEMO-6000', 'Synthetic Control Store', 6000.00, 'USD',
     '2026-10-26T16:00:00Z', 'pending_review')

ON CONFLICT (id) DO NOTHING;

SELECT * FROM transactions ORDER BY id;
