from datetime import datetime
from app.models.entities import WorkflowObservationStatus, WorkflowRoundStatus, WorkflowApprovalStatus

OPEN_OBSERVATION_STATUSES = {WorkflowObservationStatus.open, WorkflowObservationStatus.in_progress, WorkflowObservationStatus.corrected}

def round_is_overdue(round_item, now=None):
    now = now or datetime.utcnow()
    return bool(round_item.due_at and round_item.due_at < now and round_item.status not in {WorkflowRoundStatus.completed, WorkflowRoundStatus.cancelled})

def workflow_ready_for_publication(open_observations: int, approvals) -> bool:
    approvals=list(approvals)
    return open_observations == 0 and bool(approvals) and all(x.status == WorkflowApprovalStatus.approved for x in approvals)

def can_complete_round(open_observations: int) -> bool:
    return open_observations == 0
