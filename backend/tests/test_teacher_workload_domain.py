from datetime import datetime
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models.entities import Institution, AcademicYear, AcademicYearStatus, Teacher, Campus, AcademicShift, EducationLevel, GradeDefinition, ClassSection, InstitutionalSubject, WorkloadPolicy, TeacherAssignment, TeacherDuty, WorkloadType

def session():
    engine=create_engine('sqlite:///:memory:'); Base.metadata.create_all(engine); return Session(engine)

def seed(db):
    inst=Institution(name='UEA Workload'); db.add(inst); db.flush()
    year=AcademicYear(institution_id=inst.id,code='2026',name='2026',start_date=datetime(2026,9,1),end_date=datetime(2027,6,30),status=AcademicYearStatus.active)
    teacher=Teacher(institution_id=inst.id,full_name='Docente Uno',email='uno@uea.edu',specialty='Matemática')
    campus=Campus(institution_id=inst.id,code='M',name='Matriz'); shift=AcademicShift(institution_id=inst.id,code='MAT',name='Matutina'); level=EducationLevel(institution_id=inst.id,code='EGBS',name='EGB Superior')
    db.add_all([year,teacher,campus,shift,level]); db.flush(); grade=GradeDefinition(institution_id=inst.id,education_level_id=level.id,code='9',name='Noveno'); db.add(grade); db.flush(); section=ClassSection(institution_id=inst.id,academic_year_id=year.id,grade_definition_id=grade.id,campus_id=campus.id,shift_id=shift.id,parallel='A',capacity=40); subject=InstitutionalSubject(institution_id=inst.id,code='MAT',name='Matemática',weekly_hours_default=6); policy=WorkloadPolicy(institution_id=inst.id,academic_year_id=year.id,max_weekly_hours=40,max_teaching_hours=30); db.add_all([section,subject,policy]); db.flush(); return inst,year,teacher,section,subject

def test_assignment_and_non_teaching_duty_are_separate():
    db=session(); inst,year,teacher,section,subject=seed(db)
    db.add(TeacherAssignment(institution_id=inst.id,academic_year_id=year.id,teacher_id=teacher.id,class_section_id=section.id,subject_id=subject.id,weekly_hours=6)); db.add(TeacherDuty(institution_id=inst.id,academic_year_id=year.id,teacher_id=teacher.id,duty_type=WorkloadType.tutoring,name='Tutoría 9A',weekly_hours=2)); db.commit()
    assert db.scalar(select(TeacherAssignment)).weekly_hours==6
    assert db.scalar(select(TeacherDuty)).weekly_hours==2

def test_policy_keeps_teaching_limit_below_total_limit():
    db=session(); *_,=seed(db); policy=db.scalar(select(WorkloadPolicy)); assert policy.max_teaching_hours <= policy.max_weekly_hours
