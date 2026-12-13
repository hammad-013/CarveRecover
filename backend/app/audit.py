from sqlalchemy.orm import Session

from .models import AuditLog


def audit(
    db: Session,
    event: str,
    entity: str,
    entity_id: int | None = None,
    detail: str = "",
) -> None:
    db.add(AuditLog(
        event=event,
        entity=entity,
        entity_id=entity_id,
        detail=detail[:255],
    ))
    db.commit()
