CREATE TABLE gradebook_categories (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, academic_year_id VARCHAR(36) NOT NULL,
 academic_stage_id VARCHAR(36), class_section_id VARCHAR(36) NOT NULL, subject_id VARCHAR(36) NOT NULL,
 name VARCHAR(120) NOT NULL, weight FLOAT NOT NULL CHECK(weight > 0 AND weight <= 100),
 maximum_score FLOAT NOT NULL CHECK(maximum_score > 0), created_at TIMESTAMP NOT NULL,
 CONSTRAINT uq_gradebook_category UNIQUE(institution_id,academic_year_id,academic_stage_id,class_section_id,subject_id,name)
);
CREATE TABLE assessment_activities (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, gradebook_category_id VARCHAR(36) NOT NULL,
 teacher_assignment_id VARCHAR(36) NOT NULL, planning_id VARCHAR(36), curriculum_item_id VARCHAR(36), name VARCHAR(180) NOT NULL,
 description TEXT, activity_date TIMESTAMP NOT NULL, maximum_score FLOAT NOT NULL CHECK(maximum_score > 0),
 weight FLOAT NOT NULL CHECK(weight > 0), status VARCHAR(30) NOT NULL, created_by_user_id VARCHAR(36) NOT NULL, created_at TIMESTAMP NOT NULL,
 CONSTRAINT uq_assessment_activity UNIQUE(institution_id,gradebook_category_id,name)
);
CREATE TABLE assessment_scores (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, assessment_activity_id VARCHAR(36) NOT NULL,
 student_id VARCHAR(36) NOT NULL, score FLOAT NOT NULL CHECK(score >= 0), observation TEXT, is_recovery BOOLEAN NOT NULL,
 recorded_by_user_id VARCHAR(36) NOT NULL, recorded_at TIMESTAMP NOT NULL,
 CONSTRAINT uq_assessment_score UNIQUE(assessment_activity_id,student_id)
);
CREATE TABLE performance_alerts (
 id VARCHAR(36) PRIMARY KEY, institution_id VARCHAR(36) NOT NULL, academic_year_id VARCHAR(36) NOT NULL,
 student_id VARCHAR(36) NOT NULL, class_section_id VARCHAR(36) NOT NULL, subject_id VARCHAR(36) NOT NULL,
 alert_type VARCHAR(60) NOT NULL, severity VARCHAR(30) NOT NULL, average_score FLOAT NOT NULL, message TEXT NOT NULL,
 is_resolved BOOLEAN NOT NULL, created_at TIMESTAMP NOT NULL,
 CONSTRAINT uq_performance_alert UNIQUE(institution_id,academic_year_id,student_id,class_section_id,subject_id,alert_type)
);
