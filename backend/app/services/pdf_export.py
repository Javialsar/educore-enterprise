from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def planning_to_pdf(planning, institution, template):
    stream = BytesIO()
    doc = SimpleDocTemplate(
        stream,
        pagesize=landscape(A4),
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
        title=planning.title,
        author='EduCore AI',
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('TitleCenter', parent=styles['Title'], alignment=TA_CENTER, fontSize=13, leading=16)
    small = ParagraphStyle('Small', parent=styles['BodyText'], fontSize=7.5, leading=9)
    header = ParagraphStyle('Header', parent=small, alignment=TA_CENTER, fontName='Helvetica-Bold')
    story = [
        Paragraph(institution.name.upper(), title_style),
        Paragraph((template.header_text if template else 'PLANIFICACIÓN MICROCURRICULAR'), title_style),
        Spacer(1, 4 * mm),
    ]
    info = [
        ['Docente', planning.teacher.full_name, 'Área', planning.area or planning.subject, 'Asignatura', planning.subject],
        ['Unidad', planning.unit_number, 'Título', planning.unit_title, 'Semanas', str(planning.weeks)],
        ['Curso', planning.grade, 'Año lectivo', planning.academic_year, 'Trimestre', planning.trimester],
        ['Metodología', planning.methodology, 'Estado', planning.status.value, 'Calidad', f'{planning.quality_score}%'],
    ]
    info_table = Table([[Paragraph(str(c), small) for c in row] for row in info], colWidths=[22*mm, 43*mm, 20*mm, 52*mm, 22*mm, 50*mm])
    info_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.4, colors.grey),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#E8EEF8')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#E8EEF8')),
        ('BACKGROUND', (4,0), (4,-1), colors.HexColor('#E8EEF8')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story += [info_table, Spacer(1, 4 * mm)]
    if planning.learning_objective:
        story += [Paragraph('<b>Objetivo de aprendizaje:</b> ' + planning.learning_objective, small), Spacer(1, 3 * mm)]

    headers = [
        template.indicator_header if template else 'INDICADORES DE EVALUACIÓN',
        template.skill_header if template else 'DESTREZA CON CRITERIO DE DESEMPEÑO',
        template.strategies_header if template else 'ESTRATEGIAS METODOLÓGICAS ACTIVAS CON DUA',
        template.resources_header if template else 'RECURSOS',
        template.assessment_header if template else 'ACTIVIDADES EVALUATIVAS',
    ]
    symbols = []
    if planning.competency_symbol:
        symbols.append(f'Competencia: {planning.competency_symbol}')
    if planning.insertion_symbol:
        symbols.append(f'Inserción: {planning.insertion_symbol}')
    skill_text = planning.skill + (('<br/><br/>' + '<br/>'.join(symbols)) if symbols else '')
    dua = f'<br/><br/><b>Semaforización DUA:</b> Representación: {planning.dua_representation}; Acción y expresión: {planning.dua_action_expression}; Participación: {planning.dua_engagement}.'
    data = [
        [Paragraph(h, header) for h in headers],
        [Paragraph(planning.indicator, small), Paragraph(skill_text, small), Paragraph(planning.strategies.replace('\n','<br/>') + dua, small), Paragraph(planning.resources.replace('\n','<br/>'), small), Paragraph(planning.assessment.replace('\n','<br/>'), small)],
    ]
    table = Table(data, colWidths=[47*mm, 47*mm, 74*mm, 42*mm, 57*mm], repeatRows=1)
    table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#64748B')),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#DCE6F1')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(table)
    doc.build(story)
    stream.seek(0)
    return stream
