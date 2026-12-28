from __future__ import annotations

import io
import uuid
from decimal import Decimal
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.core.formatting import format_inr, to_decimal
from app.core.security import record_audit_log, sha256_bytes
from app.models import BOMUpload, Material, MaterialRequisition, Plant, RequisitionLine, User
from app.schemas import MaterialCreate, MaterialUpdate, RequisitionCreate
from app.services.report_service import build_bom_template_xlsx

router = APIRouter(prefix="/api", tags=["Materials, Requisitions & BOM"])


def _serialize_material(m: Material) -> dict[str, Any]:
    return {
        "id": m.id,
        "material_code": m.material_code,
        "name": m.name,
        "category": m.category,
        "description": m.description,
        "unit": m.unit,
        "material_grade": m.material_grade,
        "technical_attributes": m.technical_attributes,
        "tolerances": m.tolerances,
        "required_certifications": m.required_certifications,
        "drawing_reference": m.drawing_reference,
        "preferred_supplier_ids": m.preferred_supplier_ids,
        "estimated_unit_cost": float(m.estimated_unit_cost),
        "estimated_unit_cost_formatted": format_inr(m.estimated_unit_cost),
        "currency": m.currency,
        "hsn_code": m.hsn_code,
        "default_gst_percent": float(m.default_gst_percent),
        "status": m.status,
    }


@router.get("/materials")
def list_materials(
    category: str | None = None,
    q: str | None = None,
    user: User = Depends(require_permission("materials:read")),
    db: Session = Depends(get_db),
):
    query = db.query(Material)
    if category:
        query = query.filter(Material.category == category)
    if q:
        like = f"%{q}%"
        query = query.filter((Material.name.ilike(like)) | (Material.material_code.ilike(like)) | (Material.material_grade.ilike(like)))
    return [_serialize_material(m) for m in query.order_by(Material.material_code.asc()).all()]


@router.post("/materials", status_code=201)
def create_material(
    payload: MaterialCreate,
    user: User = Depends(require_permission("materials:write")),
    db: Session = Depends(get_db),
):
    if db.query(Material).filter(Material.material_code == payload.material_code).first():
        raise HTTPException(status_code=409, detail="Material code already exists.")
    m = Material(**payload.model_dump())
    db.add(m)
    db.flush()
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="MATERIAL_CREATED", entity_type="material", entity_id=str(m.id), details={"code": m.material_code})
    db.commit()
    return _serialize_material(m)


@router.patch("/materials/{material_id}")
def update_material(
    material_id: int,
    payload: MaterialUpdate,
    user: User = Depends(require_permission("materials:write")),
    db: Session = Depends(get_db),
):
    m = db.query(Material).filter(Material.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Material not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(m, k, v)
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="MATERIAL_UPDATED", entity_type="material", entity_id=str(m.id))
    db.commit()
    return _serialize_material(m)


@router.delete("/materials/{material_id}")
def delete_material(
    material_id: int,
    user: User = Depends(require_permission("materials:write")),
    db: Session = Depends(get_db),
):
    m = db.query(Material).filter(Material.id == material_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Material not found.")
    m.status = "INACTIVE"
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="MATERIAL_DEACTIVATED", entity_type="material", entity_id=str(m.id))
    db.commit()
    return {"message": "Material marked inactive.", "id": material_id}


# --- REQUISITIONS ---
@router.get("/requisitions")
def list_requisitions(
    user: User = Depends(require_permission("requisitions:read")),
    db: Session = Depends(get_db),
):
    reqs = db.query(MaterialRequisition).order_by(MaterialRequisition.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "req_number": r.req_number,
            "department": r.department,
            "plant_id": r.plant_id,
            "plant_name": r.plant.name if r.plant else "HQ",
            "project_number": r.project_number,
            "required_delivery_date": r.required_delivery_date,
            "priority": r.priority,
            "technical_specs": r.technical_specs,
            "estimated_budget": float(r.estimated_budget),
            "estimated_budget_formatted": format_inr(r.estimated_budget),
            "notes": r.notes,
            "bom_filename": r.bom_filename,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
            "lines": [
                {
                    "id": ln.id,
                    "material_id": ln.material_id,
                    "material_code": ln.material_code,
                    "material_name": ln.material_name,
                    "quantity": float(ln.quantity),
                    "unit": ln.unit,
                    "estimated_unit_cost": float(ln.estimated_unit_cost),
                    "technical_notes": ln.technical_notes,
                }
                for ln in r.lines
            ],
        }
        for r in reqs
    ]


@router.post("/requisitions", status_code=201)
def create_requisition(
    payload: RequisitionCreate,
    user: User = Depends(require_permission("requisitions:write")),
    db: Session = Depends(get_db),
):
    req_num = f"MR-2026-{uuid.uuid4().hex[:5].upper()}"
    calc_budget = payload.estimated_budget or sum((ln.quantity * ln.estimated_unit_cost) for ln in payload.lines)
    req = MaterialRequisition(
        req_number=req_num,
        department=payload.department,
        plant_id=payload.plant_id or user.plant_id,
        project_number=payload.project_number,
        required_delivery_date=payload.required_delivery_date,
        priority=payload.priority,
        technical_specs=payload.technical_specs,
        estimated_budget=Decimal(str(calc_budget)),
        notes=payload.notes,
        status="SUBMITTED",
        created_by_id=user.id,
    )
    for ln in payload.lines:
        req.lines.append(RequisitionLine(**ln.model_dump()))
    db.add(req)
    db.flush()
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="REQUISITION_CREATED", entity_type="requisition", entity_id=str(req.id), details={"req_number": req_num})
    db.commit()
    return {"id": req.id, "req_number": req.req_number, "status": req.status, "estimated_budget": float(req.estimated_budget)}


# --- BOM UPLOAD / PREVIEW / COMMIT ---
@router.get("/bom/template")
def download_bom_template():
    data = build_bom_template_xlsx()
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=ProcureAI_BOM_Template.xlsx"},
    )


@router.get("/bom/uploads")
def list_bom_uploads(
    user: User = Depends(require_permission("bom:read")),
    db: Session = Depends(get_db),
):
    uploads = db.query(BOMUpload).order_by(BOMUpload.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "filename": u.filename,
            "file_hash": u.file_hash[:16],
            "project_number": u.project_number,
            "total_rows": u.total_rows,
            "valid_rows": u.valid_rows,
            "duplicate_rows": u.duplicate_rows,
            "error_rows": u.error_rows,
            "status": u.status,
            "rows": u.rows_json,
            "created_at": u.created_at.isoformat(),
        }
        for u in uploads
    ]


@router.post("/bom/preview")
async def preview_bom_upload(
    file: UploadFile = File(...),
    project_number: str = "WGN-BOXNHL-2027",
    user: User = Depends(require_permission("bom:write")),
    db: Session = Depends(get_db),
):
    content = await file.read()
    fname = file.filename or "bom.csv"
    try:
        if fname.lower().endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(content))
        else:
            df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse BOM file: {exc}") from exc

    df = df.fillna("")
    rows_out = []
    seen_codes: set[str] = set()
    valid = dups = errs = 0

    for idx, row in df.iterrows():
        code = str(row.get("material_code", "")).strip()
        name = str(row.get("material_name", "")).strip()
        qty = to_decimal(row.get("quantity"))
        unit = str(row.get("unit", "nos")).strip() or "nos"
        cost = to_decimal(row.get("estimated_unit_cost"), Decimal("0")) or Decimal("0")
        notes = str(row.get("technical_notes", "")).strip()

        issues = []
        status = "VALID"
        if not name:
            issues.append("Missing material_name")
            status = "ERROR"
        if qty is None or qty <= 0:
            issues.append("Quantity must be > 0")
            status = "ERROR"
        if code and code in seen_codes:
            issues.append("Duplicate material_code in upload")
            status = "DUPLICATE" if status != "ERROR" else "ERROR"
            dups += 1
        elif code:
            seen_codes.add(code)

        if status == "VALID":
            valid += 1
        elif status == "ERROR":
            errs += 1

        rows_out.append(
            {
                "row_number": int(idx) + 1,
                "material_code": code,
                "material_name": name,
                "category": str(row.get("category", "Steel Plates")).strip() or "Steel Plates",
                "material_grade": str(row.get("material_grade", "")).strip(),
                "quantity": float(qty) if qty is not None else 0,
                "unit": unit,
                "estimated_unit_cost": float(cost),
                "technical_notes": notes,
                "status": status,
                "issues": issues,
            }
        )

    bom = BOMUpload(
        filename=fname,
        file_hash=sha256_bytes(content),
        project_number=project_number,
        plant_id=user.plant_id,
        total_rows=len(rows_out),
        valid_rows=valid,
        duplicate_rows=dups,
        error_rows=errs,
        status="PREVIEW",
        rows_json=rows_out,
        uploaded_by_id=user.id,
    )
    db.add(bom)
    db.commit()
    return {
        "id": bom.id,
        "filename": bom.filename,
        "project_number": project_number,
        "total_rows": bom.total_rows,
        "valid_rows": valid,
        "duplicate_rows": dups,
        "error_rows": errs,
        "rows": rows_out,
    }


@router.post("/bom/{bom_id}/commit")
def commit_bom_to_requisition(
    bom_id: int,
    user: User = Depends(require_permission("bom:write")),
    db: Session = Depends(get_db),
):
    bom = db.query(BOMUpload).filter(BOMUpload.id == bom_id).first()
    if not bom:
        raise HTTPException(status_code=404, detail="BOM upload not found.")
    valid_rows = [r for r in bom.rows_json if r.get("status") == "VALID"]
    if not valid_rows:
        raise HTTPException(status_code=400, detail="No valid BOM rows available to import.")

    plant = db.query(Plant).first()
    total_budget = sum(Decimal(str(r["quantity"])) * Decimal(str(r["estimated_unit_cost"])) for r in valid_rows)
    req = MaterialRequisition(
        req_number=f"MR-BOM-{uuid.uuid4().hex[:5].upper()}",
        department="Wagon Production Engineering",
        plant_id=bom.plant_id or (plant.id if plant else None),
        project_number=bom.project_number,
        required_delivery_date="2027-02-28",
        priority="HIGH",
        technical_specs=f"Imported from BOM file {bom.filename}",
        estimated_budget=total_budget,
        bom_filename=bom.filename,
        status="SUBMITTED",
        created_by_id=user.id,
    )
    for r in valid_rows:
        mat = db.query(Material).filter(Material.material_code == r["material_code"]).first() if r.get("material_code") else None
        req.lines.append(
            RequisitionLine(
                material_id=mat.id if mat else None,
                material_code=r.get("material_code", ""),
                material_name=r["material_name"],
                quantity=Decimal(str(r["quantity"])),
                unit=r.get("unit", "nos"),
                estimated_unit_cost=Decimal(str(r["estimated_unit_cost"])),
                technical_notes=r.get("technical_notes", ""),
            )
        )
    db.add(req)
    db.flush()
    bom.status = "IMPORTED"
    bom.imported_requisition_id = req.id
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="BOM_IMPORTED", entity_type="bom", entity_id=str(bom.id), details={"req_number": req.req_number, "rows": len(valid_rows)})
    db.commit()
    return {"message": "BOM committed to Material Requisition.", "requisition_id": req.id, "req_number": req.req_number}
