-- One institution per independently provisioned database/schema.
CREATE TABLE contribution_institution_binding (
    slot INT PRIMARY KEY CHECK (slot = 1),
    institution_id VARCHAR(128),
    issuer_uri VARCHAR(2048),
    legacy_started BOOLEAN NOT NULL DEFAULT FALSE,
    CHECK (NOT legacy_started OR institution_id IS NULL),
    CHECK ((institution_id IS NULL AND issuer_uri IS NULL)
        OR (institution_id IS NOT NULL AND issuer_uri IS NOT NULL))
);
INSERT INTO contribution_institution_binding (slot) VALUES (1);
