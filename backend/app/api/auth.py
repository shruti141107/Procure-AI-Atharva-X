from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import jwt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    ROLE_LABELS,
    clear_auth_cookies,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    record_audit_log,
    set_auth_cookies,
    verify_password,
)
from app.models import LoginEvent, RefreshSession, User
from app.schemas import LoginRequest, PasswordResetRequest, TokenResponse, UserOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        role_label=ROLE_LABELS.get(user.role, user.role),
        department=user.department,
        designation=user.designation,
        phone=user.phone,
        plant_id=user.plant_id,
        plant_name=user.plant.name if user.plant else "All Plants (HQ)",
        vendor_id=user.vendor_id,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
    )


@router.get("/demo-accounts")
def list_demo_accounts(db: Session = Depends(get_db)):
    if not settings.ENABLE_DEMO_LOGIN:
        return {"enabled": False, "accounts": []}
    users = db.query(User).filter(User.is_active.is_(True)).order_by(User.id.asc()).all()
    return {
        "enabled": True,
        "default_password": "ProcureAI@2027",
        "accounts": [
            {
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "role_label": ROLE_LABELS.get(u.role, u.role),
                "department": u.department,
                "designation": u.designation,
            }
            for u in users
        ],
    }


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "127.0.0.1"
    ua = request.headers.get("user-agent", "")[:290]

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        db.add(LoginEvent(user_id=user.id if user else None, email=payload.email.lower(), success=False, reason="Invalid credentials", ip_address=ip, user_agent=ua))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if not user.is_active:
        db.add(LoginEvent(user_id=user.id, email=user.email, success=False, reason="Account disabled", ip_address=ip, user_agent=ua))
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled. Contact administrator.")

    access_token = create_access_token(str(user.id), user.role, {"email": user.email, "name": user.full_name})
    refresh_token, jti, expires_at = create_refresh_token(str(user.id), user.role)

    db.add(
        RefreshSession(
            user_id=user.id,
            jti=jti,
            token_hash=hash_token(refresh_token),
            ip_address=ip,
            user_agent=ua,
            expires_at=expires_at,
        )
    )
    user.last_login_at = datetime.now(timezone.utc)
    db.add(LoginEvent(user_id=user.id, email=user.email, success=True, reason="Authenticated", ip_address=ip, user_agent=ua))
    record_audit_log(
        db,
        user_id=user.id,
        user_email=user.email,
        user_role=user.role,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=str(user.id),
        details={"remember_me": payload.remember_me},
        ip_address=ip,
    )
    db.commit()

    set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(access_token=access_token, user=_serialize_user(user))


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    response: Response,
    procureai_refresh: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if not procureai_refresh:
        raise HTTPException(status_code=401, detail="Refresh token missing.")
    try:
        payload = decode_token(procureai_refresh)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Refresh token invalid or expired.") from exc

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type.")

    jti = payload.get("jti", "")
    sess = db.query(RefreshSession).filter(RefreshSession.jti == jti, RefreshSession.revoked.is_(False)).first()
    if not sess or sess.token_hash != hash_token(procureai_refresh):
        raise HTTPException(status_code=401, detail="Session revoked or not found.")

    user = db.query(User).filter(User.id == sess.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")

    # Rotate refresh token
    sess.revoked = True
    new_access = create_access_token(str(user.id), user.role, {"email": user.email, "name": user.full_name})
    new_refresh, new_jti, exp = create_refresh_token(str(user.id), user.role)
    db.add(RefreshSession(user_id=user.id, jti=new_jti, token_hash=hash_token(new_refresh), expires_at=exp))
    db.commit()

    set_auth_cookies(response, new_access, new_refresh)
    return TokenResponse(access_token=new_access, user=_serialize_user(user))


@router.post("/logout")
def logout(
    response: Response,
    procureai_refresh: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
):
    if procureai_refresh:
        try:
            payload = decode_token(procureai_refresh)
            jti = payload.get("jti")
            if jti:
                sess = db.query(RefreshSession).filter(RefreshSession.jti == jti).first()
                if sess:
                    sess.revoked = True
                    db.commit()
        except jwt.PyJWTError:
            pass
    clear_auth_cookies(response)
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)


@router.post("/forgot-password")
def forgot_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user and settings.APP_ENV == "development" and payload.new_password:
        user.password_hash = hash_password(payload.new_password)
        db.commit()
        return {"message": "Development mode: password updated successfully."}
    return {"message": "If an account exists for that email, a password reset link has been queued."}


@router.get("/sessions")
def my_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(RefreshSession)
        .filter(RefreshSession.user_id == user.id)
        .order_by(RefreshSession.created_at.desc())
        .limit(10)
        .all()
    )
    events = (
        db.query(LoginEvent)
        .filter(LoginEvent.email == user.email)
        .order_by(LoginEvent.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "sessions": [
            {
                "id": s.id,
                "ip_address": s.ip_address,
                "user_agent": s.user_agent,
                "revoked": s.revoked,
                "created_at": s.created_at.isoformat(),
                "expires_at": s.expires_at.isoformat(),
            }
            for s in sessions
        ],
        "login_history": [
            {
                "id": e.id,
                "success": e.success,
                "reason": e.reason,
                "ip_address": e.ip_address,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
    }
