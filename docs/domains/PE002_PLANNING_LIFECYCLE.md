# PE-002 — Planning Lifecycle & State Machine

## Purpose

PE-002 centralizes the lifecycle of an EduCore planning document. All status changes now pass through a single domain service and share authorization, validation, locking, audit-timeline and domain-event rules.

## States

- `draft`: editable by the creator or a management role.
- `review`: locked for editing; managers may return it or approve it.
- `approved`: locked; managers may reopen review, publish or archive.
- `published`: immutable; managers may archive it.
- `archived`: immutable; creator or managers may restore it as a draft.

## Actions

| Action | From | To | Authorization |
|---|---|---|---|
| submit | draft | review | creator or manager |
| return | review/approved | draft/review | manager; comment required |
| approve | review | approved | manager |
| publish | approved | published | manager |
| archive | active state | archived | manager; creator only from draft |
| restore | archived | draft | creator or manager; comment required |

Submission automatically persists a PE-001 validation run and requires no critical validation errors and the configured minimum quality score.

## Editing policy

Only `draft` is editable. Review, approved, published and archived documents are locked. The standard editor, Planning Studio autosave and version restore endpoints all use the same policy.

## API

- `GET /api/v1/planning-lifecycle/plannings/{id}`
- `POST /api/v1/planning-lifecycle/plannings/{id}/submit`
- `POST /api/v1/planning-lifecycle/plannings/{id}/return`
- `POST /api/v1/planning-lifecycle/plannings/{id}/approve`
- `POST /api/v1/planning-lifecycle/plannings/{id}/publish`
- `POST /api/v1/planning-lifecycle/plannings/{id}/archive`
- `POST /api/v1/planning-lifecycle/plannings/{id}/restore`

The legacy `POST /api/v1/plannings/{id}/transition` endpoint remains compatible but delegates to the same lifecycle service.

## Persistence

Migration `0019_pe002_planning_lifecycle.sql` adds lifecycle versioning, lock ownership and transition timestamps to `plannings`, and action/version metadata to `planning_transitions`.
