CREATE TABLE accounts (
    id text PRIMARY KEY,
    balance bigint NOT NULL CHECK (balance >= 0)
);
CREATE TABLE journal (
    request_id text PRIMARY KEY,
    source_balance bigint NOT NULL
);
