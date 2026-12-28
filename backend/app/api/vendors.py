from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.core.formatting import format_inr_compact
from app.core.security import record_audit_log
from app.models import (
    Quotation,
    RiskFlag,
    TechnicalEvaluation,
    User,
    Vendor,
    VendorCertification,
)
from app.schemas import VendorCreate

router = APIRouter(prefix="/api/vendors", tags=["Vendor Management"])


def _serialize_vendor(v: Vendor, detailed: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": v.id,
        "vendor_code": v.vendor_code,
        "company_name": v.company_name,
        "contact_person": v.contact_person,
        "email": v.email,
        "phone": v.phone,
        "location": v.location,
        "state": v.state,
        "country": v.country,
        "gstin": v.gstin,
        "material_categories": v.material_categories or [],
        "manufacturing_capabilities": v.manufacturing_capabilities or [],
        "production_capacity": v.production_capacity,
        "historical_orders": v.historical_orders,
        "quality_score": v.quality_score,
        "on_time_delivery_rate": v.on_time_delivery_rate,
        "reliability_score": v.reliability_score,
        "rejection_rate": v.rejection_rate,
        "avg_lead_time_days": v.avg_lead_time_days,
        "risk_rating": v.risk_rating,
        "approval_status": v.approval_status,
        "total_awarded_value": float(v.total_awarded_value or 0),
        "total_awarded_formatted": format_inr_compact(v.total_awarded_value),
        "certifications_count": len(v.certifications),
        "expired_certs_count": sum(1 for c in v.certifications if c.status == "EXPIRED"),
        "certifications": [
            {
                "id": c.id,
                "cert_name": c.cert_name,
                "cert_number": c.cert_number,
                "issuing_body": c.issuing_body,
                "issue_date": c.issue_date,
                "expiry_date": c.expiry_date,
                "status": c.status,
            }
            for c in v.certifications
        ],
    }
    if detailed:
        data["notes"] = v.notes
        data["performance_history"] = [
            {
                "period": p.period,
                "orders_delivered": p.orders_delivered,
                "on_time_count": p.on_time_count,
                "rejected_lots": p.rejected_lots,
                "quality_index": p.quality_index,
                "avg_delay_days": p.avg_delay_days,
                "spend_value": float(p.spend_value),
            }
            for p in sorted(v.performance_records, key=lambda x: x.period)
        ]
    return data


@router.get("")
def list_vendors(
    category: str | None = None,
    risk_rating: str | None = None,
    q: str | None = None,
    user: User = Depends(require_permission("vendors:read")),
    db: Session = Depends(get_db),
):
    query = db.query(Vendor)
    if risk_rating:
        query = query.filter(Vendor.risk_rating == risk_rating)
    if q:
        like = f"%{q}%"
        query = query.filter((Vendor.company_name.ilike(like)) | (Vendor.vendor_code.ilike(like)) | (Vendor.location.ilike(like)))
    vendors = query.order_by(Vendor.company_name.asc()).all()
    if category:
        vendors = [v for v in vendors if any(category.lower() in c.lower() for c in (v.material_categories or []))]
    return [_serialize_vendor(v) for v in vendors]


@router.get("/discover")
def discover_vendors(
    category: str = Query(default=""),
    certification: str = Query(default=""),
    min_quality: float = Query(default=0.0),
    user: User = Depends(require_permission("vendors:read")),
    db: Session = Depends(get_db),
):
    """AI-assisted vendor discovery scoring suppliers by category, certification, and historical metrics."""
    vendors = db.query(Vendor).all()
    results = []
    for v in vendors:
        score = 0.0
        reasons = []
        if category:
            if any(category.lower() in c.lower() for c in (v.material_categories or [])):
                score += 40.0
                reasons.append(f"Supplies {category}")
            elif any(category.lower() in cap.lower() for cap in (v.manufacturing_capabilities or [])):
                score += 25.0
                reasons.append(f"Capability match for {category}")
        else:
            score += 30.0

        if certification:
            has_valid = any(certification.lower() in c.cert_name.lower() and c.status == "VALID" for c in v.certifications)
            has_exp = any(certification.lower() in c.cert_name.lower() and c.status == "EXPIRED" for c in v.certifications)
            if has_valid:
                score += 25.0
                reasons.append(f"Valid {certification} certification")
            elif has_exp:
                score -= 10.0
                reasons.append(f"Expired {certification} certification")
        else:
            score += 15.0

        if v.quality_score < min_quality:
            continue

        score += (v.quality_score * 0.2) + (v.on_time_delivery_rate * 0.15)
        match_pct = max(0.0, min(100.0, round(score, 1)))
        if not category and not certification or match_pct >= 25.0:
            results.append({**_serialize_vendor(v), "match_score": match_pct, "match_reasons": reasons})

    results.sort(key=lambda x: -x["match_score"])
    return results


@router.get("/certifications/all")
def list_all_certifications(
    user: User = Depends(require_permission("vendors:read")),
    db: Session = Depends(get_db),
):
    certs = db.query(VendorCertification).order_by(VendorCertification.expiry_date.asc()).all()
    return [
        {
            "id": c.id,
            "vendor_id": c.vendor_id,
            "vendor_name": c.vendor.company_name if c.vendor else "",
            "vendor_code": c.vendor.vendor_code if c.vendor else "",
            "cert_name": c.cert_name,
            "cert_number": c.cert_number,
            "issuing_body": c.issuing_body,
            "issue_date": c.issue_date,
            "expiry_date": c.expiry_date,
            "status": c.status,
        }
        for c in certs
    ]


@router.get("/{vendor_id}")
def get_vendor_profile(
    vendor_id: int,
    user: User = Depends(require_permission("vendors:read")),
    db: Session = Depends(get_db),
):
    v = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Vendor not found.")
    data = _serialize_vendor(v, detailed=True)
    quotes = db.query(Quotation).filter(Quotation.vendor_id == v.id).order_by(Quotation.created_at.desc()).all()
    techs = {t.quotation_id: t for t in db.query(TechnicalEvaluation).filter(TechnicalEvaluation.vendor_id == v.id).all()}
    risks = db.query(RiskFlag).filter(RiskFlag.vendor_id == v.id).all()

    data["quotations"] = [
        {
            "id": q.id,
            "quotation_number": q.quotation_number,
            "rfq_number": q.rfq.rfq_number if q.rfq else "",
            "unit_price": float(q.unit_price) if q.unit_price else None,
            "currency": q.currency,
            "delivery_lead_time_days": q.delivery_lead_time_days,
            "extraction_status": q.extraction_status,
            "technical_status": techs[q.id].overall_status if q.id in techs else "PENDING",
            "created_at": q.created_at.isoformat(),
        }
        for q in quotes
    ]
    data["risk_flags"] = [
        {
            "id": rk.id,
            "severity": rk.severity,
            "title": rk.title,
            "reason": rk.reason,
            "statistical_metric": rk.statistical_metric,
            "status": rk.status,
        }
        for rk in risks
    ]
    return data


@router.post("", status_code=201)
def create_vendor(
    payload: VendorCreate,
    user: User = Depends(require_permission("vendors:write")),
    db: Session = Depends(get_db),
):
    code = f"VND-{uuid.uuid4().hex[:5].upper()}"
    v = Vendor(vendor_code=code, **payload.model_dump())
    db.add(v)
    db.flush()
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="VENDOR_CREATED", entity_type="vendor", entity_id=str(v.id), details={"name": v.company_name})
    db.commit()
    return _serialize_vendor(v)
