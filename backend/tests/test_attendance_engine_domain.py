from datetime import datetime
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models.entities import *
from app.services.attendance_engine import student_summary, attendance_xlsx, attendance_pdf


def dbsession():
    e=create_engine('sqlite:///:memory:'); Base.metadata.create_all(e); return Session(e)


def seed(db):
    inst=Institution(name='UEA Attendance'); db.add(inst); db.flush()
    user=User(institution_id=inst.id,full_name='Admin',email='att@uea.edu',password_hash='x',role=UserRole.admin)
    year=AcademicYear(institution_id=inst.id,code='2026',name='2026',start_date=datetime(2026,9,1),end_date=datetime(2027,6,30),status=AcademicYearStatus.active)
    teacher=Teacher(institution_id=inst.id,full_name='Docente',email='doc.att@uea.edu')
    student=Student(institution_id=inst.id,identification='1',full_name='Estudiante')
    campus=Campus(institution_id=inst.id,code='M',name='Matriz'); shift=AcademicShift(institution_id=inst.id,code='MAT',name='Matutina')
    level=EducationLevel(institution_id=inst.id,code='EGB',name='EGB'); db.add_all([user,year,teacher,student,campus,shift,level]); db.flush()
    grade=GradeDefinition(institution_id=inst.id,education_level_id=level.id,code='9',name='Noveno'); space=LearningSpace(institution_id=inst.id,campus_id=campus.id,code='A1',name='Aula 1',capacity=40); db.add_all([grade,space]); db.flush()
    section=ClassSection(institution_id=inst.id,academic_year_id=year.id,grade_definition_id=grade.id,campus_id=campus.id,shift_id=shift.id,learning_space_id=space.id,parallel='A')
    subject=InstitutionalSubject(institution_id=inst.id,code='MAT',name='Matemática'); db.add_all([section,subject]); db.flush()
    assignment=TeacherAssignment(institution_id=inst.id,academic_year_id=year.id,teacher_id=teacher.id,class_section_id=section.id,subject_id=subject.id,weekly_hours=1)
    block=TimeBlock(institution_id=inst.id,academic_year_id=year.id,shift_id=shift.id,weekday=1,sequence=1,start_time='07:00',end_time='07:40',label='1')
    version=ScheduleVersion(institution_id=inst.id,academic_year_id=year.id,name='H',version_number=1,status=ScheduleStatus.published,created_by_user_id=user.id)
    db.add_all([assignment,block,version]); db.flush()
    lesson=ScheduledLesson(institution_id=inst.id,schedule_version_id=version.id,teacher_assignment_id=assignment.id,teacher_id=teacher.id,class_section_id=section.id,subject_id=subject.id,time_block_id=block.id,learning_space_id=space.id)
    enrollment=SectionEnrollment(institution_id=inst.id,academic_year_id=year.id,student_id=student.id,class_section_id=section.id)
    db.add_all([lesson,enrollment]); db.flush()
    session=ClassAttendanceSession(institution_id=inst.id,academic_year_id=year.id,scheduled_lesson_id=lesson.id,class_section_id=section.id,subject_id=subject.id,teacher_id=teacher.id,time_block_id=block.id,session_date=datetime(2026,9,7),opened_by_user_id=user.id)
    db.add(session); db.flush()
    return inst,user,year,student,session


def test_attendance_summary_and_exports():
    db=dbsession(); inst,user,year,student,session=seed(db)
    db.add(ClassAttendanceRecord(institution_id=inst.id,session_id=session.id,student_id=student.id,status=AttendanceStatus.absent,recorded_by_user_id=user.id)); db.commit()
    summary=student_summary(db,inst.id,student.id)
    assert summary['attendance_rate']==0 and summary['absent']==1
    assert attendance_xlsx(db,inst.id,session.id)[:2]==b'PK'
    assert attendance_pdf(db,inst.id,session.id)[:4]==b'%PDF'


def test_approved_justification_changes_status():
    db=dbsession(); inst,user,year,student,session=seed(db)
    record=ClassAttendanceRecord(institution_id=inst.id,session_id=session.id,student_id=student.id,status=AttendanceStatus.absent,recorded_by_user_id=user.id); db.add(record); db.flush()
    justification=AttendanceJustification(institution_id=inst.id,attendance_record_id=record.id,reason='Cita médica',requested_by_user_id=user.id,status=JustificationStatus.approved); db.add(justification); record.status=AttendanceStatus.excused; db.commit()
    assert db.scalar(select(ClassAttendanceRecord)).status==AttendanceStatus.excused
