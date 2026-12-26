-- Phase 3 sample sales database (spec sections 7, 15, 20).
-- Local demo credentials only; never reuse these outside a local dev environment.

CREATE SCHEMA IF NOT EXISTS sales AUTHORIZATION assistant_app;

CREATE TABLE sales.customers (
    customer_id SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    segment     TEXT NOT NULL CHECK (segment IN ('enterprise', 'smb', 'consumer')),
    created_at  TIMESTAMPTZ NOT NULL
);

CREATE TABLE sales.products (
    product_id SERIAL PRIMARY KEY,
    name       TEXT NOT NULL,
    category   TEXT NOT NULL
);

CREATE TABLE sales.orders (
    order_id    SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES sales.customers(customer_id),
    order_date  DATE NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('completed', 'cancelled', 'pending'))
);

CREATE TABLE sales.order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id       INT NOT NULL REFERENCES sales.orders(order_id),
    product_id     INT NOT NULL REFERENCES sales.products(product_id),
    quantity       INT NOT NULL CHECK (quantity > 0),
    unit_price     NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0)
);

INSERT INTO sales.customers (name, segment, created_at) VALUES
    ('Acme Corp',       'enterprise', '2023-02-01T00:00:00Z'),
    ('Globex Inc',      'enterprise', '2023-05-15T00:00:00Z'),
    ('Initech',         'smb',        '2024-01-10T00:00:00Z'),
    ('Umbrella LLC',    'smb',        '2024-06-20T00:00:00Z'),
    ('Jane Doe',        'consumer',   '2025-01-05T00:00:00Z'),
    ('John Smith',      'consumer',   '2025-03-18T00:00:00Z');

INSERT INTO sales.products (name, category) VALUES
    ('Pro Plan',        'subscription'),
    ('Team Plan',       'subscription'),
    ('Onboarding',      'services'),
    ('Support Package', 'services');

INSERT INTO sales.orders (customer_id, order_date, status) VALUES
    (1, '2026-07-03', 'completed'),
    (2, '2026-07-12', 'completed'),
    (3, '2026-07-20', 'cancelled'),
    (5, '2026-07-25', 'completed'),
    (1, '2026-08-02', 'completed'),
    (4, '2026-08-09', 'completed'),
    (6, '2026-08-15', 'pending'),
    (2, '2026-08-28', 'completed'),
    (1, '2026-09-04', 'completed'),
    (3, '2026-09-11', 'completed'),
    (5, '2026-09-19', 'cancelled'),
    (4, '2026-09-26', 'completed'),
    (2, '2026-10-01', 'completed'),
    (6, '2026-10-10', 'completed'),
    (1, '2026-10-17', 'completed'),
    (3, '2026-10-23', 'completed'),
    (4, '2026-11-02', 'completed'),
    (5, '2026-11-08', 'completed'),
    (2, '2026-11-15', 'cancelled'),
    (6, '2026-11-21', 'completed'),
    (1, '2026-12-01', 'completed'),
    (3, '2026-12-07', 'completed'),
    (5, '2026-12-14', 'completed'),
    (4, '2026-12-20', 'pending');

INSERT INTO sales.order_items (order_id, product_id, quantity, unit_price) VALUES
    (1, 1, 2, 199.00), (1, 3, 1, 500.00),
    (2, 2, 1, 499.00),
    (3, 1, 1, 199.00),
    (4, 4, 1, 99.00),
    (5, 1, 3, 199.00),
    (6, 2, 2, 499.00),
    (7, 1, 1, 199.00),
    (8, 2, 1, 499.00), (8, 4, 2, 99.00),
    (9, 1, 2, 199.00),
    (10, 3, 1, 500.00),
    (11, 4, 1, 99.00),
    (12, 2, 1, 499.00),
    (13, 1, 1, 199.00),
    (14, 2, 2, 499.00),
    (15, 1, 2, 199.00), (15, 4, 1, 99.00),
    (16, 3, 1, 500.00),
    (17, 2, 1, 499.00),
    (18, 1, 3, 199.00),
    (19, 4, 1, 99.00),
    (20, 2, 1, 499.00),
    (21, 1, 2, 199.00),
    (22, 3, 1, 500.00),
    (23, 1, 1, 199.00),
    (24, 2, 1, 499.00);

-- Least-privilege, read-only account for the SQL Agent (spec 7.7, 15).
-- A real deployment must set a strong password via a secrets manager, not this file.
CREATE ROLE assistant_readonly LOGIN PASSWORD 'assistant_readonly_local_only';
ALTER ROLE assistant_readonly SET statement_timeout = '15s';

GRANT CONNECT ON DATABASE assistant TO assistant_readonly;
GRANT USAGE ON SCHEMA sales TO assistant_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA sales TO assistant_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA sales GRANT SELECT ON TABLES TO assistant_readonly;

-- The read-only account must never see the application/document tables (spec 15).
REVOKE ALL ON SCHEMA public FROM assistant_readonly;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
