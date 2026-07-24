-- EduCore AI 0.7 ACD reference migration (PostgreSQL)
-- Production deployments should execute this through Alembic after schema review.
CREATE TABLE IF NOT EXISTS academic_years (
  id varchar(36) PRIMARY KEY,
  institution_id varchar(36) NOT NULL REFERENCES institutions(id),
  code varchar(40) NOT NULL,
  name varchar(120) NOT NULL,
  start_date timestamp NOT NULL,
  end_date timestamp NOT NULL,
  country_pack varchar(80) NOT NULL DEFAULT 'EC-PUBLIC-2026',
  status varchar(20) NOT NULL DEFAULT 'draft',
  instructional_days_target integer NOT NULL DEFAULT 200,
  created_at timestamp NOT NULL,
  updated_at timestamp NOT NULL,
  CONSTRAINT uq_academic_year_code UNIQUE(institution_id, code),
  CONSTRAINT ck_academic_year_dates CHECK(end_date > start_date)
);
CREATE INDEX IF NOT EXISTS ix_academic_years_institution ON academic_years(institution_id);
CREATE INDEX IF NOT EXISTS ix_academic_years_status ON academic_years(institution_id, status);

CREATE TABLE IF NOT EXISTS academic_stages (
  id varchar(36) PRIMARY KEY,
  institution_id varchar(36) NOT NULL REFERENCES institutions(id),
  academic_year_id varchar(36) NOT NULL REFERENCES academic_years(id),
  parent_stage_id varchar(36) REFERENCES academic_stages(id),
  stage_type varchar(20) NOT NULL,
  name varchar(120) NOT NULL,
  sequence integer NOT NULL,
  start_date timestamp NOT NULL,
  end_date timestamp NOT NULL,
  weight integer NOT NULL DEFAULT 100,
  is_closed boolean NOT NULL DEFAULT false,
  created_at timestamp NOT NULL,
  CONSTRAINT uq_academic_stage_sequence UNIQUE(academic_year_id, stage_type, sequence),
  CONSTRAINT ck_academic_stage_dates CHECK(end_date > start_date),
  CONSTRAINT ck_academic_stage_weight CHECK(weight BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS academic_weeks (
  id varchar(36) PRIMARY KEY,
  institution_id varchar(36) NOT NULL REFERENCES institutions(id),
  academic_year_id varchar(36) NOT NULL REFERENCES academic_years(id),
  stage_id varchar(36) REFERENCES academic_stages(id),
  number integer NOT NULL,
  start_date timestamp NOT NULL,
  end_date timestamp NOT NULL,
  instructional_days integer NOT NULL DEFAULT 5,
  label varchar(120) NOT NULL,
  created_at timestamp NOT NULL,
  CONSTRAINT uq_academic_week_number UNIQUE(academic_year_id, number),
  CONSTRAINT ck_academic_week_days CHECK(instructional_days BETWEEN 0 AND 7)
);

CREATE TABLE IF NOT EXISTS academic_calendar_events (
  id varchar(36) PRIMARY KEY,
  institution_id varchar(36) NOT NULL REFERENCES institutions(id),
  academic_year_id varchar(36) NOT NULL REFERENCES academic_years(id),
  title varchar(180) NOT NULL,
  event_type varchar(50) NOT NULL,
  start_at timestamp NOT NULL,
  end_at timestamp NOT NULL,
  is_instructional boolean NOT NULL DEFAULT false,
  source varchar(120) NOT NULL,
  notes text,
  created_at timestamp NOT NULL,
  CONSTRAINT ck_calendar_event_dates CHECK(end_at >= start_at)
);

CREATE TABLE IF NOT EXISTS academic_domain_events (
  id varchar(36) PRIMARY KEY,
  institution_id varchar(36) NOT NULL REFERENCES institutions(id),
  aggregate_type varchar(80) NOT NULL,
  aggregate_id varchar(36) NOT NULL,
  event_name varchar(120) NOT NULL,
  payload text NOT NULL DEFAULT '{}',
  actor_user_id varchar(36) NOT NULL REFERENCES users(id),
  occurred_at timestamp NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_academic_domain_events_aggregate ON academic_domain_events(aggregate_type, aggregate_id);
