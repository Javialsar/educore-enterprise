from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models.entities import *
from app.services.gradebook import student_grade_summary, gradebook_xlsx, gradebook_pdf


def setup_db():
    e=create_engine('sqlite:///:memory:'); Base.metadata.create_all(e); db=Session(e)
    inst=Institution(name='UEA Gradebook'); db.add(inst); db.flush()
    user=User(institution_id=inst.id,full_name='Admin',email='grade@uea.edu',password_hash='x',role=UserRole.admin)
    year=AcademicYear(institution_id=inst.id,code='2026',name='2026',start_date=datetime(2026,9,1),end_date=datetime(2027,6,30),status=AcademicYearStatus.active)
    teacher=Teacher(institution_id=inst.id,full_name='Docente',email='grade.teacher@uea.edu')
    student=Student(institution_id=inst.id,identification='1',full_name='Estudiante')
    campus=Campus(institution_id=inst.id,code='M',name='Matriz'); shift=AcademicShift(institution_id=inst.id,code='MAT',name='Matutina')
    level=EducationLevel(institution_id=inst.id,code='EGB',name='EGB'); db.add_all([user,year,teacher,student,campus,shift,level]); db.flush()
    grade=GradeDefinition(institution_id=inst.id,education_level_id=level.id,code='9',name='Noveno'); db.add(grade); db.flush()
    section=ClassSection(institution_id=inst.id,academic_year_id=year.id,grade_definition_id=grade.id,campus_id=campus.id,shift_id=shift.id,parallel='A')
    subject=InstitutionalSubject(institution_id=inst.id,code='MAT',name='Matemática'); db.add_all([section,subject]); db.flush()
    assignment=TeacherAssignment(institution_id=inst.id,academic_year_id=year.id,teacher_id=teacher.id,class_section_id=section.id,subject_id=subject.id,weekly_hours=4)
    enrollment=SectionEnrollment(institution_id=inst.id,academic_year_id=year.id,student_id=student.id,class_section_id=section.id)
    db.add_all([assignment,enrollment]); db.flush()
    category=GradebookCategory(institution_id=inst.id,academic_year_id=year.id,class_section_id=section.id,subject_id=subject.id,name='Formativa',weight=100,maximum_score=10)
    db.add(category); db.flush()
    activity=AssessmentActivity(institution_id=inst.id,gradebook_category_id=category.id,teacher_assignment_id=assignment.id,name='Prueba',activity_date=datetime(2026,10,1),maximum_score=10,weight=1,status=AssessmentStatus.published,created_by_user_id=user.id)
    db.add(activity); db.flush()
    return db,inst,user,year,student,section,subject,activity


def test_weighted_summary_and_exports():
    db,inst,user,year,student,section,subject,activity=setup_db()
    db.add(AssessmentScore(institution_id=inst.id,assessment_activity_id=activity.id,student_id=student.id,score=8,recorded_by_user_id=user.id)); db.commit()
    summary=student_grade_summary(db,inst.id,student.id,section.id,subject.id)
    assert summary['normalized_average']==8 and summary['status']=='aprobado'
    assert gradebook_xlsx(db,inst.id,section.id,subject.id)[:2]==b'PK'
    assert gradebook_pdf(db,inst.id,section.id,subject.id)[:4]==b'%PDF'


def test_recovery_score_replaces_previous_value():
    db,inst,user,year,student,section,subject,activity=setup_db()
    score=AssessmentScore(institution_id=inst.id,assessment_activity_id=activity.id,student_id=student.id,score=4,recorded_by_user_id=user.id)
    db.add(score); db.commit(); score.score=7;score.is_recovery=True;db.commit()
    assert student_grade_summary(db,inst.id,student.id,section.id,subject.id)['normalized_average']==7
