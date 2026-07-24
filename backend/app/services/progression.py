from io import BytesIO
from sqlalchemy import select
from sqlalchemy.orm import Session
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.models.entities import (
    AcademicProgressionRecord, AssessmentScore, AssessmentActivity, GradebookCategory,
    InstitutionalSubject, SectionEnrollment, Student, ClassAttendanceRecord,
    ClassAttendanceSession, AttendanceStatus, ProgressionDecision, ProgressionPolicy,
)


def _subject_averages(db: Session, institution_id: str, student_id: str, class_section_id: str):
    rows = db.execute(
        select(AssessmentScore, AssessmentActivity, GradebookCategory)
        .join(AssessmentActivity, AssessmentActivity.id == AssessmentScore.assessment_activity_id)
        .join(GradebookCategory, GradebookCategory.id == AssessmentActivity.gradebook_category_id)
        .where(
            AssessmentScore.institution_id == institution_id,
            AssessmentScore.student_id == student_id,
            GradebookCategory.class_section_id == class_section_id,
        )
    )
    grouped = {}
    for score, activity, category in rows:
        normalized = (score.score / activity.maximum_score) * 10 if activity.maximum_score else 0
        grouped.setdefault(category.subject_id, []).append((normalized, activity.weight))
    result = {}
    for subject_id, values in grouped.items():
        total_weight = sum(weight for _, weight in values)
        result[subject_id] = round(sum(value * weight for value, weight in values) / total_weight, 2) if total_weight else 0.0
    return result


def _attendance_rate(db: Session, institution_id: str, student_id: str, class_section_id: str):
    rows = list(db.scalars(
        select(ClassAttendanceRecord)
        .join(ClassAttendanceSession, ClassAttendanceSession.id == ClassAttendanceRecord.session_id)
        .where(
            ClassAttendanceRecord.institution_id == institution_id,
            ClassAttendanceRecord.student_id == student_id,
            ClassAttendanceSession.class_section_id == class_section_id,
        )
    ))
    if not rows:
        return 100
    effective = sum(1 for row in rows if row.status in {AttendanceStatus.present, AttendanceStatus.late, AttendanceStatus.excused})
    return round(effective / len(rows) * 100)


def calculate_progression(db: Session, institution_id: str, user_id: str, academic_year_id: str, class_section_id: str):
    policy = db.scalar(select(ProgressionPolicy).where(
        ProgressionPolicy.institution_id == institution_id,
        ProgressionPolicy.academic_year_id == academic_year_id,
    ))
    if not policy:
        raise ValueError('No existe política de promoción para el año lectivo')
    enrollments = list(db.scalars(select(SectionEnrollment).where(
        SectionEnrollment.institution_id == institution_id,
        SectionEnrollment.academic_year_id == academic_year_id,
        SectionEnrollment.class_section_id == class_section_id,
    )))
    results = []
    for enrollment in enrollments:
        averages = _subject_averages(db, institution_id, enrollment.student_id, class_section_id)
        final_average = round(sum(averages.values()) / len(averages), 2) if averages else 0.0
        failed = sum(1 for avg in averages.values() if avg < policy.passing_score)
        attendance = _attendance_rate(db, institution_id, enrollment.student_id, class_section_id)
        if attendance < policy.minimum_attendance_rate:
            decision = ProgressionDecision.retained
        elif final_average >= policy.passing_score and failed == 0:
            decision = ProgressionDecision.promoted
        elif final_average >= policy.recovery_score and failed <= policy.maximum_failed_subjects:
            decision = ProgressionDecision.recovery
        elif failed <= policy.maximum_failed_subjects:
            decision = ProgressionDecision.supplementary
        else:
            decision = ProgressionDecision.retained
        record = db.scalar(select(AcademicProgressionRecord).where(
            AcademicProgressionRecord.institution_id == institution_id,
            AcademicProgressionRecord.academic_year_id == academic_year_id,
            AcademicProgressionRecord.student_id == enrollment.student_id,
            AcademicProgressionRecord.class_section_id == class_section_id,
        ))
        if not record:
            record = AcademicProgressionRecord(
                institution_id=institution_id, academic_year_id=academic_year_id,
                student_id=enrollment.student_id, class_section_id=class_section_id,
                calculated_by_user_id=user_id,
            )
            db.add(record)
        record.final_average = final_average
        record.attendance_rate = attendance
        record.failed_subjects = failed
        record.decision = decision
        record.status = 'calculated'
        results.append(record)
    db.commit()
    for record in results: db.refresh(record)
    return results


def progression_xlsx(db: Session, institution_id: str, academic_year_id: str, class_section_id: str) -> bytes:
    records = list(db.scalars(select(AcademicProgressionRecord).where(
        AcademicProgressionRecord.institution_id == institution_id,
        AcademicProgressionRecord.academic_year_id == academic_year_id,
        AcademicProgressionRecord.class_section_id == class_section_id,
    )))
    wb=Workbook(); ws=wb.active; ws.title='Promoción'
    ws.append(['Estudiante','Promedio','Asistencia %','Asignaturas reprobadas','Decisión','Estado'])
    for r in records:
        student=db.get(Student,r.student_id)
        ws.append([student.full_name if student else r.student_id,r.final_average,r.attendance_rate,r.failed_subjects,r.decision.value,r.status.value])
    out=BytesIO(); wb.save(out); return out.getvalue()


def progression_pdf(db: Session, institution_id: str, academic_year_id: str, class_section_id: str) -> bytes:
    records = list(db.scalars(select(AcademicProgressionRecord).where(
        AcademicProgressionRecord.institution_id == institution_id,
        AcademicProgressionRecord.academic_year_id == academic_year_id,
        AcademicProgressionRecord.class_section_id == class_section_id,
    )))
    out=BytesIO(); doc=SimpleDocTemplate(out,pagesize=landscape(A4),leftMargin=24,rightMargin=24,topMargin=24,bottomMargin=24)
    styles=getSampleStyleSheet(); story=[Paragraph('ACTA DE PROMOCIÓN ACADÉMICA',styles['Title']),Spacer(1,12)]
    data=[['Estudiante','Promedio','Asistencia','Reprobadas','Decisión','Estado']]
    for r in records:
        student=db.get(Student,r.student_id)
        data.append([student.full_name if student else r.student_id,r.final_average,f'{r.attendance_rate}%',r.failed_subjects,r.decision.value,r.status.value])
    table=Table(data,repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1f4e78')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),0.5,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('ALIGN',(1,1),(-1,-1),'CENTER')]))
    story.append(table); doc.build(story); return out.getvalue()
