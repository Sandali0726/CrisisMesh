import json
from uuid import UUID
from sqlalchemy import text
from sqlalchemy.orm import Session

def record_audit(db: Session, *, actor_id: UUID | None, action: str,
                 entity_type: str, entity_id: UUID | None = None,
                 details: dict | None = None) -> UUID:
    """Caller owns transaction. Supply only non-sensitive structured details."""
    return db.execute(text("""
        INSERT INTO public.audit_logs(actor_id, action, entity_type, entity_id, details)
        VALUES (:actor, :action, :kind, :entity, CAST(:details AS jsonb)) RETURNING id
    """), dict(actor=actor_id, action=action, kind=entity_type, entity=entity_id,
               details=json.dumps(details or {}, allow_nan=False))).scalar_one()
