import json
from app.models.entities import Planning

SNAPSHOT_FIELDS = [
    "title", "subject", "grade", "area", "academic_year", "trimester",
    "unit_number", "unit_title", "weeks", "learning_objective", "methodology",
    "indicator", "skill", "competency_symbol", "insertion_symbol", "strategies",
    "resources", "assessment", "dua_representation", "dua_action_expression",
    "dua_engagement", "quality_score", "status",
]

def planning_snapshot(item: Planning) -> str:
    payload = {}
    for field in SNAPSHOT_FIELDS:
        value = getattr(item, field)
        payload[field] = getattr(value, "value", value)
    return json.dumps(payload, ensure_ascii=False, sort_keys=True)

def evaluate_planning_quality(item: Planning) -> dict:
    checks = {
        "objective_defined": len((item.learning_objective or "").strip()) >= 20,
        "curricular_alignment": len((item.skill or "").strip()) >= 20 and len((item.indicator or "").strip()) >= 20,
        "active_methodology": any(x in (item.strategies or "").lower() for x in ["cooper", "reto", "proyecto", "problema", "debate", "experiencia"]),
        "dua_complete": all(getattr(item, f) in {"verde", "amarillo"} for f in ["dua_representation", "dua_action_expression", "dua_engagement"]),
        "assessment_defined": len((item.assessment or "").strip()) >= 30,
        "resources_defined": len((item.resources or "").strip()) >= 20,
    }
    weights = {"objective_defined":15,"curricular_alignment":25,"active_methodology":15,"dua_complete":20,"assessment_defined":15,"resources_defined":10}
    score = sum(weights[k] for k,v in checks.items() if v)
    names={
      "objective_defined":"objetivo de aprendizaje claro", "curricular_alignment":"alineación entre destreza e indicador",
      "active_methodology":"metodología activa explícita", "dua_complete":"cobertura de los tres principios DUA",
      "assessment_defined":"evaluación suficientemente especificada", "resources_defined":"recursos definidos"}
    strengths=[names[k] for k,v in checks.items() if v]
    improvements=[f"Fortalecer {names[k]}" for k,v in checks.items() if not v]
    return {"score": score, "strengths": strengths, "improvements": improvements, "checks": checks}
