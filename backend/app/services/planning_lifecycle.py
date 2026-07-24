from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from sqlalchemy.orm import Session

from app.models.entities import Planning, PlanningStatus, PlanningTransition, User, UserRole
from app.services.planning_engine import emit_event, persist_validation

MANAGER_ROLES = {UserRole.admin, UserRole.rector, UserRole.coordinator}


class LifecycleError(ValueError):
    """Expected business-rule failure in the planning lifecycle."""


class LifecyclePermissionError(PermissionError):
    """The actor is not allowed to perform a lifecycle operation."""


@dataclass(frozen=True)
class LifecycleAction:
    code: str
    label: str
    target_status: PlanningStatus
    requires_comment: bool = False


ACTIONS_BY_STATUS: dict[PlanningStatus, tuple[LifecycleAction, ...]] = {
    PlanningStatus.draft: (
        LifecycleAction('submit', 'Enviar a revisión', PlanningStatus.review),
        LifecycleAction('archive', 'Archivar', PlanningStatus.archived),
    ),
    PlanningStatus.review: (
        LifecycleAction('return', 'Solicitar cambios', PlanningStatus.draft, True),
        LifecycleAction('approve', 'Aprobar', PlanningStatus.approved),
        LifecycleAction('archive', 'Archivar', PlanningStatus.archived, True),
    ),
    PlanningStatus.approved: (
        LifecycleAction('return', 'Reabrir revisión', PlanningStatus.review, True),
        LifecycleAction('publish', 'Publicar', PlanningStatus.published),
        LifecycleAction('archive', 'Archivar', PlanningStatus.archived, True),
    ),
    PlanningStatus.published: (
        LifecycleAction('archive', 'Archivar', PlanningStatus.archived, True),
    ),
    PlanningStatus.archived: (
        LifecycleAction('restore', 'Restaurar como borrador', PlanningStatus.draft, True),
    ),
}


def is_manager(user: User) -> bool:
    return user.role in MANAGER_ROLES


def is_owner(planning: Planning, user: User) -> bool:
    return planning.created_by_user_id == user.id


def assert_can_edit(planning: Planning, user: User) -> None:
    if planning.status != PlanningStatus.draft:
        raise LifecycleError('La planificación está bloqueada y solo puede editarse en estado borrador')
    if not (is_owner(planning, user) or is_manager(user)):
        raise LifecyclePermissionError('Solo el autor o un rol directivo puede editar la planificación')


def available_actions(planning: Planning, user: User) -> list[LifecycleAction]:
    actions: Iterable[LifecycleAction] = ACTIONS_BY_STATUS.get(planning.status, ())
    result: list[LifecycleAction] = []
    for action in actions:
        if action.code == 'submit' and not (is_owner(planning, user) or is_manager(user)):
            continue
        if action.code in {'return', 'approve', 'publish'} and not is_manager(user):
            continue
        if action.code == 'archive' and not (is_manager(user) or (planning.status == PlanningStatus.draft and is_owner(planning, user))):
            continue
        if action.code == 'restore' and not (is_manager(user) or is_owner(planning, user)):
            continue
        result.append(action)
    return result


def _find_action(planning: Planning, action_code: str) -> LifecycleAction:
    for action in ACTIONS_BY_STATUS.get(planning.status, ()):
        if action.code == action_code:
            return action
    raise LifecycleError(f'La acción {action_code!r} no está permitida desde el estado {planning.status.value}')


def _authorize(planning: Planning, user: User, action_code: str) -> None:
    allowed = {item.code for item in available_actions(planning, user)}
    if action_code not in allowed:
        raise LifecyclePermissionError('El usuario no está autorizado para ejecutar esta transición')


def transition(
    db: Session,
    planning: Planning,
    user: User,
    action_code: str,
    comment: str | None = None,
    minimum_quality: int = 70,
) -> PlanningTransition:
    action = _find_action(planning, action_code)
    _authorize(planning, user, action_code)
    normalized_comment = (comment or '').strip()
    if action.requires_comment and not normalized_comment:
        raise LifecycleError('Esta transición requiere un comentario o justificación')

    if action_code == 'submit':
        validation = persist_validation(db, planning, user.id)
        if not validation.is_valid:
            raise LifecycleError('La planificación contiene incumplimientos críticos y no puede enviarse a revisión')
        if validation.score < minimum_quality:
            raise LifecycleError(f'La planificación requiere una calidad mínima de {minimum_quality}')
        planning.submitted_at = datetime.utcnow()
        planning.locked_at = datetime.utcnow()
        planning.locked_by_user_id = user.id
    elif action_code == 'return':
        planning.locked_at = None
        planning.locked_by_user_id = None
    elif action_code == 'approve':
        planning.approved_at = datetime.utcnow()
        planning.locked_at = datetime.utcnow()
        planning.locked_by_user_id = user.id
    elif action_code == 'publish':
        planning.published_at = datetime.utcnow()
        planning.locked_at = datetime.utcnow()
        planning.locked_by_user_id = user.id
    elif action_code == 'archive':
        planning.archived_from_status = planning.status.value
        planning.archived_at = datetime.utcnow()
        planning.locked_at = datetime.utcnow()
        planning.locked_by_user_id = user.id
    elif action_code == 'restore':
        planning.archived_at = None
        planning.archived_from_status = None
        planning.locked_at = None
        planning.locked_by_user_id = None

    previous = planning.status
    planning.status = action.target_status
    planning.lifecycle_version = (planning.lifecycle_version or 0) + 1
    row = PlanningTransition(
        planning_id=planning.id,
        user_id=user.id,
        from_status=previous,
        to_status=action.target_status,
        comment=normalized_comment or action.label,
        action_code=action_code,
        lifecycle_version=planning.lifecycle_version,
    )
    db.add(row)
    emit_event(
        db,
        planning,
        user.id,
        {
            'submit': 'PlanningSubmitted',
            'return': 'PlanningReturnedForChanges',
            'approve': 'PlanningApproved',
            'publish': 'PlanningPublished',
            'archive': 'PlanningArchived',
            'restore': 'PlanningRestored',
        }[action_code],
        {
            'action': action_code,
            'from_status': previous.value,
            'to_status': action.target_status.value,
            'lifecycle_version': planning.lifecycle_version,
            'comment': normalized_comment,
        },
    )
    return row
