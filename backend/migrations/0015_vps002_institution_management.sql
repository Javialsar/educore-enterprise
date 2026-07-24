-- EduCore AI 2.2 - VPS-002 Enterprise Institution Management
ALTER TABLE institutions ADD COLUMN organization_id VARCHAR(36) NULL REFERENCES kernel_organizations(id);
ALTER TABLE institutions ADD COLUMN code VARCHAR(60) NULL;
ALTER TABLE institutions ADD COLUMN legal_name VARCHAR(180) NULL;
ALTER TABLE institutions ADD COLUMN tax_identifier VARCHAR(80) NULL;
ALTER TABLE institutions ADD COLUMN province VARCHAR(100) NULL;
ALTER TABLE institutions ADD COLUMN city VARCHAR(100) NULL;
ALTER TABLE institutions ADD COLUMN address TEXT NULL;
ALTER TABLE institutions ADD COLUMN phone VARCHAR(40) NULL;
ALTER TABLE institutions ADD COLUMN email VARCHAR(160) NULL;
ALTER TABLE institutions ADD COLUMN website VARCHAR(180) NULL;
ALTER TABLE institutions ADD COLUMN logo_url TEXT NULL;
ALTER TABLE institutions ADD COLUMN timezone VARCHAR(80) NOT NULL DEFAULT 'America/Guayaquil';
ALTER TABLE institutions ADD COLUMN language VARCHAR(20) NOT NULL DEFAULT 'es';
ALTER TABLE institutions ADD COLUMN country_pack VARCHAR(80) NOT NULL DEFAULT 'EC';
ALTER TABLE institutions ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active';
ALTER TABLE institutions ADD COLUMN updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;
CREATE INDEX ix_institutions_organization_id ON institutions(organization_id);
CREATE INDEX ix_institutions_status ON institutions(status);
CREATE INDEX ix_institutions_code ON institutions(code);

CREATE TABLE institution_contacts (
 id VARCHAR(36) PRIMARY KEY,
 institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
 full_name VARCHAR(160) NOT NULL,
 position VARCHAR(120) NOT NULL DEFAULT 'Responsable institucional',
 email VARCHAR(160) NULL,
 phone VARCHAR(40) NULL,
 is_primary BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX ix_institution_contacts_institution_id ON institution_contacts(institution_id);
