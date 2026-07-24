from io import BytesIO
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt
from app.models.entities import Institution, Planning, PlanningTemplate


def planning_to_docx(item: Planning, institution: Institution, template: PlanningTemplate | None) -> BytesIO:
    t = template
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    section.top_margin = Mm(10)
    section.bottom_margin = Mm(10)
    section.left_margin = Mm(10)
    section.right_margin = Mm(10)
    styles = doc.styles
    styles['Normal'].font.name = 'Arial'
    styles['Normal'].font.size = Pt(8)

    institution_title = doc.add_paragraph()
    institution_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = institution_title.add_run(institution.name.upper())
    run.bold = True
    run.font.size = Pt(12)

    header = t.header_text if t else 'PLANIFICACIÓN MICROCURRICULAR'
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(f'{header} {item.academic_year}')
    run.bold = True
    run.font.size = Pt(13)
    if t and t.institutional_motto:
        motto = doc.add_paragraph(t.institutional_motto)
        motto.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_table(rows=4, cols=6)
    meta.style = 'Table Grid'
    values = [
        ('Nombre del docente', item.teacher.full_name), ('Área', item.area or item.subject), ('Asignatura', item.subject),
        ('Unidad didáctica', item.unit_number), ('Título de la unidad', item.unit_title), ('Número de semanas', str(item.weeks)),
        ('Grado/curso', item.grade), ('Año lectivo', item.academic_year), ('Trimestre', item.trimester),
        ('Metodología', item.methodology), ('Estado', item.status.value), ('Calidad', f'{item.quality_score}/100'),
    ]
    for row_idx in range(4):
        triplet = values[row_idx * 3:(row_idx + 1) * 3]
        for pair_idx, (label, value) in enumerate(triplet):
            label_cell = meta.cell(row_idx, pair_idx * 2)
            value_cell = meta.cell(row_idx, pair_idx * 2 + 1)
            label_cell.text = label
            value_cell.text = value
            for r in label_cell.paragraphs[0].runs:
                r.bold = True

    if item.learning_objective:
        p = doc.add_paragraph()
        p.add_run('Objetivo de aprendizaje: ').bold = True
        p.add_run(item.learning_objective)

    table = doc.add_table(rows=1, cols=5)
    table.style = 'Table Grid'
    headers = [
        t.indicator_header if t else 'INDICADORES DE EVALUACIÓN',
        t.skill_header if t else 'DESTREZA CON CRITERIO DE DESEMPEÑO',
        t.strategies_header if t else 'ESTRATEGIAS METODOLÓGICAS ACTIVAS CON DUA E INSERCIÓN CURRICULAR',
        t.resources_header if t else 'RECURSOS',
        t.assessment_header if t else 'ACTIVIDADES EVALUATIVAS (Técnica e instrumentos)',
    ]
    for cell, text in zip(table.rows[0].cells, headers):
        cell.text = text
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in paragraph.runs:
                r.bold = True

    cells = table.add_row().cells
    cells[0].text = item.indicator
    cells[1].text = item.skill
    symbols = '\n'.join(x for x in [
        f'Competencia: {item.competency_symbol}' if item.competency_symbol else '',
        f'Inserción curricular: {item.insertion_symbol}' if item.insertion_symbol else '',
    ] if x)
    cells[2].text = (symbols + '\n' if symbols else '') + item.strategies + (
        f'\n\nSEMAFORIZACIÓN DUA: Representación {item.dua_representation}; '
        f'Acción y expresión {item.dua_action_expression}; Participación {item.dua_engagement}.'
    )
    cells[3].text = item.resources
    cells[4].text = item.assessment

    footer = doc.add_paragraph(f'Documento generado por EduCore AI · {institution.country}')
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    out = BytesIO()
    doc.save(out)
    out.seek(0)
    return out
