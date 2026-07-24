from collections import Counter
from io import BytesIO
from sqlalchemy import select
from sqlalchemy.orm import Session
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from app.models.entities import ClassAttendanceRecord, AttendanceStatus, Student


def student_summary(db: Session, institution_id: str, student_id: str):
    rows=list(db.scalars(select(ClassAttendanceRecord).where(ClassAttendanceRecord.institution_id==institution_id,ClassAttendanceRecord.student_id==student_id)))
    c=Counter(r.status.value for r in rows); total=len(rows); attended=c['present']+c['late']+c['excused']; rate=round(attended*100/total) if total else 100
    return dict(student_id=student_id,total_sessions=total,present=c['present'],absent=c['absent'],late=c['late'],excused=c['excused'],attendance_rate=rate)


def attendance_xlsx(db: Session, institution_id: str, session_id: str) -> bytes:
    wb=Workbook(); ws=wb.active; ws.title='Asistencia'; ws.append(['Estudiante','Estado','Minutos de atraso','Observación'])
    rows=list(db.scalars(select(ClassAttendanceRecord).where(ClassAttendanceRecord.institution_id==institution_id,ClassAttendanceRecord.session_id==session_id)))
    for r in rows:
        st=db.get(Student,r.student_id); ws.append([st.full_name if st else r.student_id,r.status.value,r.minutes_late,r.observation or ''])
    out=BytesIO(); wb.save(out); return out.getvalue()


def attendance_pdf(db: Session, institution_id: str, session_id: str) -> bytes:
    out=BytesIO(); c=canvas.Canvas(out,pagesize=landscape(A4)); width,height=landscape(A4); y=height-40
    c.setFont('Helvetica-Bold',14); c.drawString(40,y,'REPORTE DE ASISTENCIA'); y-=28; c.setFont('Helvetica',9)
    rows=list(db.scalars(select(ClassAttendanceRecord).where(ClassAttendanceRecord.institution_id==institution_id,ClassAttendanceRecord.session_id==session_id)))
    for r in rows:
        st=db.get(Student,r.student_id); line=f"{st.full_name if st else r.student_id} | {r.status.value} | atraso: {r.minutes_late} min | {r.observation or ''}"
        c.drawString(40,y,line[:130]); y-=16
        if y<40: c.showPage(); y=height-40; c.setFont('Helvetica',9)
    c.save(); return out.getvalue()
