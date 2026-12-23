from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import audit
from app.deps import extract_session_token, get_current_user, get_db, get_settings
from app.models import AuditLog, User, UserSession
from app.schemas import AuditOut, ChangePasswordIn, LoginIn, SignupIn, UserOut
from app.security import (
    dummy_verify,
    hash_password,
    hash_session_token,
    new_session_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_session(db: Session, response: Response, user: User, settings) -> None:
    raw_token = new_session_token()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=settings.session_ttl_seconds)

    db.add(UserSession(
        user_id=user.id,
        token_hash=hash_session_token(raw_token),
        created_at=now,
        expires_at=expires_at,
        last_seen_at=now,
    ))
    db.commit()

    response.set_cookie(
        key=settings.cookie_name,
        value=raw_token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def _client_key(request: Request, identifier: str) -> str:
    ip = request.client.host if request.client else "unknown"
    return f"{ip}:{identifier.strip().lower()}"


@router.post("/signup", status_code=201, response_model=UserOut)
def signup(
    body: SignupIn,
    response: Response,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
):
    existing = (
        db.query(User)
        .filter(or_(User.username == body.username, User.email == body.email))
        .first()
    )
    if existing is not None:
        return JSONResponse(
            status_code=409,
            content={"detail": "username or email already registered"},
        )

    user = User(
        username=body.username,
        email=body.email,
        password_hash=hash_password(body.password),
        role="analyst",
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return JSONResponse(
            status_code=409,
            content={"detail": "username or email already registered"},
        )
    db.refresh(user)

    _issue_session(db, response, user, settings)
    audit(db, "signup", "user", user.id, f"username {user.username}", user_id=user.id)
    return user


@router.post("/login", response_model=UserOut)
def login(
    body: LoginIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
):
    identifier = body.identifier.strip().lower()
    limiter = request.app.state.login_limiter
    key = _client_key(request, identifier)

    if limiter.is_blocked(key):
        return JSONResponse(
            status_code=429,
            content={"detail": "too many failed login attempts, try again later"},
        )

    user = (
        db.query(User)
        .filter(or_(User.username == identifier, User.email == identifier))
        .first()
    )
    if user is None:
        dummy_verify(body.password)
        limiter.record_failure(key)
        audit(db, "login_fail", "user", None, f"unknown {identifier[:64]}", user_id=None)
        return JSONResponse(status_code=401, content={"detail": "invalid credentials"})

    if not user.is_active or not verify_password(body.password, user.password_hash):
        limiter.record_failure(key)
        audit(db, "login_fail", "user", user.id, "bad password or inactive", user_id=user.id)
        return JSONResponse(status_code=401, content={"detail": "invalid credentials"})

    limiter.clear(key)
    _issue_session(db, response, user, settings)
    audit(db, "login_success", "user", user.id, f"username {user.username}", user_id=user.id)
    return user


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
):
    token = extract_session_token(request)
    user_id = None
    if token:
        token_hash = hash_session_token(token)
        sess = db.query(UserSession).filter(UserSession.token_hash == token_hash).first()
        if sess is not None:
            user_id = sess.user_id
            db.delete(sess)
            db.commit()

    response.delete_cookie(key=settings.cookie_name, path="/", samesite="lax")
    if user_id is not None:
        audit(db, "logout", "user", user_id, "session revoked", user_id=user_id)
    return {"status": "ok"}


@router.post("/logout-all")
def logout_all(
    response: Response,
    db: Session = Depends(get_db),
    settings=Depends(get_settings),
    user: User = Depends(get_current_user),
):
    count = db.query(UserSession).filter(UserSession.user_id == user.id).delete()
    db.commit()
    response.delete_cookie(key=settings.cookie_name, path="/", samesite="lax")
    audit(db, "logout_all", "user", user.id, f"revoked {count} sessions", user_id=user.id)
    return {"status": "ok", "revoked": count}


@router.post("/change-password")
def change_password(
    body: ChangePasswordIn,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(body.current_password, user.password_hash):
        return JSONResponse(status_code=401, content={"detail": "current password is incorrect"})

    if body.current_password == body.new_password:
        return JSONResponse(status_code=400, content={"detail": "new password must differ from current password"})

    user.password_hash = hash_password(body.new_password)

    # Keep the caller's current session active; revoke all other sessions.
    current_token = extract_session_token(request)
    current_hash = hash_session_token(current_token) if current_token else None
    q = db.query(UserSession).filter(UserSession.user_id == user.id)
    if current_hash:
        q = q.filter(UserSession.token_hash != current_hash)
    revoked = q.delete()
    db.commit()

    audit(db, "password_change", "user", user.id, f"revoked {revoked} other sessions", user_id=user.id)
    return {"status": "ok", "revoked_other_sessions": revoked}


@router.get("/activity", response_model=list[AuditOut])
def activity(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return (
        db.query(AuditLog)
        .filter(AuditLog.user_id == user.id)
        .order_by(AuditLog.id.desc())
        .limit(100)
        .all()
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
