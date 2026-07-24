from __future__ import annotations

import json
import re
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Inches

PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")

DEFAULT_FIELD_MAPPING = {
    "institution_name": "institution.name",
    "institution_country": "institution.country",
    "planning_title": "planning.title",
    "teacher_name": "planning.teacher.full_name",
    "area": "planning.area",
    "subject": "planning.subject",
    "grade": "planning.grade",
    "academic_year": "planning.academic_year",
    "trimester": "planning.trimester",
    "unit_number": "planning.unit_number",
    "unit_title": "planning.unit_title",
    "weeks": "planning.weeks",
    "learning_objective": "planning.learning_objective",
    "methodology": "planning.methodology",
    "indicator": "planning.indicator",
    "skill": "planning.skill",
    "strategies": "planning.strategies",
    "resources": "planning.resources",
    "assessment": "planning.assessment",
    "quality_score": "planning.quality_score",
    "competency_symbol": "planning.competency_symbol",
    "insertion_symbol": "planning.insertion_symbol",
}


def validate_docx(content: bytes) -> None:
    if not content:
        raise ValueError("El archivo Word está vacío")
    if len(content) > 8 * 1024 * 1024:
        raise ValueError("La plantilla Word no puede superar 8 MB")
    try:
        with ZipFile(BytesIO(content)) as archive:
            names = set(archive.namelist())
            if "word/document.xml" not in names or "[Content_Types].xml" not in names:
                raise ValueError("El archivo no es un documento DOCX válido")
    except BadZipFile as exc:
        raise ValueError("El archivo no es un documento DOCX válido") from exc


def _iter_paragraphs(document: Document):
    for paragraph in document.paragraphs:
        yield paragraph
    for section in document.sections:
        for paragraph in section.header.paragraphs:
            yield paragraph
        for paragraph in section.footer.paragraphs:
            yield paragraph
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    yield paragraph


def discover_placeholders(content: bytes) -> list[str]:
    validate_docx(content)
    document = Document(BytesIO(content))
    found: set[str] = set()
    for paragraph in _iter_paragraphs(document):
        found.update(PLACEHOLDER_RE.findall(paragraph.text))
    return sorted(found)


def _get_path(context: dict, path: str):
    current = context
    for part in path.split("."):
        if current is None:
            return ""
        if isinstance(current, dict):
            current = current.get(part)
        else:
            current = getattr(current, part, None)
    if current is None:
        return ""
    if hasattr(current, "value"):
        current = current.value
    return str(current)


def _replace_paragraph(paragraph, values: dict[str, str]) -> bool:
    original = paragraph.text
    if not PLACEHOLDER_RE.search(original):
        return False
    replaced = PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1), m.group(0)), original)
    if paragraph.runs:
        paragraph.runs[0].text = replaced
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.text = replaced
    return replaced != original


def _append_fallback_content(document: Document, planning, institution) -> None:
    document.add_page_break()
    title = document.add_paragraph(f"{institution.name.upper()} — PLANIFICACIÓN MICROCURRICULAR")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.runs[0].bold = True
    info = document.add_table(rows=4, cols=4)
    info.style = "Table Grid"
    values = [
        ("Docente", planning.teacher.full_name), ("Asignatura", planning.subject),
        ("Curso", planning.grade), ("Año lectivo", planning.academic_year),
        ("Unidad", planning.unit_number), ("Título", planning.unit_title),
        ("Metodología", planning.methodology), ("Calidad", f"{planning.quality_score}%"),
    ]
    for index, (label, value) in enumerate(values):
        row, pair = divmod(index, 2)
        info.cell(row, pair * 2).text = label
        info.cell(row, pair * 2 + 1).text = str(value or "")
        info.cell(row, pair * 2).paragraphs[0].runs[0].bold = True
    table = document.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    headers = ["Indicador", "Destreza", "Estrategias con DUA", "Recursos", "Evaluación"]
    for cell, label in zip(table.rows[0].cells, headers):
        cell.text = label
        cell.paragraphs[0].runs[0].bold = True
    row = table.add_row().cells
    for cell, text in zip(row, [planning.indicator, planning.skill, planning.strategies, planning.resources, planning.assessment]):
        cell.text = text or ""


def render_institutional_docx(template, planning, institution) -> BytesIO:
    document = Document(BytesIO(template.docx_content))
    mapping = dict(DEFAULT_FIELD_MAPPING)
    try:
        mapping.update(json.loads(template.field_mapping_json or "{}"))
    except json.JSONDecodeError:
        pass
    context = {"planning": planning, "institution": institution}
    values = {placeholder: _get_path(context, source) for placeholder, source in mapping.items()}
    replaced_any = False
    for paragraph in _iter_paragraphs(document):
        if paragraph.text.strip() == '{{institution_logo}}' and template.logo_content:
            for run in paragraph.runs:
                run.text = ''
            paragraph.add_run().add_picture(BytesIO(template.logo_content), width=Inches(1.0))
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            replaced_any = True
            continue
        replaced_any = _replace_paragraph(paragraph, values) or replaced_any

    if not replaced_any:
        _append_fallback_content(document, planning, institution)

    try:
        signatures = json.loads(template.signature_config_json or "[]")
    except json.JSONDecodeError:
        signatures = []
    if signatures:
        document.add_paragraph()
        signature_table = document.add_table(rows=2, cols=len(signatures))
        signature_table.autofit = True
        for col, signature in enumerate(signatures):
            signature_table.cell(0, col).text = "\n\n____________________________"
            role = str(signature.get("role", "Firma"))
            name = str(signature.get("name", ""))
            signature_table.cell(1, col).text = f"{name}\n{role}".strip()
            for paragraph in signature_table.cell(1, col).paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for section in document.sections:
        section.top_margin = section.top_margin or Mm(10)
        section.bottom_margin = section.bottom_margin or Mm(10)

    output = BytesIO()
    document.save(output)
    output.seek(0)
    return output
