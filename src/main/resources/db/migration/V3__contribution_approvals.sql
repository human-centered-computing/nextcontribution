ALTER TABLE contributions
    ADD COLUMN approval_status VARCHAR(64) NOT NULL DEFAULT 'PENDING_APPROVAL';

CREATE TABLE contribution_approvals (
    approval_id VARCHAR(128) PRIMARY KEY,
    contribution_id VARCHAR(128) NOT NULL REFERENCES contributions(contribution_id),
    approver_actor_id VARCHAR(128) NOT NULL,
    approver_name VARCHAR(256),
    decision VARCHAR(64) NOT NULL,
    rationale TEXT NOT NULL,
    decided_at TIMESTAMP NOT NULL
);

CREATE INDEX idx_contribution_approvals_cid ON contribution_approvals(contribution_id, decided_at);
