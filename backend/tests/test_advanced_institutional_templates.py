from io import BytesIO
from types import SimpleNamespace
from docx import Document
from app.services.institutional_templates import discover_placeholders, render_institutional_docx, validate_docx


def sample_docx() -> bytes:
    document = Document()
    document.add_paragraph('{{institution_name}}')
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = '{{teacher_name}}'
    table.cell(0, 1).text = '{{skill}}'
    output = BytesIO(); document.save(output)
    return output.getvalue()


def test_discovers_docx_placeholders():
    content = sample_docx()
    validate_docx(content)
    assert discover_placeholders(content) == ['institution_name', 'skill', 'teacher_name']


def test_renders_uploaded_template_with_planning_values():
    planning = SimpleNamespace(
        title='Unidad 1', teacher=SimpleNamespace(full_name='Javier Sarango'), area='Matemática',
        subject='Matemática', grade='Noveno', academic_year='2026-2027', trimester='Primer trimestre',
        unit_number='1', unit_title='Álgebra', weeks=8, learning_objective='Resolver problemas',
        methodology='ERCA', indicator='Indicador oficial', skill='Destreza oficial', strategies='Estrategias',
        resources='Recursos', assessment='Evaluación', quality_score=95, competency_symbol='CM', insertion_symbol='I.2'
    )
    institution = SimpleNamespace(name='Unidad Educativa Ambato', country='Ecuador')
    template = SimpleNamespace(docx_content=sample_docx(), field_mapping_json='{}', signature_config_json='[]')
    rendered = render_institutional_docx(template, planning, institution)
    document = Document(rendered)
    text = '\n'.join(p.text for p in document.paragraphs)
    table_text = ' '.join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    assert 'UNIDAD EDUCATIVA AMBATO' in text.upper()
    assert 'Javier Sarango' in table_text
    assert 'Destreza oficial' in table_text
