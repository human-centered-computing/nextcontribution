ALTER TABLE contributions ADD COLUMN request_digest VARCHAR(64);
CREATE TABLE ledger_outbox (
    anchor_id VARCHAR(128) PRIMARY KEY,
    contribution_id VARCHAR(128) NOT NULL REFERENCES contributions(contribution_id),
    snapshot_number INTEGER NOT NULL,
    event_id VARCHAR(64) NOT NULL UNIQUE,
    snapshot_json TEXT NOT NULL,
    nonce_hex VARCHAR(64) NOT NULL,
    commitment VARCHAR(64) NOT NULL,
    previous_anchor_id VARCHAR(128),
    transaction_json TEXT,
    submission_id VARCHAR(64),
    status VARCHAR(32) NOT NULL,
    receipt_json TEXT,
    transaction_id BIGINT,
    last_error VARCHAR(256),
    attempts INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    UNIQUE(contribution_id, snapshot_number)
);
CREATE INDEX ledger_outbox_pending ON ledger_outbox(status, created_at);
