from __future__ import annotations

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.core.security import record_audit_log
from app.models import RFQ, RiskFlag, User, Vendor
from app.schemas import AssistantQueryIn
from app.services.rag_service import answer_procurement_query, rebuild_knowledge_index
from app.services.risk_engine import run_risk_intelligence_scan

router = APIRouter(prefix="/api", tags=["Risk Intelligence & AI Assistant"])


@router.get("/risk/flags")
def list_risk_flags(
    severity: str | None = None,
    user: User = Depends(require_permission("risk:read")),
    db: Session = Depends(get_db),
):
    query = db.query(RiskFlag)
    if severity:
        query = query.filter(RiskFlag.severity == severity.upper())
    flags = query.order_by(RiskFlag.detected_at.desc()).all()
    vendors = {v.id: v.company_name for v in db.query(Vendor).all()}
    rfqs = {r.id: r.rfq_number for r in db.query(RFQ).all()}
    counts = Counter(f.severity for f in flags)

    return {
        "summary": {
            "total": len(flags),
            "CRITICAL": counts.get("CRITICAL", 0),
            "HIGH": counts.get("HIGH", 0),
            "MEDIUM": counts.get("MEDIUM", 0),
            "LOW": counts.get("LOW", 0),
        },
        "flags": [
            {
                "id": f.id,
                "rfq_id": f.rfq_id,
                "rfq_number": rfqs.get(f.rfq_id, ""),
                "vendor_id": f.vendor_id,
                "vendor_name": vendors.get(f.vendor_id, "Portfolio"),
                "quotation_id": f.quotation_id,
                "risk_type": f.risk_type,
                "severity": f.severity,
                "title": f.title,
                "reason": f.reason,
                "evidence": f.evidence,
                "suggested_action": f.suggested_action,
                "statistical_metric": f.statistical_metric,
                "status": f.status,
                "detected_at": f.detected_at.isoformat(),
            }
            for f in flags
        ],
    }


@router.post("/risk/scan")
def trigger_risk_scan(
    user: User = Depends(require_permission("risk:read")),
    db: Session = Depends(get_db),
):
    detected = run_risk_intelligence_scan(db, persist=True)
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="RISK_SCAN_EXECUTED", entity_type="risk", entity_id="portfolio", details={"flags": len(detected)})
    db.commit()
    return {"message": f"Risk scan complete: {len(detected)} indicator(s) evaluated.", "count": len(detected)}


@router.patch("/risk/flags/{flag_id}/status")
def update_risk_status(
    flag_id: int,
    status: str,
    user: User = Depends(require_permission("risk:read")),
    db: Session = Depends(get_db),
):
    f = db.query(RiskFlag).filter(RiskFlag.id == flag_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Risk flag not found.")
    if status not in {"OPEN", "ACKNOWLEDGED", "RESOLVED"}:
        raise HTTPException(status_code=400, detail="Invalid status.")
    f.status = status
    db.commit()
    return {"message": f"Risk flag marked {status}."}


@router.post("/assistant/query")
def query_assistant(
    payload: AssistantQueryIn,
    user: User = Depends(require_permission("assistant:use")),
    db: Session = Depends(get_db),
):
    return answer_procurement_query(db, payload.question, rfq_id=payload.rfq_id)


@router.post("/assistant/reindex")
def reindex_rag(
    user: User = Depends(require_permission("assistant:use")),
    db: Session = Depends(get_db),
):
    cnt = rebuild_knowledge_index(db)
    return {"message": f"RAG index rebuilt with {cnt} procurement document chunks."}
