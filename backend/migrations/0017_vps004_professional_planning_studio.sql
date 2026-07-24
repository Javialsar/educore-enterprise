CREATE TABLE IF NOT EXISTS planning_workspaces (
  id VARCHAR(36) PRIMARY KEY,
  institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
  planning_id VARCHAR(36) NOT NULL REFERENCES plannings(id),
  owner_user_id VARCHAR(36) NOT NULL REFERENCES users(id),
  active_section VARCHAR(60) NOT NULL DEFAULT 'general',
  layout_json TEXT NOT NULL DEFAULT '{}',
  autosave_sequence INTEGER NOT NULL DEFAULT 0,
  last_autosaved_at TIMESTAMP NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT uq_planning_workspace_planning UNIQUE (planning_id)
);
CREATE INDEX IF NOT EXISTS ix_planning_workspaces_institution_id ON planning_workspaces(institution_id);
CREATE INDEX IF NOT EXISTS ix_planning_workspaces_planning_id ON planning_workspaces(planning_id);

CREATE TABLE IF NOT EXISTS planning_recommendations (
  id VARCHAR(36) PRIMARY KEY,
  institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
  planning_id VARCHAR(36) NOT NULL REFERENCES plannings(id),
  section VARCHAR(60) NOT NULL,
  agent_code VARCHAR(40) NOT NULL DEFAULT 'EA-002',
  title VARCHAR(180) NOT NULL,
  suggestion TEXT NOT NULL,
  proposed_value TEXT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'pending',
  created_by_user_id VARCHAR(36) NOT NULL REFERENCES users(id),
  resolved_by_user_id VARCHAR(36) NULL REFERENCES users(id),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  resolved_at TIMESTAMP NULL
);
CREATE INDEX IF NOT EXISTS ix_planning_recommendations_institution_id ON planning_recommendations(institution_id);
CREATE INDEX IF NOT EXISTS ix_planning_recommendations_planning_id ON planning_recommendations(planning_id);
CREATE INDEX IF NOT EXISTS ix_planning_recommendations_status ON planning_recommendations(status);

CREATE TABLE IF NOT EXISTS planning_timeline_events (
  id VARCHAR(36) PRIMARY KEY,
  institution_id VARCHAR(36) NOT NULL REFERENCES institutions(id),
  planning_id VARCHAR(36) NOT NULL REFERENCES plannings(id),
  user_id VARCHAR(36) NOT NULL REFERENCES users(id),
  event_type VARCHAR(80) NOT NULL,
  section VARCHAR(60) NULL,
  description TEXT NOT NULL,
  metadata_json TEXT NOT NULL DEFAULT '{}',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_planning_timeline_events_institution_id ON planning_timeline_events(institution_id);
CREATE INDEX IF NOT EXISTS ix_planning_timeline_events_planning_id ON planning_timeline_events(planning_id);
CREATE INDEX IF NOT EXISTS ix_planning_timeline_events_event_type ON planning_timeline_events(event_type);
