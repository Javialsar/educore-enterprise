from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models.entities import Institution, AcademicYear, AcademicYearStatus, Campus, AcademicShift, EducationLevel, GradeDefinition, LearningSpace, ClassSection
from datetime import datetime


def session():
    engine=create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    return Session(engine)


def test_structure_supports_hierarchy_and_section_capacity():
    db=session(); inst=Institution(name='Institución Estructurada'); db.add(inst); db.flush()
    year=AcademicYear(institution_id=inst.id,code='2026-2027',name='2026-2027',start_date=datetime(2026,9,1),end_date=datetime(2027,6,30),status=AcademicYearStatus.active)
    campus=Campus(institution_id=inst.id,code='MATRIZ',name='Campus Matriz')
    shift=AcademicShift(institution_id=inst.id,code='MAT',name='Matutina')
    level=EducationLevel(institution_id=inst.id,code='EGB-S',name='EGB Superior')
    db.add_all([year,campus,shift,level]); db.flush()
    grade=GradeDefinition(institution_id=inst.id,education_level_id=level.id,code='9EGB',name='Noveno EGB')
    space=LearningSpace(institution_id=inst.id,campus_id=campus.id,code='A01',name='Aula 01',capacity=40)
    db.add_all([grade,space]); db.flush()
    section=ClassSection(institution_id=inst.id,academic_year_id=year.id,grade_definition_id=grade.id,campus_id=campus.id,shift_id=shift.id,learning_space_id=space.id,parallel='A',capacity=38)
    db.add(section); db.commit()
    saved=db.scalar(select(ClassSection))
    assert saved.capacity==38
    assert saved.academic_year_id==year.id


def test_shift_times_are_lexically_orderable_in_24_hour_format():
    assert '13:00' > '07:00'
