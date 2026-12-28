from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.config import settings
from app.core.database import get_db
from app.core.security import ROLE_LABELS, ROLE_PERMISSIONS, hash_password, record_audit_log
from app.models import AuditLog, ExchangeRate, LoginEvent, SystemSetting, User
from app.schemas import UserCreate

router = APIRouter(prefix="/api/admin", tags=["Administration"])


@router.get("/users")
def list_users(
    user: User = Depends(require_permission("admin:users")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "role_label": ROLE_LABELS.get(u.role, u.role),
            "department": u.department,
            "designation": u.designation,
            "plant_name": u.plant.name if u.plant else "HQ",
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in users
    ]


@router.post("/users", status_code=201)
def create_user(
    payload: UserCreate,
    user: User = Depends(require_permission("admin:users")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    new_u = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        department=payload.department,
        designation=payload.designation,
        phone=payload.phone,
        plant_id=payload.plant_id,
        vendor_id=payload.vendor_id,
        is_active=True,
    )
    db.add(new_u)
    db.flush()
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="USER_CREATED", entity_type="user", entity_id=str(new_u.id), details={"role": new_u.role, "email": new_u.email})
    db.commit()
    return {"id": new_u.id, "email": new_u.email, "role": new_u.role}


@router.get("/roles")
def list_roles(user: User = Depends(require_permission("dashboard:read"))):
    return [
        {
            "role": r,
            "label": ROLE_LABELS.get(r, r),
            "permissions": perms,
        }
        for r, perms in ROLE_PERMISSIONS.items()
    ]


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 100,
    action: str | None = None,
    user: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    logs = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    logins = db.query(LoginEvent).order_by(LoginEvent.created_at.desc()).limit(25).all()
    return {
        "logs": [
            {
                "id": log.id,
                "user_email": log.user_email,
                "user_role": log.user_role,
                "action": log.action,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "details": log.details,
                "ip_address": log.ip_address,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
        "login_events": [
            {
                "id": e.id,
                "email": e.email,
                "success": e.success,
                "reason": e.reason,
                "ip_address": e.ip_address,
                "created_at": e.created_at.isoformat(),
            }
            for e in logins
        ],
    }


@router.get("/settings")
def get_system_settings(
    user: User = Depends(require_permission("dashboard:read")),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).all()
    fx = db.query(ExchangeRate).all()
    return {
        "ai_provider": settings.AI_PROVIDER,
        "database_dialect": "PostgreSQL 16 + pgvector" if settings.is_postgres else "SQLite (Local Dev Mode)",
        "storage_backend": settings.STORAGE_BACKEND,
        "settings": [{"key": r.key, "value": r.value, "description": r.description} for r in rows],
        "exchange_rates": [
            {
                "id": r.id,
                "currency_from": r.currency_from,
                "currency_to": r.currency_to,
                "rate": float(r.rate),
                "source": r.source,
                "effective_date": r.effective_date,
            }
            for r in fx
        ],
    }


@router.patch("/exchange-rates/{rate_id}")
def update_exchange_rate(
    rate_id: int,
    rate: float,
    effective_date: str = "2026-12-27",
    user: User = Depends(require_permission("admin:settings")),
    db: Session = Depends(get_db),
):
    fx = db.query(ExchangeRate).filter(ExchangeRate.id == rate_id).first()
    if not fx:
        raise HTTPException(status_code=404, detail="Exchange rate not found.")
    fx.rate = Decimal(str(rate))
    fx.effective_date = effective_date
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="FX_RATE_UPDATED", entity_type="exchange_rate", entity_id=str(fx.id), details={"currency": fx.currency_from, "rate": rate})
    db.commit()
    return {"message": "Exchange rate updated."}
