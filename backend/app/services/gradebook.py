from io import BytesIO
from sqlalchemy import select
from sqlalchemy.orm import Session
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.models.entities import AssessmentActivity, AssessmentScore, GradebookCategory, Student


def student_grade_summary(db: Session, institution_id: str, student_id: str, class_section_id: str | None = None, subject_id: str | None = None):
    stmt = select(AssessmentScore, AssessmentActivity).join(AssessmentActivity, AssessmentActivity.id == AssessmentScore.assessment_activity_id).where(
        AssessmentScore.institution_id == institution_id,
        AssessmentScore.student_id == student_id,
    )
    if class_section_id or subject_id:
        stmt = stmt.join(GradebookCategory, GradebookCategory.id == AssessmentActivity.gradebook_category_id)
        if class_section_id:
            stmt = stmt.where(GradebookCategory.class_section_id == class_section_id)
        if subject_id:
            stmt = stmt.where(GradebookCategory.subject_id == subject_id)
    rows = list(db.execute(stmt))
    if not rows:
        return {'student_id': student_id, 'activities': 0, 'average_score': 0.0, 'normalized_average': 0.0, 'status': 'sin_datos'}
    weighted = 0.0
    total_weight = 0.0
    raw_scores = []
    for score, activity in rows:
        normalized = (score.score / activity.maximum_score) * 10 if activity.maximum_score else 0
        weighted += normalized * activity.weight
        total_weight += activity.weight
        raw_scores.append(score.score)
    normalized_average = round(weighted / total_weight, 2) if total_weight else 0.0
    return {
        'student_id': student_id,
        'activities': len(rows),
        'average_score': round(sum(raw_scores) / len(raw_scores), 2),
        'normalized_average': normalized_average,
        'status': 'aprobado' if normalized_average >= 7 else 'bajo_rendimiento',
    }


def gradebook_xlsx(db: Session, institution_id: str, class_section_id: str, subject_id: str) -> bytes:
    categories = list(db.scalars(select(GradebookCategory).where(
        GradebookCategory.institution_id == institution_id,
        GradebookCategory.class_section_id == class_section_id,
        GradebookCategory.subject_id == subject_id,
    )))
    activities = []
    for category in categories:
        activities.extend(list(db.scalars(select(AssessmentActivity).where(AssessmentActivity.gradebook_category_id == category.id))))
    student_ids = sorted({s.student_id for s in db.scalars(select(AssessmentScore).where(AssessmentScore.institution_id == institution_id))})
    wb = Workbook(); ws = wb.active; ws.title = 'Libro de calificaciones'
    ws.append(['Estudiante'] + [a.name for a in activities] + ['Promedio /10'])
    for sid in student_ids:
        student = db.get(Student, sid)
        row = [student.full_name if student else sid]
        for activity in activities:
            score = db.scalar(select(AssessmentScore).where(AssessmentScore.assessment_activity_id == activity.id, AssessmentScore.student_id == sid))
            row.append(score.score if score else '')
        row.append(student_grade_summary(db, institution_id, sid, class_section_id, subject_id)['normalized_average'])
        ws.append(row)
    out = BytesIO(); wb.save(out); return out.getvalue()


def gradebook_pdf(db: Session, institution_id: str, class_section_id: str, subject_id: str) -> bytes:
    out = BytesIO(); doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet(); story = [Paragraph('LIBRO DE CALIFICACIONES', styles['Title']), Spacer(1, 12)]
    data = [['Estudiante', 'Actividades', 'Promedio /10', 'Estado']]
    student_ids = sorted({s.student_id for s in db.scalars(select(AssessmentScore).where(AssessmentScore.institution_id == institution_id))})
    for sid in student_ids:
        student = db.get(Student, sid); summary = student_grade_summary(db, institution_id, sid, class_section_id, subject_id)
        data.append([student.full_name if student else sid, summary['activities'], summary['normalized_average'], summary['status']])
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#1f4e78')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),0.5,colors.grey),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('ALIGN',(1,1),(-1,-1),'CENTER')]))
    story.append(table); doc.build(story); return out.getvalue()
