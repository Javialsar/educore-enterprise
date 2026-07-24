from types import SimpleNamespace
import json
from app.services.planning_editor import planning_snapshot, evaluate_planning_quality

def planning(**changes):
    base=dict(title='Unidad',subject='Matemática',grade='Noveno',area='Matemática',academic_year='2026-2027',trimester='Primer trimestre',unit_number='1',unit_title='Álgebra',weeks=8,learning_objective='Resolver problemas contextualizados aplicando procedimientos matemáticos.',methodology='ERCA',indicator='Resuelve y argumenta procedimientos con evidencia verificable.',skill='Aplicar propiedades y algoritmos para resolver situaciones contextualizadas.',competency_symbol='CM',insertion_symbol='I.2',strategies='Experiencia y reflexión mediante aprendizaje cooperativo y resolución de problema.',resources='Material concreto, fichas accesibles, pizarra y recurso digital.',assessment='Observación formativa, lista de cotejo y rúbrica para el producto final.',dua_representation='verde',dua_action_expression='verde',dua_engagement='verde',quality_score=0,status=SimpleNamespace(value='draft'))
    base.update(changes); return SimpleNamespace(**base)

def test_quality_complete_planning_scores_100():
    report=evaluate_planning_quality(planning())
    assert report['score']==100
    assert report['improvements']==[]

def test_quality_detects_missing_components():
    report=evaluate_planning_quality(planning(learning_objective='',assessment='',resources=''))
    assert report['score']<70
    assert len(report['improvements'])>=3

def test_snapshot_is_serializable_and_preserves_curriculum():
    data=json.loads(planning_snapshot(planning()))
    assert data['skill'].startswith('Aplicar')
    assert data['status']=='draft'
