# Gradebook & Assessment Engine Domain

## Purpose
Manage institutional grading scales, weighted categories, assessment activities, student scores, recovery attempts, averages, alerts and official reports.

## Aggregate boundaries
- `GradebookCategory` defines the assessment structure for one academic year, stage, class section and subject.
- `AssessmentActivity` belongs to one category and one teacher assignment.
- `AssessmentScore` is unique per activity and student.
- `PerformanceAlert` captures unresolved low-performance risk.

## Invariants
1. Category weights cannot exceed 100% for the same scope.
2. Activity scale cannot exceed the category scale.
3. Only enrolled students can receive scores.
4. Scores cannot exceed the activity maximum.
5. Publishing requires at least one enrolled student.
6. A score is unique per student and activity.
7. All records are tenant-scoped by `institution_id`.

## Integrations
- Academic Core: year and stage.
- Academic Structure: class section.
- Teacher Workload: teacher assignment and subject.
- Planning/Curriculum: optional traceability to planning and curriculum item.
- Attendance: future combined student-risk model.
