
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    account_id VARCHAR(20) NOT NULL,
    amount NUMERIC(12,2) NOT NULL CHECK (amount >= 0),
    transaction_date TIMESTAMP NOT NULL,
    merchant VARCHAR(100) NOT NULL,
    risk_level VARCHAR(10) NOT NULL
        CHECK (risk_level IN ('Low', 'Medium', 'High')),
    transaction_status VARCHAR(20) NOT NULL
        CHECK (transaction_status IN
        ('Pending', 'Completed', 'Flagged', 'Under Review'))
);

INSERT INTO transactions
(account_id, amount, transaction_date, merchant,
 risk_level, transaction_status)
VALUES
('ACC1001', 25.50, '2026-11-10 09:15:00',
 'Starbucks', 'Low', 'Completed'),

('ACC1002', 89.99, '2026-11-10 11:30:00',
 'Amazon', 'Low', 'Completed'),

('ACC1003', 450.00, '2026-11-11 14:20:00',
 'Best Buy', 'Medium', 'Pending'),

('ACC1004', 3200.00, '2026-11-11 16:45:00',
 'Electronics Store', 'High', 'Flagged'),

('ACC1005', 12.75, '2026-11-12 08:10:00',
 'McDonalds', 'Low', 'Completed'),

('ACC1006', 750.00, '2026-11-12 13:05:00',
 'Online Marketplace', 'Medium', 'Under Review'),

('ACC1007', 8900.00, '2026-11-13 22:30:00',
 'International Transfer', 'High', 'Flagged'),

('ACC1008', 65.40, '2026-11-14 10:00:00',
 'Walmart', 'Low', 'Completed'),

('ACC1009', 1500.00, '2026-11-15 18:40:00',
 'Luxury Retailer', 'Medium', 'Pending'),

('ACC1010', 12500.00, '2026-11-16 02:15:00',
 'Wire Transfer', 'High', 'Under Review');

SELECT * FROM transactions;

