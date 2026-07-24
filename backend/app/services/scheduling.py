from collections import defaultdict
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import (
    TeacherAssignment, AssignmentStatus, TimeBlock, TeacherAvailability, AvailabilityType,
    ScheduleVersion, ScheduledLesson, ClassSection, InstitutionalSubject
)


def generate_schedule(db: Session, version: ScheduleVersion, institution_id: str) -> tuple[int, int]:
    assignments = list(db.scalars(select(TeacherAssignment).where(
        TeacherAssignment.institution_id == institution_id,
        TeacherAssignment.academic_year_id == version.academic_year_id,
        TeacherAssignment.status == AssignmentStatus.active,
    )))
    blocks = list(db.scalars(select(TimeBlock).where(
        TimeBlock.institution_id == institution_id,
        TimeBlock.academic_year_id == version.academic_year_id,
        TimeBlock.is_break == False,
    ).order_by(TimeBlock.weekday, TimeBlock.sequence)))
    unavailable = {(x.teacher_id, x.time_block_id) for x in db.scalars(select(TeacherAvailability).where(
        TeacherAvailability.institution_id == institution_id,
        TeacherAvailability.academic_year_id == version.academic_year_id,
        TeacherAvailability.availability_type == AvailabilityType.unavailable,
    ))}
    used_teacher=set(); used_section=set(); used_space=set(); daily_subject=defaultdict(int)
    created=0; missing=0
    for assignment in assignments:
        section=db.get(ClassSection,assignment.class_section_id); subject=db.get(InstitutionalSubject,assignment.subject_id)
        remaining=assignment.weekly_hours
        for block in blocks:
            if remaining <= 0: break
            if (assignment.teacher_id,block.id) in unavailable: continue
            if (assignment.teacher_id,block.id) in used_teacher or (assignment.class_section_id,block.id) in used_section: continue
            space_id=section.learning_space_id
            if subject and subject.requires_special_space and not space_id: continue
            if space_id and (space_id,block.id) in used_space: continue
            # Distribute same subject across days before repeating it twice a day.
            key=(assignment.class_section_id,assignment.subject_id,block.weekday)
            if daily_subject[key] >= 2: continue
            lesson=ScheduledLesson(
                institution_id=institution_id,schedule_version_id=version.id,
                teacher_assignment_id=assignment.id,teacher_id=assignment.teacher_id,
                class_section_id=assignment.class_section_id,subject_id=assignment.subject_id,
                time_block_id=block.id,learning_space_id=space_id,
            )
            db.add(lesson); used_teacher.add((assignment.teacher_id,block.id)); used_section.add((assignment.class_section_id,block.id))
            if space_id: used_space.add((space_id,block.id))
            daily_subject[key]+=1; remaining-=1; created+=1
        missing += remaining
    version.conflicts_count=missing
    total=max(created+missing,1); version.quality_score=round(created*100/total)
    return created,missing
