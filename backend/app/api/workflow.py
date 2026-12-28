from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.database import get_db
from app.core.formatting import format_inr_compact
from app.core.security import record_audit_log
from app.models import RFQ, ApprovalRequest, Notification, Recommendation, User, Vendor
from app.schemas import ApprovalDecisionIn

router = APIRouter(prefix="/api", tags=["Workflow, Approvals & Notifications"])


@router.get("/approvals")
def list_approvals(
    status: str | None = None,
    user: User = Depends(require_permission("approvals:read")),
    db: Session = Depends(get_db),
):
    query = db.query(ApprovalRequest)
    if status:
        query = query.filter(ApprovalRequest.status == status)
    apps = query.order_by(ApprovalRequest.requested_at.desc()).all()
    return [
        {
            "id": a.id,
            "rfq_id": a.rfq_id,
            "rfq_number": a.rfq.rfq_number if a.rfq else "",
            "recommendation_id": a.recommendation_id,
            "approval_type": a.approval_type,
            "title": a.title,
            "summary": a.summary,
            "value_inr": float(a.value_inr),
            "value_formatted": format_inr_compact(a.value_inr),
            "status": a.status,
            "requested_by": a.requested_by,
            "decided_by": a.decided_by,
            "decision_reason": a.decision_reason,
            "requested_at": a.requested_at.isoformat(),
            "decided_at": a.decided_at.isoformat() if a.decided_at else None,
        }
        for a in apps
    ]


@router.post("/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: int,
    payload: ApprovalDecisionIn,
    user: User = Depends(require_permission("approvals:decide")),
    db: Session = Depends(get_db),
):
    a = db.query(ApprovalRequest).filter(ApprovalRequest.id == approval_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    a.status = payload.decision
    a.decided_by = user.full_name
    a.decision_reason = payload.reason
    a.decided_at = datetime.now(timezone.utc)

    rfq = db.query(RFQ).filter(RFQ.id == a.rfq_id).first()
    if a.approval_type == "RFQ_PUBLISH" and rfq:
        if payload.decision == "APPROVED":
            rfq.status = "Published"
            rfq.lifecycle_stage = max(rfq.lifecycle_stage, 3)
        else:
            rfq.status = "Draft"
    elif a.approval_type == "AWARD_RECOMMENDATION" and rfq:
        if a.recommendation_id:
            rec = db.query(Recommendation).filter(Recommendation.id == a.recommendation_id).first()
            if rec:
                rec.status = payload.decision
        if payload.decision == "APPROVED":
            rfq.status = "Closed"
            rfq.lifecycle_stage = 7

    db.add(
        Notification(
            title=f"Approval {payload.decision}: {a.title}",
            message=f"{user.full_name} marked request {payload.decision}. Reason: {payload.reason}",
            severity="SUCCESS" if payload.decision == "APPROVED" else "WARNING",
            link="/approvals",
        )
    )
    record_audit_log(
        db,
        user_id=user.id,
        user_email=user.email,
        user_role=user.role,
        action=f"APPROVAL_{payload.decision}",
        entity_type="approval",
        entity_id=str(a.id),
        details={"reason": payload.reason, "rfq_id": a.rfq_id},
    )
    db.commit()
    return {"message": f"Approval {payload.decision.lower()} recorded.", "status": a.status}


@router.get("/recommendations")
def list_recommendations(
    user: User = Depends(require_permission("recommendations:read")),
    db: Session = Depends(get_db),
):
    recs = db.query(Recommendation).order_by(Recommendation.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "rfq_id": r.rfq_id,
            "rfq_number": r.rfq.rfq_number if r.rfq else "",
            "rfq_title": r.rfq.title if r.rfq else "",
            "category": r.rfq.category if r.rfq else "",
            "recommended_vendor_id": r.recommended_vendor_id,
            "vendor_name": r.vendor.company_name if r.vendor else "",
            "vendor_code": r.vendor.vendor_code if r.vendor else "",
            "final_score": r.final_score,
            "recommended_value": float(r.recommended_value),
            "recommended_value_formatted": format_inr_compact(r.recommended_value),
            "estimated_savings": float(r.estimated_savings),
            "estimated_savings_formatted": format_inr_compact(r.estimated_savings),
            "rationale": r.rationale,
            "evidence_summary": r.evidence_summary or [],
            "status": r.status,
            "created_by": r.created_by,
            "created_at": r.created_at.isoformat(),
        }
        for r in recs
    ]


@router.get("/notifications")
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notes = db.query(Notification).order_by(Notification.created_at.desc()).limit(30).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "link": n.link,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in notes
    ]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"ok": True}


@router.get("/search")
def global_search(
    q: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    like = f"%{q}%"
    rfqs = db.query(RFQ).filter((RFQ.rfq_number.ilike(like)) | (RFQ.title.ilike(like)) | (RFQ.category.ilike(like))).limit(5).all()
    vendors = db.query(Vendor).filter((Vendor.company_name.ilike(like)) | (Vendor.vendor_code.ilike(like))).limit(5).all()
    from app.models import Material
    mats = db.query(Material).filter((Material.material_code.ilike(like)) | (Material.name.ilike(like))).limit(5).all()
    return {
        "rfqs": [{"id": r.id, "label": f"{r.rfq_number} — {r.title}", "link": f"/rfqs/{r.id}"} for r in rfqs],
        "vendors": [{"id": v.id, "label": f"{v.vendor_code} — {v.company_name}", "link": f"/vendors/{v.id}"} for v in vendors],
        "materials": [{"id": m.id, "label": f"{m.material_code} — {m.name}", "link": "/materials"} for m in mats],
    }
