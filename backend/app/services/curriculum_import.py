from __future__ import annotations

import csv
import io
import unicodedata
from dataclasses import dataclass
from typing import Iterable

from openpyxl import load_workbook


ALIASES = {
    'country': {'country', 'pais', 'país'},
    'level': {'level', 'nivel', 'subnivel'},
    'subject': {'subject', 'asignatura', 'area', 'área'},
    'grade': {'grade', 'grado', 'curso', 'grado_curso'},
    'item_type': {'item_type', 'tipo', 'tipo_elemento', 'elemento'},
    'code': {'code', 'codigo', 'código'},
    'text': {'text', 'texto', 'descripcion', 'descripción'},
    'competency_symbol': {'competency_symbol', 'simbolo_competencia', 'símbolo_competencia', 'competencia'},
    'insertion_symbol': {'insertion_symbol', 'simbolo_insercion', 'símbolo_inserción', 'insercion', 'inserción'},
    'version': {'version', 'versión', 'anio', 'año'},
    'source_reference': {'source_reference', 'fuente', 'referencia'},
    'is_official': {'is_official', 'oficial'},
    'indicator_code': {'indicator_code', 'codigo_indicador', 'código_indicador'},
}


def normalize(value: object) -> str:
    text = '' if value is None else str(value).strip()
    return ''.join(c for c in unicodedata.normalize('NFD', text.lower()) if unicodedata.category(c) != 'Mn').replace(' ', '_')


def canonical_header(value: object) -> str | None:
    candidate = normalize(value)
    for canonical, aliases in ALIASES.items():
        if candidate in {normalize(a) for a in aliases}:
            return canonical
    return None


def as_bool(value: object, default: bool = True) -> bool:
    if value is None or str(value).strip() == '':
        return default
    return normalize(value) in {'1', 'true', 'si', 'yes', 'oficial'}


@dataclass
class ParsedCurriculumRow:
    data: dict
    indicator_code: str | None = None


def _rows_from_csv(raw: bytes) -> Iterable[list[object]]:
    text = raw.decode('utf-8-sig')
    yield from csv.reader(io.StringIO(text))


def _rows_from_xlsx(raw: bytes) -> Iterable[list[object]]:
    workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    worksheet = workbook.active
    for row in worksheet.iter_rows(values_only=True):
        yield list(row)


def parse_curriculum_file(filename: str, raw: bytes) -> tuple[list[ParsedCurriculumRow], list[str]]:
    extension = filename.lower().rsplit('.', 1)[-1]
    if extension not in {'csv', 'xlsx'}:
        raise ValueError('Formato no soportado. Utilice CSV o XLSX.')
    rows = list(_rows_from_csv(raw) if extension == 'csv' else _rows_from_xlsx(raw))
    if not rows:
        return [], ['El archivo está vacío']

    header_index = None
    header_map: dict[int, str] = {}
    for index, row in enumerate(rows[:20]):
        mapped = {i: canonical_header(value) for i, value in enumerate(row)}
        mapped = {i: name for i, name in mapped.items() if name}
        if {'code', 'text', 'item_type'}.issubset(set(mapped.values())):
            header_index = index
            header_map = mapped
            break
    if header_index is None:
        raise ValueError('No se encontraron las columnas obligatorias: código, texto y tipo.')

    parsed: list[ParsedCurriculumRow] = []
    errors: list[str] = []
    for row_number, row in enumerate(rows[header_index + 1 :], start=header_index + 2):
        values = {name: row[index] if index < len(row) else None for index, name in header_map.items()}
        if not any(str(v).strip() for v in values.values() if v is not None):
            continue
        code = str(values.get('code') or '').strip()
        text = str(values.get('text') or '').strip()
        item_type = str(values.get('item_type') or '').strip().lower()
        if not code or not text or not item_type:
            errors.append(f'Fila {row_number}: faltan código, texto o tipo')
            continue
        data = {
            'country': str(values.get('country') or 'Ecuador').strip(),
            'level': str(values.get('level') or 'No especificado').strip(),
            'subject': str(values.get('subject') or 'No especificada').strip(),
            'grade': str(values.get('grade') or 'No especificado').strip(),
            'item_type': item_type,
            'code': code,
            'text': text,
            'competency_symbol': str(values.get('competency_symbol') or '').strip() or None,
            'insertion_symbol': str(values.get('insertion_symbol') or '').strip() or None,
            'version': str(values.get('version') or '2026').strip(),
            'source_reference': str(values.get('source_reference') or '').strip() or None,
            'is_official': as_bool(values.get('is_official')),
        }
        indicator_code = str(values.get('indicator_code') or '').strip() or None
        parsed.append(ParsedCurriculumRow(data=data, indicator_code=indicator_code))
    return parsed, errors


def parse_teacher_file(filename: str, raw: bytes) -> tuple[list[dict], list[str]]:
    extension = filename.lower().rsplit('.', 1)[-1]
    if extension not in {'csv', 'xlsx'}:
        raise ValueError('Formato no soportado. Utilice CSV o XLSX.')
    rows = list(_rows_from_csv(raw) if extension == 'csv' else _rows_from_xlsx(raw))
    if not rows:
        return [], ['El archivo está vacío']

    aliases = {
        'full_name': {'nombre', 'nombres', 'nombre_completo', 'docente', 'full_name'},
        'email': {'correo', 'email', 'correo_electronico'},
        'specialty': {'especialidad', 'asignatura', 'area', 'specialty'},
    }
    header_index = None
    header_map = {}
    for index, row in enumerate(rows[:20]):
        mapped = {}
        for i, value in enumerate(row):
            candidate = normalize(value)
            for canonical, names in aliases.items():
                if candidate in {normalize(a) for a in names}:
                    mapped[i] = canonical
        if {'full_name', 'email'}.issubset(set(mapped.values())):
            header_index, header_map = index, mapped
            break
    if header_index is None:
        raise ValueError('No se encontraron las columnas nombre y correo.')

    parsed, errors = [], []
    for row_number, row in enumerate(rows[header_index + 1 :], start=header_index + 2):
        values = {name: row[index] if index < len(row) else None for index, name in header_map.items()}
        if not any(str(v).strip() for v in values.values() if v is not None):
            continue
        name = str(values.get('full_name') or '').strip()
        email = str(values.get('email') or '').strip().lower()
        if not name or '@' not in email:
            errors.append(f'Fila {row_number}: nombre o correo inválido')
            continue
        parsed.append({'full_name': name, 'email': email, 'specialty': str(values.get('specialty') or 'General').strip()})
    return parsed, errors
