from types import SimpleNamespace
from app.models.entities import PlanningWorkspace, PlanningRecommendation, PlanningTimelineEvent, PlanningRecommendationStatus
from app.services.planning_studio import EDITABLE_SECTIONS, generate_recommendations


def planning(**changes):
    base=dict(
        learning_objective='', skill='Destreza oficial suficientemente extensa para el análisis.',
        indicator='Indicador oficial suficientemente extenso para verificar aprendizaje.',
        strategies='', resources='', assessment='',
        dua_representation='verde', dua_action_expression='verde', dua_engagement='verde'
    )
    base.update(changes)
    return SimpleNamespace(**base)


def test_workspace_is_unique_per_planning():
    names={c.name for c in PlanningWorkspace.__table__.constraints}
    assert 'uq_planning_workspace_planning' in names
    assert 'autosave_sequence' in PlanningWorkspace.__table__.columns


def test_recommendations_are_tenant_scoped_and_actionable():
    assert 'institution_id' in PlanningRecommendation.__table__.columns
    assert 'proposed_value' in PlanningRecommendation.__table__.columns
    assert PlanningRecommendationStatus.pending.value == 'pending'


def test_timeline_preserves_operational_trace():
    columns=PlanningTimelineEvent.__table__.columns
    for name in ('event_type','section','description','metadata_json'):
        assert name in columns


def test_studio_sections_cover_complete_planning_document():
    assert {'general','objective','curriculum','methodology','resources','dua','assessment'} <= set(EDITABLE_SECTIONS)


def test_quality_engine_generates_actionable_recommendations():
    items=generate_recommendations(planning())
    sections={item['section'] for item in items}
    assert {'objective','methodology','resources','assessment'} <= sections
