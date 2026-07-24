from datetime import datetime, timedelta
from types import SimpleNamespace
from app.models.entities import WorkflowRoundStatus, WorkflowApprovalStatus
from app.services.workflow_engine import round_is_overdue, workflow_ready_for_publication, can_complete_round

def test_overdue_round_detected():
    item=SimpleNamespace(due_at=datetime.utcnow()-timedelta(hours=1), status=WorkflowRoundStatus.in_review)
    assert round_is_overdue(item) is True

def test_completed_round_is_not_overdue():
    item=SimpleNamespace(due_at=datetime.utcnow()-timedelta(hours=1), status=WorkflowRoundStatus.completed)
    assert round_is_overdue(item) is False

def test_round_requires_closed_observations():
    assert can_complete_round(0) is True
    assert can_complete_round(1) is False

def test_publication_requires_all_approvals():
    approvals=[SimpleNamespace(status=WorkflowApprovalStatus.approved), SimpleNamespace(status=WorkflowApprovalStatus.approved)]
    assert workflow_ready_for_publication(0, approvals) is True
    approvals[1].status=WorkflowApprovalStatus.pending
    assert workflow_ready_for_publication(0, approvals) is False
    assert workflow_ready_for_publication(1, approvals) is False
