CREATE TABLE progression_policies (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, academic_year_id VARCHAR(36) NOT NULL,
 passing_score FLOAT NOT NULL DEFAULT 7, recovery_score FLOAT NOT NULL DEFAULT 4,
 minimum_attendance_rate INTEGER NOT NULL DEFAULT 80, maximum_failed_subjects INTEGER NOT NULL DEFAULT 2,
 country_pack VARCHAR(80) NOT NULL DEFAULT 'EC-BASE', created_at TIMESTAMP NOT NULL,
 CONSTRAINT uq_progression_policy_year UNIQUE (institution_id, academic_year_id)
);
CREATE TABLE academic_progression_records (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, academic_year_id VARCHAR(36) NOT NULL,
 student_id VARCHAR(36) NOT NULL, class_section_id VARCHAR(36) NOT NULL, final_average FLOAT NOT NULL DEFAULT 0,
 attendance_rate INTEGER NOT NULL DEFAULT 100, failed_subjects INTEGER NOT NULL DEFAULT 0,
 decision VARCHAR(30) NOT NULL, status VARCHAR(30) NOT NULL, observations TEXT,
 calculated_by_user_id VARCHAR(36) NOT NULL, calculated_at TIMESTAMP NOT NULL,
 approved_by_user_id VARCHAR(36), approved_at TIMESTAMP,
 CONSTRAINT uq_progression_record UNIQUE (institution_id, academic_year_id, student_id, class_section_id)
);
CREATE TABLE academic_history_entries (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, student_id VARCHAR(36) NOT NULL,
 academic_year_id VARCHAR(36) NOT NULL, class_section_id VARCHAR(36) NOT NULL,
 event_type VARCHAR(80) NOT NULL, description TEXT NOT NULL, final_average FLOAT NOT NULL,
 attendance_rate INTEGER NOT NULL, decision VARCHAR(30) NOT NULL, created_at TIMESTAMP NOT NULL
);
CREATE INDEX ix_progression_student ON academic_progression_records(student_id);
CREATE INDEX ix_history_student ON academic_history_entries(student_id);
