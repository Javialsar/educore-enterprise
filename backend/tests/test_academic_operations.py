from datetime import datetime
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models.entities import (
    AcademicPeriod, AcademicPeriodStatus, AttendanceRecord, AttendanceStatus,
    CourseGroup, Enrollment, EnrollmentStatus, Institution, Student,
)


def session():
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    return Session(engine)


def test_academic_entities_support_period_course_and_enrollment():
    db = session()
    institution = Institution(name='Institución Académica')
    db.add(institution); db.flush()
    period = AcademicPeriod(
        institution_id=institution.id,
        name='2026-2027',
        start_date=datetime(2026, 9, 1),
        end_date=datetime(2027, 6, 30),
        status=AcademicPeriodStatus.active,
    )
    db.add(period); db.flush()
    course = CourseGroup(institution_id=institution.id, academic_period_id=period.id, grade='Noveno EGB', parallel='A')
    student = Student(institution_id=institution.id, identification='1100000001', full_name='Estudiante Piloto')
    db.add_all([course, student]); db.flush()
    db.add(Enrollment(institution_id=institution.id, student_id=student.id, course_group_id=course.id, status=EnrollmentStatus.active))
    db.commit()
    assert db.scalar(select(Enrollment)).student_id == student.id


def test_attendance_status_values_are_stable():
    assert AttendanceStatus.present.value == 'present'
    assert AttendanceStatus.absent.value == 'absent'
    assert AttendanceStatus.late.value == 'late'
    assert AttendanceStatus.excused.value == 'excused'


def test_student_support_profile_is_preserved():
    db = session()
    institution = Institution(name='Institución Inclusiva')
    db.add(institution); db.flush()
    student = Student(
        institution_id=institution.id,
        identification='1100000002',
        full_name='Estudiante con adaptación',
        has_educational_support_needs=True,
        adaptation_grade='Grado 3',
    )
    db.add(student); db.commit(); db.refresh(student)
    assert student.has_educational_support_needs is True
    assert student.adaptation_grade == 'Grado 3'
