from types import SimpleNamespace
from app.services.pdf_export import planning_to_pdf


def test_pdf_export_starts_with_pdf_signature():
    planning = SimpleNamespace(
        title='Planificación', teacher=SimpleNamespace(full_name='Docente Prueba'), area='Matemática', subject='Matemática',
        unit_number='1', unit_title='Números reales', weeks=8, grade='Décimo', academic_year='2026-2027',
        trimester='PRIMER TRIMESTRE', methodology='ERCA', status=SimpleNamespace(value='draft'), quality_score=90,
        learning_objective='Resolver problemas.', indicator='Indicador oficial', skill='Destreza oficial',
        competency_symbol='CM', insertion_symbol='IS', strategies='Experiencia\nReflexión', resources='Guía',
        assessment='Técnica: observación', dua_representation='verde', dua_action_expression='verde', dua_engagement='verde',
    )
    institution = SimpleNamespace(name='Unidad Educativa Ambato')
    template = SimpleNamespace(
        header_text='PLANIFICACIÓN MICROCURRICULAR', indicator_header='INDICADORES', skill_header='DESTREZA',
        strategies_header='ESTRATEGIAS', resources_header='RECURSOS', assessment_header='EVALUACIÓN',
    )
    output = planning_to_pdf(planning, institution, template)
    assert output.read(4) == b'%PDF'
