CREATE TABLE IF NOT EXISTS planning_validation_runs (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id), planning_id VARCHAR(36) NOT NULL REFERENCES plannings(id), requested_by_user_id VARCHAR(36) NOT NULL REFERENCES users(id), is_valid BOOLEAN NOT NULL DEFAULT FALSE, score INTEGER NOT NULL DEFAULT 0, errors_json TEXT NOT NULL DEFAULT '[]', warnings_json TEXT NOT NULL DEFAULT '[]', dimensions_json TEXT NOT NULL DEFAULT '{}', created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_planning_validation_runs_planning_id ON planning_validation_runs(planning_id);
CREATE TABLE IF NOT EXISTS planning_domain_events (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id), planning_id VARCHAR(36) NOT NULL REFERENCES plannings(id), actor_user_id VARCHAR(36) NOT NULL REFERENCES users(id), event_name VARCHAR(100) NOT NULL, aggregate_version INTEGER NOT NULL DEFAULT 1, payload_json TEXT NOT NULL DEFAULT '{}', correlation_id VARCHAR(80), occurred_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_planning_domain_events_planning_id ON planning_domain_events(planning_id);
