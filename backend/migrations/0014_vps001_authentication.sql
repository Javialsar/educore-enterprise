CREATE TABLE IF NOT EXISTS kernel_password_reset_tokens (
 id VARCHAR(36) PRIMARY KEY,
 institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
 user_id VARCHAR(36) NOT NULL REFERENCES users(id),
 token_hash VARCHAR(128) NOT NULL UNIQUE,
 expires_at TIMESTAMP NOT NULL,
 used_at TIMESTAMP NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_password_reset_user ON kernel_password_reset_tokens(user_id);
