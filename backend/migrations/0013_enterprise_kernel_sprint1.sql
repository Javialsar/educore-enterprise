CREATE TABLE IF NOT EXISTS kernel_organizations (
  id VARCHAR(36) PRIMARY KEY,
  legal_name VARCHAR(180) NOT NULL,
  commercial_name VARCHAR(180) NOT NULL,
  tax_identifier VARCHAR(80) UNIQUE,
  country VARCHAR(80) NOT NULL DEFAULT 'Ecuador',
  timezone VARCHAR(80) NOT NULL DEFAULT 'America/Guayaquil',
  status VARCHAR(20) NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL
);
CREATE TABLE IF NOT EXISTS kernel_user_sessions (
  id VARCHAR(36) PRIMARY KEY,
  institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
  user_id VARCHAR(36) NOT NULL REFERENCES users(id),
  token_fingerprint VARCHAR(128) NOT NULL UNIQUE,
  device VARCHAR(180), ip_address VARCHAR(64), status VARCHAR(20) NOT NULL DEFAULT 'active',
  created_at TIMESTAMP NOT NULL, expires_at TIMESTAMP NOT NULL, revoked_at TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_kernel_sessions_tenant_user ON kernel_user_sessions(institution_id,user_id,status);
CREATE TABLE IF NOT EXISTS kernel_configuration_entries (
  id VARCHAR(36) PRIMARY KEY,
  institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
  scope VARCHAR(40) NOT NULL, scope_id VARCHAR(80) NOT NULL, key VARCHAR(160) NOT NULL,
  value_json TEXT NOT NULL, is_secret BOOLEAN NOT NULL DEFAULT FALSE, version INTEGER NOT NULL DEFAULT 1,
  updated_by_user_id VARCHAR(36) NOT NULL REFERENCES users(id),
  created_at TIMESTAMP NOT NULL, updated_at TIMESTAMP NOT NULL,
  CONSTRAINT uq_kernel_configuration_scope_key UNIQUE(institution_id,scope,scope_id,key)
);
CREATE INDEX IF NOT EXISTS ix_kernel_configuration_lookup ON kernel_configuration_entries(institution_id,scope,key);
CREATE TABLE IF NOT EXISTS kernel_audit_entries (
  id VARCHAR(36) PRIMARY KEY,
  institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
  user_id VARCHAR(36) REFERENCES users(id), module VARCHAR(100) NOT NULL,
  entity_type VARCHAR(100) NOT NULL, entity_id VARCHAR(80), action VARCHAR(80) NOT NULL,
  before_json TEXT, after_json TEXT, correlation_id VARCHAR(80), ip_address VARCHAR(64), created_at TIMESTAMP NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_kernel_audit_tenant_time ON kernel_audit_entries(institution_id,created_at);
CREATE INDEX IF NOT EXISTS ix_kernel_audit_entity ON kernel_audit_entries(entity_type,entity_id);
