CREATE TABLE contributions (
    contribution_id VARCHAR(128) PRIMARY KEY,
    event_id VARCHAR(255) NOT NULL UNIQUE,
    project_id VARCHAR(128) NOT NULL,
    task_id VARCHAR(128),
    artifact_id VARCHAR(128),
    revision_id VARCHAR(128),
    uploader_actor_id VARCHAR(128) NOT NULL,
    uploader_actor_type VARCHAR(64) NOT NULL,
    title VARCHAR(512) NOT NULL,
    contributors_json TEXT NOT NULL,
    ai_assisted BOOLEAN NOT NULL,
    effort_json TEXT NOT NULL,
    contribution_json TEXT NOT NULL,
    benefit_json TEXT NOT NULL,
    verification_status VARCHAR(64) NOT NULL,
    recorded_at TIMESTAMP NOT NULL
);

CREATE TABLE contribution_reviews (
    review_id VARCHAR(128) PRIMARY KEY,
    contribution_id VARCHAR(128) NOT NULL REFERENCES contributions(contribution_id),
    reviewer_actor_id VARCHAR(128) NOT NULL,
    outcome VARCHAR(64) NOT NULL,
    rationale TEXT NOT NULL,
    reviewed_at TIMESTAMP NOT NULL
);

CREATE TABLE contribution_corrections (
    correction_id VARCHAR(128) PRIMARY KEY,
    contribution_id VARCHAR(128) NOT NULL REFERENCES contributions(contribution_id),
    requester_actor_id VARCHAR(128) NOT NULL,
    correction_type VARCHAR(64) NOT NULL,
    description TEXT NOT NULL,
    updated_human_ai_division TEXT,
    recorded_at TIMESTAMP NOT NULL
);
