from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.database import get_db
from app.core.formatting import format_inr, format_inr_compact
from app.core.security import record_audit_log
from app.models import (
    RFQ,
    ApprovalRequest,
    Material,
    MaterialRequisition,
    RFQLine,
    RFQVendorInvite,
    RFQVersion,
    User,
    Vendor,
)
from app.schemas import RFQCreate, RFQUpdate
from app.services.report_service import build_rfq_pdf
from app.services.rfq_generator import generate_rfq_draft_payload

router = APIRouter(prefix="/api/rfqs", tags=["RFQ Management"])


def _serialize_rfq(r: RFQ, include_details: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": r.id,
        "rfq_number": r.rfq_number,
        "title": r.title,
        "requisition_id": r.requisition_id,
        "material_id": r.material_id,
        "plant_id": r.plant_id,
        "plant_name": r.plant.name if r.plant else "Kolkata HQ",
        "department": r.department,
        "category": r.category,
        "financial_year": r.financial_year,
        "issue_date": r.issue_date,
        "deadline": r.deadline,
        "estimated_value": float(r.estimated_value or 0),
        "estimated_value_formatted": format_inr_compact(r.estimated_value),
        "estimated_value_full": format_inr(r.estimated_value),
        "status": r.status,
        "lifecycle_stage": r.lifecycle_stage,
        "version": r.version,
        "missing_fields": r.missing_fields or [],
        "vendors_invited": len(r.invites),
        "quotations_received": len(r.quotations),
        "created_at": r.created_at.isoformat(),
        "updated_at": r.updated_at.isoformat(),
    }
    if include_details:
        data.update(
            {
                "delivery_location": r.delivery_location,
                "delivery_schedule": r.delivery_schedule,
                "payment_terms": r.payment_terms,
                "warranty_terms": r.warranty_terms,
                "freight_terms": r.freight_terms,
                "inspection_requirements": r.inspection_requirements,
                "required_certificates": r.required_certificates or [],
                "submission_instructions": r.submission_instructions,
                "technical_specifications": r.technical_specifications or {},
                "lines": [
                    {
                        "id": ln.id,
                        "material_id": ln.material_id,
                        "material_code": ln.material_code,
                        "material_name": ln.material_name,
                        "material_grade": ln.material_grade,
                        "quantity": float(ln.quantity),
                        "unit": ln.unit,
                        "specifications": ln.specifications or {},
                        "drawing_reference": ln.drawing_reference,
                    }
                    for ln in r.lines
                ],
                "invites": [
                    {
                        "id": inv.id,
                        "vendor_id": inv.vendor_id,
                        "vendor_code": inv.vendor.vendor_code,
                        "company_name": inv.vendor.company_name,
                        "email": inv.vendor.email,
                        "risk_rating": inv.vendor.risk_rating,
                        "status": inv.status,
                        "invited_at": inv.invited_at.isoformat(),
                    }
                    for inv in r.invites
                ],
                "versions": [
                    {
                        "version": v.version,
                        "change_summary": v.change_summary,
                        "created_by": v.created_by,
                        "created_at": v.created_at.isoformat(),
                    }
                    for v in sorted(r.versions, key=lambda x: -x.version)
                ],
                "quotations": [
                    {
                        "id": q.id,
                        "quotation_number": q.quotation_number,
                        "vendor_id": q.vendor_id,
                        "vendor_name": q.vendor.company_name,
                        "unit_price": float(q.unit_price) if q.unit_price is not None else None,
                        "currency": q.currency,
                        "delivery_lead_time_days": q.delivery_lead_time_days,
                        "extraction_status": q.extraction_status,
                        "overall_confidence": q.overall_confidence,
                        "missing_fields": q.missing_fields or [],
                    }
                    for q in r.quotations
                ],
            }
        )
    return data


@router.get("")
def list_rfqs(
    status: str | None = None,
    plant_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(RFQ)
    # Object-level RBAC scoping for vendor portal users
    if user.role == "vendor":
        if not user.vendor_id:
            return []
        invited_ids = [i.rfq_id for i in db.query(RFQVendorInvite).filter(RFQVendorInvite.vendor_id == user.vendor_id).all()]
        query = query.filter(RFQ.id.in_(invited_ids), RFQ.status.in_(["Published", "Quotation Received", "Under Evaluation", "Recommendation Ready", "Closed"]))
    if status:
        query = query.filter(RFQ.status == status)
    if plant_id:
        query = query.filter(RFQ.plant_id == plant_id)
    return [_serialize_rfq(r) for r in query.order_by(RFQ.created_at.desc()).all()]


@router.post("/generate-draft")
def generate_draft(
    requisition_id: int | None = None,
    material_id: int | None = None,
    user: User = Depends(require_permission("rfqs:write")),
    db: Session = Depends(get_db),
):
    req = db.query(MaterialRequisition).filter(MaterialRequisition.id == requisition_id).first() if requisition_id else None
    mat = db.query(Material).filter(Material.id == material_id).first() if material_id else None
    if not mat and req and req.lines and req.lines[0].material_id:
        mat = db.query(Material).filter(Material.id == req.lines[0].material_id).first()
    return generate_rfq_draft_payload(req, mat)


@router.get("/{rfq_id}")
def get_rfq(
    rfq_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    if user.role == "vendor":
        inv = db.query(RFQVendorInvite).filter(RFQVendorInvite.rfq_id == r.id, RFQVendorInvite.vendor_id == user.vendor_id).first()
        if not inv:
            raise HTTPException(status_code=403, detail="You are not invited to view this RFQ.")
    return _serialize_rfq(r, include_details=True)


@router.post("", status_code=201)
def create_rfq(
    payload: RFQCreate,
    user: User = Depends(require_permission("rfqs:write")),
    db: Session = Depends(get_db),
):
    rfq_number = f"RFQ-2026-{uuid.uuid4().hex[:5].upper()}"
    missing = []
    for fld in ["delivery_location", "payment_terms", "warranty_terms", "freight_terms", "inspection_requirements"]:
        if not getattr(payload, fld):
            missing.append(fld)

    est_val = Decimal("0")
    rfq = RFQ(
        rfq_number=rfq_number,
        title=payload.title,
        requisition_id=payload.requisition_id,
        material_id=payload.material_id,
        plant_id=payload.plant_id or user.plant_id,
        department=payload.department,
        category=payload.category,
        financial_year=payload.financial_year,
        issue_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        deadline=payload.deadline,
        delivery_location=payload.delivery_location,
        delivery_schedule=payload.delivery_schedule,
        payment_terms=payload.payment_terms,
        warranty_terms=payload.warranty_terms,
        freight_terms=payload.freight_terms,
        inspection_requirements=payload.inspection_requirements,
        required_certificates=payload.required_certificates,
        submission_instructions=payload.submission_instructions,
        technical_specifications=payload.technical_specifications,
        missing_fields=missing,
        status="Draft",
        lifecycle_stage=2,
        version=1,
        created_by_id=user.id,
    )
    for ln in payload.lines:
        qty = Decimal(str(ln.get("quantity", 1)))
        mat_id = ln.get("material_id")
        if mat_id:
            mat = db.query(Material).filter(Material.id == mat_id).first()
            if mat:
                est_val += qty * Decimal(str(mat.estimated_unit_cost))
        rfq.lines.append(
            RFQLine(
                material_id=mat_id,
                material_code=str(ln.get("material_code", "")),
                material_name=str(ln.get("material_name", payload.title)),
                material_grade=str(ln.get("material_grade", "")),
                quantity=qty,
                unit=str(ln.get("unit", "nos")),
                specifications=ln.get("specifications", {}),
                drawing_reference=str(ln.get("drawing_reference", "")),
            )
        )
    rfq.estimated_value = est_val
    db.add(rfq)
    db.flush()

    for vid in payload.vendor_ids:
        if db.query(Vendor).filter(Vendor.id == vid).first():
            db.add(RFQVendorInvite(rfq_id=rfq.id, vendor_id=vid, status="INVITED"))

    db.add(RFQVersion(rfq_id=rfq.id, version=1, change_summary="Initial draft created", created_by=user.full_name, snapshot={"title": rfq.title, "deadline": rfq.deadline, "specs": rfq.technical_specifications}))
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="RFQ_CREATED", entity_type="rfq", entity_id=str(rfq.id), details={"rfq_number": rfq_number})
    db.commit()
    return _serialize_rfq(rfq, include_details=True)


@router.patch("/{rfq_id}")
def update_rfq(
    rfq_id: int,
    payload: RFQUpdate,
    user: User = Depends(require_permission("rfqs:write")),
    db: Session = Depends(get_db),
):
    r = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    data = payload.model_dump(exclude_unset=True)
    summary = data.pop("change_summary", "Updated RFQ")
    for k, v in data.items():
        setattr(r, k, v)
    r.missing_fields = [f for f in ["delivery_location", "payment_terms", "warranty_terms", "freight_terms", "inspection_requirements"] if not getattr(r, f)]
    r.version += 1
    db.add(RFQVersion(rfq_id=r.id, version=r.version, change_summary=summary, created_by=user.full_name, snapshot={"title": r.title, "deadline": r.deadline, "status": r.status}))
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="RFQ_UPDATED", entity_type="rfq", entity_id=str(r.id), details={"version": r.version, "summary": summary})
    db.commit()
    return _serialize_rfq(r, include_details=True)


@router.post("/{rfq_id}/invite-vendors")
def invite_vendors(
    rfq_id: int,
    vendor_ids: list[int],
    user: User = Depends(require_permission("rfqs:write")),
    db: Session = Depends(get_db),
):
    r = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    added = 0
    for vid in vendor_ids:
        exists = db.query(RFQVendorInvite).filter(RFQVendorInvite.rfq_id == r.id, RFQVendorInvite.vendor_id == vid).first()
        if not exists and db.query(Vendor).filter(Vendor.id == vid).first():
            db.add(RFQVendorInvite(rfq_id=r.id, vendor_id=vid, status="INVITED"))
            added += 1
    db.commit()
    return {"message": f"Invited {added} new vendor(s).", "rfq_id": r.id}


@router.post("/{rfq_id}/submit-approval")
def submit_rfq_approval(
    rfq_id: int,
    user: User = Depends(require_permission("rfqs:write")),
    db: Session = Depends(get_db),
):
    r = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    r.status = "Pending Review"
    db.add(
        ApprovalRequest(
            rfq_id=r.id,
            approval_type="RFQ_PUBLISH",
            title=f"Publish Approval: {r.rfq_number}",
            summary=f"Request to approve and publish {r.title} to {len(r.invites)} vendor(s).",
            value_inr=r.estimated_value,
            status="PENDING",
            requested_by=user.full_name,
        )
    )
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="RFQ_SUBMITTED_FOR_APPROVAL", entity_type="rfq", entity_id=str(r.id))
    db.commit()
    return {"message": "RFQ submitted for publishing approval.", "status": r.status}


@router.post("/{rfq_id}/publish")
def publish_rfq(
    rfq_id: int,
    user: User = Depends(require_permission("rfqs:approve")),
    db: Session = Depends(get_db),
):
    r = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    r.status = "Published"
    r.lifecycle_stage = max(r.lifecycle_stage, 3)
    r.approved_by_id = user.id
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="RFQ_PUBLISHED", entity_type="rfq", entity_id=str(r.id))
    db.commit()
    return {"message": "RFQ approved and published to invited vendors.", "status": r.status}


@router.get("/{rfq_id}/pdf")
def download_rfq_pdf(
    rfq_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    r = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    pdf_bytes = build_rfq_pdf(r)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={r.rfq_number}.pdf"},
    )
