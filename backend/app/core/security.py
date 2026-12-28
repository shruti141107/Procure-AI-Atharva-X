from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Response
from sqlalchemy.orm import Session

from app.core.config import settings

_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)

# Canonical RBAC role keys and permissions
ROLE_PERMISSIONS: dict[str, list[str]] = {
    "super_admin": [
        "*",
    ],
    "procurement_officer": [
        "dashboard:read",
        "materials:read",
        "materials:write",
        "requisitions:read",
        "requisitions:write",
        "bom:read",
        "bom:write",
        "rfqs:read",
        "rfqs:write",
        "quotations:read",
        "quotations:write",
        "extraction:read",
        "extraction:write",
        "technical:read",
        "commercial:read",
        "ranking:read",
        "vendors:read",
        "vendors:write",
        "risk:read",
        "assistant:use",
        "reports:read",
        "reports:export",
        "notifications:read",
        "recommendations:read",
        "approvals:read",
    ],
    "technical_evaluator": [
        "dashboard:read",
        "materials:read",
        "requisitions:read",
        "rfqs:read",
        "quotations:read",
        "extraction:read",
        "extraction:write",
        "technical:read",
        "technical:write",
        "technical:resolve_exception",
        "vendors:read",
        "ranking:read",
        "risk:read",
        "assistant:use",
        "reports:read",
        "notifications:read",
        "recommendations:read",
    ],
    "finance_officer": [
        "dashboard:read",
        "materials:read",
        "requisitions:read",
        "rfqs:read",
        "quotations:read",
        "extraction:read",
        "commercial:read",
        "commercial:write",
        "ranking:read",
        "ranking:simulate",
        "vendors:read",
        "risk:read",
        "assistant:use",
        "reports:read",
        "reports:export",
        "notifications:read",
        "recommendations:read",
        "approvals:read",
    ],
    "procurement_manager": [
        "dashboard:read",
        "materials:read",
        "requisitions:read",
        "requisitions:approve",
        "bom:read",
        "rfqs:read",
        "rfqs:approve",
        "quotations:read",
        "extraction:read",
        "technical:read",
        "technical:resolve_exception",
        "commercial:read",
        "ranking:read",
        "ranking:simulate",
        "ranking:save_config",
        "vendors:read",
        "vendors:write",
        "risk:read",
        "risk:write",
        "assistant:use",
        "approvals:read",
        "approvals:decide",
        "recommendations:read",
        "recommendations:write",
        "reports:read",
        "reports:export",
        "notifications:read",
    ],
    "vendor": [
        "vendor_portal:access",
        "rfqs:read_invited",
        "quotations:read_own",
        "quotations:submit_own",
        "notifications:read",
    ],
    "auditor": [
        "dashboard:read",
        "materials:read",
        "requisitions:read",
        "bom:read",
        "rfqs:read",
        "quotations:read",
        "extraction:read",
        "technical:read",
        "commercial:read",
        "ranking:read",
        "vendors:read",
        "risk:read",
        "approvals:read",
        "recommendations:read",
        "reports:read",
        "reports:export",
        "audit:read",
        "notifications:read",
    ],
}

ROLE_LABELS: dict[str, str] = {
    "super_admin": "Super Admin",
    "procurement_officer": "Procurement Officer",
    "technical_evaluator": "Technical Evaluator",
    "finance_officer": "Finance Officer",
    "procurement_manager": "Procurement Manager",
    "vendor": "Vendor Portal User",
    "auditor": "Auditor",
}


def has_permission(role: str, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role, [])
    return "*" in perms or permission in perms


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def create_access_token(subject: str, role: str, extra: Optional[dict[str, Any]] = None) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(12),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str, role: str) -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = secrets.token_hex(16)
    payload = {
        "sub": subject,
        "role": role,
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": jti,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, jti, expire


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    response.set_cookie(
        key="procureai_access",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key="procureai_refresh",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie("procureai_access", path="/")
    response.delete_cookie("procureai_refresh", path="/")


def record_audit_log(
    db: Session,
    *,
    user_id: Optional[int],
    user_email: str,
    user_role: str,
    action: str,
    entity_type: str,
    entity_id: str,
    details: Optional[dict[str, Any]] = None,
    ip_address: str = "127.0.0.1",
) -> None:
    from app.models import AuditLog

    log = AuditLog(
        user_id=user_id,
        user_email=user_email,
        user_role=user_role,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details or {},
        ip_address=ip_address,
    )
    db.add(log)
