from datetime import datetime
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models.entities import (
    Institution, User, UserRole, AcademicYear, AcademicYearStatus, Teacher, Campus,
    AcademicShift, EducationLevel, GradeDefinition, LearningSpace, ClassSection,
    InstitutionalSubject, TeacherAssignment, TimeBlock, ScheduleVersion, ScheduleStatus,
    ScheduledLesson, TeacherAvailability, AvailabilityType,
)
from app.services.scheduling import generate_schedule


def session():
    engine=create_engine('sqlite:///:memory:'); Base.metadata.create_all(engine); return Session(engine)


def seed(db):
    inst=Institution(name='UEA Scheduling'); db.add(inst); db.flush()
    user=User(institution_id=inst.id,full_name='Admin',email='schedule@uea.edu',password_hash='x',role=UserRole.admin)
    year=AcademicYear(institution_id=inst.id,code='2026',name='2026',start_date=datetime(2026,9,1),end_date=datetime(2027,6,30),status=AcademicYearStatus.active)
    teacher=Teacher(institution_id=inst.id,full_name='Docente',email='teacher.schedule@uea.edu')
    campus=Campus(institution_id=inst.id,code='M',name='Matriz'); shift=AcademicShift(institution_id=inst.id,code='MAT',name='Matutina')
    level=EducationLevel(institution_id=inst.id,code='EGB',name='EGB'); db.add_all([user,year,teacher,campus,shift,level]); db.flush()
    grade=GradeDefinition(institution_id=inst.id,education_level_id=level.id,code='9',name='Noveno'); space=LearningSpace(institution_id=inst.id,campus_id=campus.id,code='A1',name='Aula 1',capacity=40)
    db.add_all([grade,space]); db.flush()
    section=ClassSection(institution_id=inst.id,academic_year_id=year.id,grade_definition_id=grade.id,campus_id=campus.id,shift_id=shift.id,learning_space_id=space.id,parallel='A',capacity=40)
    subject=InstitutionalSubject(institution_id=inst.id,code='MAT',name='Matemática',weekly_hours_default=2)
    db.add_all([section,subject]); db.flush()
    assignment=TeacherAssignment(institution_id=inst.id,academic_year_id=year.id,teacher_id=teacher.id,class_section_id=section.id,subject_id=subject.id,weekly_hours=2)
    blocks=[TimeBlock(institution_id=inst.id,academic_year_id=year.id,shift_id=shift.id,weekday=d,sequence=1,start_time='07:00',end_time='07:40',label='1') for d in (1,2)]
    db.add_all([assignment,*blocks]); db.flush()
    return inst,user,year,teacher,blocks


def test_generator_assigns_required_hours_without_conflicts():
    db=session(); inst,user,year,teacher,blocks=seed(db)
    version=ScheduleVersion(institution_id=inst.id,academic_year_id=year.id,name='Horario',version_number=1,status=ScheduleStatus.generated,created_by_user_id=user.id)
    db.add(version); db.flush(); created,missing=generate_schedule(db,version,inst.id); db.commit()
    assert created==2 and missing==0
    lessons=list(db.scalars(select(ScheduledLesson)))
    assert len(lessons)==2 and len({x.time_block_id for x in lessons})==2


def test_unavailable_block_is_respected():
    db=session(); inst,user,year,teacher,blocks=seed(db)
    db.add(TeacherAvailability(institution_id=inst.id,academic_year_id=year.id,teacher_id=teacher.id,time_block_id=blocks[0].id,availability_type=AvailabilityType.unavailable))
    version=ScheduleVersion(institution_id=inst.id,academic_year_id=year.id,name='Horario',version_number=1,status=ScheduleStatus.generated,created_by_user_id=user.id)
    db.add(version); db.flush(); created,missing=generate_schedule(db,version,inst.id); db.commit()
    assert created==1 and missing==1
