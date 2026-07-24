from types import SimpleNamespace
from app.services.planning_engine import validate_planning

def test_complete_planning_is_valid():
    p=SimpleNamespace(title='Unidad 1',subject='Matemática',skill='Destreza curricular completa oficial',indicator='Indicador de evaluación completo',learning_objective='Resolver problemas aplicando estrategias pertinentes.',methodology='ERCA',strategies='Experiencia, reflexión, conceptualización y aplicación cooperativa.',dua_representation='verde',dua_action_expression='verde',dua_engagement='verde',assessment='Técnica de observación con rúbrica y evidencia de resolución.',resources='Material concreto, guía visual y calculadora.')
    report=validate_planning(p)
    assert report['is_valid'] is True
    assert report['score'] >= 90

def test_incomplete_planning_returns_errors():
    p=SimpleNamespace(title='x',subject='',skill='',indicator='',learning_objective='',methodology='',strategies='',dua_representation='rojo',dua_action_expression='rojo',dua_engagement='rojo',assessment='',resources='')
    report=validate_planning(p)
    assert report['is_valid'] is False
    assert report['errors']
