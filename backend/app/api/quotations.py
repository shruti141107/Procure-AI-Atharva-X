from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.database import get_db
from app.core.formatting import format_inr_compact, to_decimal
from app.core.security import record_audit_log
from app.models import (
    RFQ,
    ExtractionCorrection,
    ExtractionField,
    Quotation,
    RFQVendorInvite,
    User,
    Vendor,
)
from app.schemas import FieldCorrectionIn, QuotationVerifyIn
from app.services.extraction import extract_structured_quotation
from app.services.storage import save_upload_secure

router = APIRouter(prefix="/api/quotations", tags=["Quotations & AI Extraction"])


def _serialize_quote(q: Quotation, include_fields: bool = False) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": q.id,
        "quotation_number": q.quotation_number,
        "rfq_id": q.rfq_id,
        "rfq_number": q.rfq.rfq_number if q.rfq else "",
        "rfq_title": q.rfq.title if q.rfq else "",
        "vendor_id": q.vendor_id,
        "vendor_name": q.vendor.company_name if q.vendor else "",
        "vendor_code": q.vendor.vendor_code if q.vendor else "",
        "quotation_date": q.quotation_date,
        "validity_date": q.validity_date,
        "currency": q.currency,
        "material_description": q.material_description,
        "material_grade": q.material_grade,
        "quantity": float(q.quantity) if q.quantity is not None else None,
        "unit": q.unit,
        "unit_price": float(q.unit_price) if q.unit_price is not None else None,
        "discount_percent": float(q.discount_percent) if q.discount_percent is not None else 0.0,
        "gst_percent": float(q.gst_percent) if q.gst_percent is not None else None,
        "freight_cost": float(q.freight_cost) if q.freight_cost is not None else None,
        "insurance_cost": float(q.insurance_cost) if q.insurance_cost is not None else None,
        "packing_cost": float(q.packing_cost) if q.packing_cost is not None else 0.0,
        "additional_charges": float(q.additional_charges) if q.additional_charges is not None else 0.0,
        "delivery_lead_time_days": q.delivery_lead_time_days,
        "payment_terms": q.payment_terms,
        "warranty": q.warranty,
        "certifications_provided": q.certifications_provided or [],
        "technical_specs_offered": q.technical_specs_offered or {},
        "original_filename": q.original_filename,
        "file_mime": q.file_mime,
        "file_size_bytes": q.file_size_bytes,
        "sha256_hash": q.sha256_hash,
        "page_count": q.page_count,
        "extraction_method": q.extraction_method,
        "extraction_status": q.extraction_status,
        "overall_confidence": q.overall_confidence,
        "missing_fields": q.missing_fields or [],
        "prompt_injection_flagged": q.prompt_injection_flagged,
        "verified_by": q.verified_by,
        "verified_at": q.verified_at.isoformat() if q.verified_at else None,
        "created_at": q.created_at.isoformat(),
        "has_file": bool(q.stored_path and Path(q.stored_path).exists()),
        "est_basic_formatted": (
            format_inr_compact(q.quantity * q.unit_price)
            if q.quantity is not None and q.unit_price is not None and q.currency == "INR"
            else (f"{q.currency} {float(q.quantity * q.unit_price):,.0f}" if q.quantity and q.unit_price else "—")
        ),
    }
    if include_fields:
        data["raw_text_preview"] = q.raw_text_preview
        data["fields"] = [
            {
                "id": f.id,
                "field_key": f.field_key,
                "label": f.label,
                "extracted_value": f.extracted_value,
                "current_value": f.current_value,
                "confidence": f.confidence,
                "status": f.status,
                "source_page": f.source_page,
                "source_snippet": f.source_snippet,
                "validation_message": f.validation_message,
            }
            for f in q.fields
        ]
        data["corrections"] = [
            {
                "id": c.id,
                "field_key": c.field_key,
                "original_value": c.original_value,
                "corrected_value": c.corrected_value,
                "reviewer_name": c.reviewer_name,
                "reason": c.reason,
                "created_at": c.created_at.isoformat(),
            }
            for c in sorted(q.corrections, key=lambda x: x.created_at, reverse=True)
        ]
    return data


@router.get("")
def list_quotations(
    rfq_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Quotation)
    if user.role == "vendor":
        if not user.vendor_id:
            return []
        query = query.filter(Quotation.vendor_id == user.vendor_id)
    if rfq_id:
        query = query.filter(Quotation.rfq_id == rfq_id)
    return [_serialize_quote(q) for q in query.order_by(Quotation.created_at.desc()).all()]


@router.get("/{quotation_id}")
def get_quotation(
    quotation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quotation not found.")
    if user.role == "vendor" and q.vendor_id != user.vendor_id:
        raise HTTPException(status_code=403, detail="Access denied to another vendor's quotation.")
    return _serialize_quote(q, include_fields=True)


@router.get("/{quotation_id}/document")
def serve_quotation_document(
    quotation_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quotation not found.")
    if user.role == "vendor" and q.vendor_id != user.vendor_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    if not q.stored_path or not Path(q.stored_path).exists():
        raise HTTPException(status_code=404, detail="Stored quotation file not available.")
    return FileResponse(
        path=q.stored_path,
        media_type=q.file_mime or "application/pdf",
        filename=q.original_filename or f"{q.quotation_number}.pdf",
        content_disposition_type="inline",
    )


@router.post("/upload", status_code=201)
async def upload_and_extract_quotation(
    rfq_id: int = Form(...),
    vendor_id: int = Form(...),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role == "vendor":
        if user.vendor_id != vendor_id:
            raise HTTPException(status_code=403, detail="Vendors can only upload quotations for their own company.")
        inv = db.query(RFQVendorInvite).filter(RFQVendorInvite.rfq_id == rfq_id, RFQVendorInvite.vendor_id == vendor_id).first()
        if not inv:
            raise HTTPException(status_code=403, detail="Vendor not invited to this RFQ.")
    elif user.role not in {"super_admin", "procurement_officer", "procurement_manager"}:
        raise HTTPException(status_code=403, detail="Insufficient permissions to upload quotations.")

    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    vendor = db.query(Vendor).filter(Vendor.id == vendor_id).first()
    if not rfq or not vendor:
        raise HTTPException(status_code=404, detail="RFQ or Vendor not found.")

    orig, stored_path, sha256, size, mime = await save_upload_secure(file)
    result = extract_structured_quotation(stored_path)
    p = result["parsed"]

    q = Quotation(
        quotation_number=p["quotation_number"] or f"QT-{rfq.id}-{vendor.id}-{datetime.now(timezone.utc).strftime('%H%M%S')}",
        rfq_id=rfq.id,
        vendor_id=vendor.id,
        quotation_date=p["quotation_date"] or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        validity_date=p["validity_date"],
        currency=p["currency"] or "INR",
        material_description=p["material_description"] or rfq.title,
        material_grade=p["material_grade"],
        quantity=p["quantity"],
        unit=p["unit"] or (rfq.lines[0].unit if rfq.lines else "nos"),
        unit_price=p["unit_price"],
        discount_percent=p["discount_percent"] if p["discount_percent"] is not None else Decimal("0"),
        gst_percent=p["gst_percent"],
        freight_cost=p["freight_cost"],
        insurance_cost=p["insurance_cost"],
        packing_cost=p["packing_cost"] if p["packing_cost"] is not None else Decimal("0"),
        delivery_lead_time_days=p["delivery_lead_time_days"],
        payment_terms=p["payment_terms"],
        warranty=p["warranty"],
        certifications_provided=p["certifications_provided"],
        original_filename=orig,
        stored_path=stored_path,
        file_mime=mime,
        file_size_bytes=size,
        sha256_hash=sha256,
        page_count=result["page_count"],
        extraction_method=result["extraction_method"],
        extraction_status="NEEDS_ATTENTION" if (result["missing_fields"] or result["prompt_injection_flagged"]) else "PENDING_REVIEW",
        overall_confidence=result["overall_confidence"],
        missing_fields=result["missing_fields"],
        prompt_injection_flagged=result["prompt_injection_flagged"],
        raw_text_preview=result["raw_text_preview"],
    )
    for fld in result["fields"]:
        q.fields.append(ExtractionField(**fld))

    db.add(q)
    db.flush()
    rfq.lifecycle_stage = max(rfq.lifecycle_stage, 3)
    if rfq.status == "Published":
        rfq.status = "Quotation Received"
    inv = db.query(RFQVendorInvite).filter(RFQVendorInvite.rfq_id == rfq.id, RFQVendorInvite.vendor_id == vendor.id).first()
    if inv:
        inv.status = "QUOTED"
        inv.responded_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        user_id=user.id,
        user_email=user.email,
        user_role=user.role,
        action="QUOTATION_UPLOADED",
        entity_type="quotation",
        entity_id=str(q.id),
        details={"filename": orig, "sha256": sha256[:16], "method": result["extraction_method"]},
    )
    db.commit()
    return _serialize_quote(q, include_fields=True)


@router.patch("/{quotation_id}/fields")
def correct_extraction_field(
    quotation_id: int,
    payload: FieldCorrectionIn,
    user: User = Depends(require_permission("extraction:write")),
    db: Session = Depends(get_db),
):
    q = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quotation not found.")

    field = db.query(ExtractionField).filter(ExtractionField.quotation_id == q.id, ExtractionField.field_key == payload.field_key).first()
    if not field:
        raise HTTPException(status_code=404, detail=f"Field '{payload.field_key}' not found on quotation.")

    orig_val = field.current_value
    field.current_value = payload.corrected_value
    field.status = "CORRECTED"
    field.validation_message = f"Manually corrected by {user.full_name}"
    field.confidence = 1.0

    # Sync back to parent Quotation column
    fk = payload.field_key
    if fk in {"quotation_number", "quotation_date", "validity_date", "material_description", "material_grade", "unit", "currency", "payment_terms", "warranty"}:
        setattr(q, fk, payload.corrected_value)
    elif fk in {"quantity", "unit_price", "discount_percent", "gst_percent", "freight_cost", "insurance_cost", "packing_cost"}:
        setattr(q, fk, to_decimal(payload.corrected_value))
    elif fk == "delivery_lead_time_days":
        try:
            q.delivery_lead_time_days = int(float(payload.corrected_value))
        except ValueError:
            pass
    elif fk == "certifications":
        q.certifications_provided = [c.strip() for c in payload.corrected_value.split(",") if c.strip()]

    # Recompute missing list
    q.missing_fields = [m for m in (q.missing_fields or []) if m != fk or not payload.corrected_value]

    db.add(
        ExtractionCorrection(
            quotation_id=q.id,
            field_key=fk,
            original_value=orig_val,
            corrected_value=payload.corrected_value,
            reviewer_name=user.full_name,
            reviewer_email=user.email,
            reason=payload.reason,
        )
    )
    record_audit_log(
        db,
        user_id=user.id,
        user_email=user.email,
        user_role=user.role,
        action="EXTRACTION_FIELD_CORRECTED",
        entity_type="quotation",
        entity_id=str(q.id),
        details={"field": fk, "from": orig_val, "to": payload.corrected_value},
    )
    db.commit()
    return _serialize_quote(q, include_fields=True)


@router.post("/{quotation_id}/verify")
def verify_quotation(
    quotation_id: int,
    payload: QuotationVerifyIn,
    user: User = Depends(require_permission("extraction:write")),
    db: Session = Depends(get_db),
):
    q = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quotation not found.")
    q.extraction_status = "VERIFIED"
    q.verified_by = user.full_name
    q.verified_at = datetime.now(timezone.utc)
    for f in q.fields:
        if f.current_value and f.status == "NEEDS_REVIEW":
            f.status = "VERIFIED"
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="QUOTATION_VERIFIED", entity_type="quotation", entity_id=str(q.id), details={"notes": payload.notes})
    db.commit()
    return _serialize_quote(q, include_fields=True)
