import json
from typing import Any
from sqlalchemy.orm import Session
from app.models.entities import KernelAuditEntry

REDACTED = '***REDACTED***'

def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str, sort_keys=True)

def audit(db: Session, *, institution_id: str, user_id: str | None, module: str,
          entity_type: str, action: str, entity_id: str | None = None,
          before: Any = None, after: Any = None, correlation_id: str | None = None,
          ip_address: str | None = None) -> KernelAuditEntry:
    entry = KernelAuditEntry(
        institution_id=institution_id, user_id=user_id, module=module,
        entity_type=entity_type, entity_id=entity_id, action=action,
        before_json=json_text(before) if before is not None else None,
        after_json=json_text(after) if after is not None else None,
        correlation_id=correlation_id, ip_address=ip_address,
    )
    db.add(entry)
    return entry
