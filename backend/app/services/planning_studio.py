import json
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import Planning, PlanningWorkspace, PlanningTimelineEvent, PlanningRecommendation
from app.services.planning_editor import evaluate_planning_quality

EDITABLE_SECTIONS={
    "general": {"title","subject","grade","area","academic_year","trimester","unit_number","unit_title","weeks"},
    "objective": {"learning_objective"},
    "curriculum": {"skill","indicator","skill_curriculum_id","indicator_curriculum_id","competency_symbol","insertion_symbol"},
    "methodology": {"methodology","strategies"},
    "resources": {"resources"},
    "dua": {"dua_representation","dua_action_expression","dua_engagement"},
    "assessment": {"assessment"},
}

def get_or_create_workspace(db:Session, planning:Planning, user_id:str)->PlanningWorkspace:
    workspace=db.scalar(select(PlanningWorkspace).where(PlanningWorkspace.planning_id==planning.id))
    if workspace is None:
        workspace=PlanningWorkspace(institution_id=planning.teacher.institution_id,planning_id=planning.id,owner_user_id=user_id)
        db.add(workspace); db.flush()
    return workspace

def add_timeline(db:Session, planning:Planning, user_id:str, event_type:str, description:str, section:str|None=None, metadata:dict|None=None):
    event=PlanningTimelineEvent(institution_id=planning.teacher.institution_id,planning_id=planning.id,user_id=user_id,event_type=event_type,section=section,description=description,metadata_json=json.dumps(metadata or {},ensure_ascii=False))
    db.add(event); return event

def autosave(db:Session, planning:Planning, workspace:PlanningWorkspace, changes:dict, user_id:str, active_section:str|None=None, expected_sequence:int|None=None):
    if expected_sequence is not None and expected_sequence != workspace.autosave_sequence:
        raise ValueError('El workspace fue actualizado desde otra sesión')
    changed=[]
    for key,value in changes.items():
        if value is not None and hasattr(planning,key) and getattr(planning,key)!=value:
            setattr(planning,key,value); changed.append(key)
    planning.quality_score=evaluate_planning_quality(planning)['score']
    workspace.autosave_sequence += 1
    workspace.last_autosaved_at=datetime.utcnow()
    if active_section: workspace.active_section=active_section
    add_timeline(db,planning,user_id,'planning.autosaved','Cambios guardados automáticamente',active_section,{'fields':changed,'sequence':workspace.autosave_sequence})
    return changed

def generate_recommendations(planning:Planning):
    report=evaluate_planning_quality(planning)
    mapping={
      'Fortalecer objetivo de aprendizaje claro':('objective','Precisar el objetivo','Formule un objetivo observable que indique qué aprenderá el estudiante, cómo lo demostrará y para qué lo utilizará.'),
      'Fortalecer alineación entre destreza e indicador':('curriculum','Revisar alineación curricular','Verifique que el indicador mida directamente la destreza seleccionada y conserve el texto curricular oficial.'),
      'Fortalecer metodología activa explícita':('methodology','Incorporar metodología activa','Añada una actividad basada en retos, problemas, proyectos o aprendizaje cooperativo.'),
      'Fortalecer cobertura de los tres principios DUA':('dua','Completar DUA','Incluya opciones de representación, acción y expresión, y compromiso.'),
      'Fortalecer evaluación suficientemente especificada':('assessment','Precisar la evaluación','Defina técnica, instrumento, evidencia y criterio de logro.'),
      'Fortalecer recursos definidos':('resources','Diversificar recursos','Incluya recursos físicos, visuales, accesibles y digitales pertinentes.'),
    }
    result=[]
    for item in report['improvements']:
        if item in mapping:
            section,title,suggestion=mapping[item]; result.append({'section':section,'title':title,'suggestion':suggestion})
    return result
