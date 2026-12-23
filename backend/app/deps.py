from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .models import User, UserSession
from .security import hash_session_token


def get_db(request: Request):
    with request.app.state.session_factory() as session:
        yield session


def get_settings(request: Request):
    return request.app.state.settings


def extract_session_token(request: Request) -> str | None:
    settings = request.app.state.settings
    cookie_token = request.cookies.get(settings.cookie_name)
    if cookie_token:
        return cookie_token
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        return token or None
    return None


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    token = extract_session_token(request)
    if not token:
        raise HTTPException(status_code=401, detail="authentication required")

    token_hash = hash_session_token(token)
    sess = (
        db.query(UserSession)
        .filter(UserSession.token_hash == token_hash)
        .first()
    )
    if sess is None:
        raise HTTPException(status_code=401, detail="invalid session")

    now = datetime.now(timezone.utc)
    if _as_utc(sess.expires_at) <= now:
        db.delete(sess)
        db.commit()
        raise HTTPException(status_code=401, detail="session expired")

    user = db.get(User, sess.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="account unavailable")

    sess.last_seen_at = now
    db.commit()
    return user
