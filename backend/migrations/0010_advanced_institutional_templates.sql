CREATE TABLE IF NOT EXISTS institutional_planning_templates (
    id VARCHAR(36) PRIMARY KEY,
    institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
    name VARCHAR(180) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    docx_content BYTEA NOT NULL,
    logo_filename VARCHAR(255),
    logo_content BYTEA,
    field_mapping_json TEXT NOT NULL DEFAULT '{}',
    signature_config_json TEXT NOT NULL DEFAULT '[]',
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    created_by_user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_institutional_template_name UNIQUE (institution_id, name)
);
CREATE INDEX IF NOT EXISTS ix_institutional_template_institution ON institutional_planning_templates(institution_id);
CREATE INDEX IF NOT EXISTS ix_institutional_template_active ON institutional_planning_templates(institution_id, is_active);
