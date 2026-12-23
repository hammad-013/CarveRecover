from sqlalchemy.orm import Session

from .models import AuditLog


def audit(
    db: Session,
    event: str,
    entity: str,
    entity_id: int | None = None,
    detail: str = "",
    user_id: int | None = None,
) -> None:
    db.add(AuditLog(
        user_id=user_id,
        event=event,
        entity=entity,
        entity_id=entity_id,
        detail=detail[:255],
    ))
    db.commit()
