-- PE-002 Planning Lifecycle & State Machine
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS lifecycle_version INTEGER NOT NULL DEFAULT 0;
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS locked_at TIMESTAMP NULL;
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS locked_by_user_id VARCHAR(36) NULL REFERENCES users(id);
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS submitted_at TIMESTAMP NULL;
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS approved_at TIMESTAMP NULL;
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS published_at TIMESTAMP NULL;
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS archived_at TIMESTAMP NULL;
ALTER TABLE plannings ADD COLUMN IF NOT EXISTS archived_from_status VARCHAR(30) NULL;
ALTER TABLE planning_transitions ADD COLUMN IF NOT EXISTS action_code VARCHAR(40) NULL;
ALTER TABLE planning_transitions ADD COLUMN IF NOT EXISTS lifecycle_version INTEGER NOT NULL DEFAULT 0;
CREATE INDEX IF NOT EXISTS ix_plannings_locked_by_user_id ON plannings(locked_by_user_id);
CREATE INDEX IF NOT EXISTS ix_planning_transitions_action_code ON planning_transitions(action_code);
