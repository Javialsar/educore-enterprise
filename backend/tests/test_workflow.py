from app.models.entities import PlanningStatus
from app.api.routes import ALLOWED_TRANSITIONS

def test_workflow_happy_path():
    assert PlanningStatus.review in ALLOWED_TRANSITIONS[PlanningStatus.draft]
    assert PlanningStatus.approved in ALLOWED_TRANSITIONS[PlanningStatus.review]
    assert PlanningStatus.published in ALLOWED_TRANSITIONS[PlanningStatus.approved]

def test_published_cannot_return_to_review():
    assert PlanningStatus.review not in ALLOWED_TRANSITIONS[PlanningStatus.published]
