from __future__ import annotations
import json
from dataclasses import dataclass
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import Planning, PlanningDomainEvent, PlanningRecommendation, PlanningRecommendationStatus, PlanningValidationRun

DIMENSION_WEIGHTS={"curriculum":20,"objectives":15,"methodology":15,"dua":15,"assessment":20,"resources":10,"writing":5}

@dataclass(frozen=True)
class RuleResult:
    code:str; dimension:str; passed:bool; severity:str; message:str; recommendation:str

def _text(value): return (value or '').strip()

def evaluate_rules(p:Planning)->list[RuleResult]:
    strategies=_text(p.strategies).lower(); methodology=_text(p.methodology).lower()
    return [
      RuleResult('PE-CUR-001','curriculum',len(_text(p.skill))>=15,'error','La destreza curricular es insuficiente.','Seleccione o registre la destreza oficial completa.'),
      RuleResult('PE-CUR-002','curriculum',len(_text(p.indicator))>=10,'error','El indicador de evaluación es insuficiente.','Seleccione un indicador alineado con la destreza.'),
      RuleResult('PE-OBJ-001','objectives',len(_text(p.learning_objective))>=20,'error','El objetivo de aprendizaje no está suficientemente definido.','Redacte un objetivo observable que exprese qué, cómo y para qué.'),
      RuleResult('PE-MET-001','methodology',len(strategies)>=30,'warning','Las estrategias metodológicas requieren mayor desarrollo.','Describa una secuencia didáctica activa y ejecutable.'),
      RuleResult('PE-MET-002','methodology',bool(methodology) or any(w in strategies for w in ('erca','proyecto','problema','cooper','reto')),'warning','No se identifica una metodología activa.','Defina una metodología activa pertinente.'),
      RuleResult('PE-DUA-001','dua',all(getattr(p,f) in {'verde','amarillo'} for f in ('dua_representation','dua_action_expression','dua_engagement')),'error','La planificación no cubre los tres principios DUA.','Incluya representación, acción y expresión, y compromiso.'),
      RuleResult('PE-EVA-001','assessment',len(_text(p.assessment))>=30,'error','La evaluación no está suficientemente especificada.','Defina técnica, instrumento, evidencia y criterio de logro.'),
      RuleResult('PE-REC-001','resources',len(_text(p.resources))>=20,'warning','Los recursos son insuficientes.','Añada recursos físicos, visuales, accesibles o digitales pertinentes.'),
      RuleResult('PE-RED-001','writing',len(_text(p.title))>=4 and len(_text(p.subject))>=3,'warning','Los datos generales requieren precisión.','Revise el título y la asignatura.'),
    ]

def quality_dimensions(results):
    out={}
    for dim in DIMENSION_WEIGHTS:
        rules=[r for r in results if r.dimension==dim]
        out[dim]=round(100*sum(r.passed for r in rules)/len(rules)) if rules else 100
    return out

def weighted_score(dimensions):
    return round(sum(dimensions[k]*w for k,w in DIMENSION_WEIGHTS.items())/sum(DIMENSION_WEIGHTS.values()))

def validate_planning(p):
    results=evaluate_rules(p); dimensions=quality_dimensions(results); score=weighted_score(dimensions)
    errors=[r for r in results if not r.passed and r.severity=='error']; warnings=[r for r in results if not r.passed and r.severity=='warning']
    return {'is_valid':not errors,'score':score,'dimensions':dimensions,'errors':[r.__dict__ for r in errors],'warnings':[r.__dict__ for r in warnings],'rules':[r.__dict__ for r in results]}

def emit_event(db:Session,p:Planning,user_id:str,event_name:str,payload:dict[str,Any]|None=None):
    version=db.scalar(select(PlanningDomainEvent.aggregate_version).where(PlanningDomainEvent.planning_id==p.id).order_by(PlanningDomainEvent.aggregate_version.desc()).limit(1)) or 0
    event=PlanningDomainEvent(institution_id=p.teacher.institution_id,planning_id=p.id,actor_user_id=user_id,event_name=event_name,aggregate_version=version+1,payload_json=json.dumps(payload or {},ensure_ascii=False)); db.add(event); return event

def persist_validation(db:Session,p:Planning,user_id:str):
    report=validate_planning(p); p.quality_score=report['score']
    run=PlanningValidationRun(institution_id=p.teacher.institution_id,planning_id=p.id,requested_by_user_id=user_id,is_valid=report['is_valid'],score=report['score'],errors_json=json.dumps(report['errors'],ensure_ascii=False),warnings_json=json.dumps(report['warnings'],ensure_ascii=False),dimensions_json=json.dumps(report['dimensions'],ensure_ascii=False)); db.add(run); emit_event(db,p,user_id,'PlanningValidated',{'is_valid':report['is_valid'],'score':report['score']}); return run

def replace_recommendations(db:Session,p:Planning,user_id:str):
    report=validate_planning(p)
    for item in db.scalars(select(PlanningRecommendation).where(PlanningRecommendation.planning_id==p.id,PlanningRecommendation.status==PlanningRecommendationStatus.pending,PlanningRecommendation.agent_code=='PE-001')):
        item.status=PlanningRecommendationStatus.dismissed; item.resolved_by_user_id=user_id
    created=[]
    for result in report['rules']:
        if result['passed']: continue
        row=PlanningRecommendation(institution_id=p.teacher.institution_id,planning_id=p.id,section=result['dimension'],agent_code='PE-001',title=result['message'],suggestion=result['recommendation'],created_by_user_id=user_id); db.add(row); created.append(row)
    emit_event(db,p,user_id,'PlanningRecommendationsGenerated',{'count':len(created)}); return created
