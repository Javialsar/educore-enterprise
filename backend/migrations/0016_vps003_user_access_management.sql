ALTER TABLE users ADD COLUMN IF NOT EXISTS access_expires_at TIMESTAMP NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS job_title VARCHAR(120) NULL;
ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(40) NULL;
CREATE TABLE IF NOT EXISTS user_invitations (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id), email VARCHAR(160) NOT NULL,
 full_name VARCHAR(160) NOT NULL, role VARCHAR(40) NOT NULL, token_hash VARCHAR(64) NOT NULL UNIQUE,
 invited_by_user_id VARCHAR(36) NOT NULL REFERENCES users(id), expires_at TIMESTAMP NOT NULL, accepted_at TIMESTAMP NULL,
 revoked_at TIMESTAMP NULL, created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS ix_user_invitations_institution ON user_invitations(institution_id);
CREATE TABLE IF NOT EXISTS user_campus_assignments (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id), user_id VARCHAR(36) NOT NULL REFERENCES users(id),
 campus_id VARCHAR(36) NOT NULL REFERENCES campuses(id), is_primary BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, CONSTRAINT uq_user_campus_assignment UNIQUE(user_id,campus_id));
