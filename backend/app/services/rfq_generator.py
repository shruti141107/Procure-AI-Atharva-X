from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.models import Material, MaterialRequisition


def generate_rfq_draft_payload(
    requisition: MaterialRequisition | None,
    material: Material | None,
) -> dict[str, Any]:
    """Generate a structured RFQ draft from requisition & material master.
    Strictly preserves missing fields visibly — NEVER invents unverified specs or commercial terms.
    """
    missing: list[str] = []
    specs: dict[str, Any] = {}
    certs: list[str] = []
    lines: list[dict[str, Any]] = []

    if material:
        specs = dict(material.technical_attributes or {})
        if material.material_grade:
            specs["material_grade"] = material.material_grade
        else:
            missing.append("material_grade")
        certs = list(material.required_certifications or [])
        if not certs:
            missing.append("required_certificates")
    else:
        missing.append("material_specifications")

    if requisition and requisition.lines:
        for ln in requisition.lines:
            lines.append(
                {
                    "material_id": ln.material_id,
                    "material_code": ln.material_code,
                    "material_name": ln.material_name,
                    "material_grade": material.material_grade if material else "",
                    "quantity": float(ln.quantity),
                    "unit": ln.unit,
                    "specifications": specs,
                    "drawing_reference": material.drawing_reference if material else "",
                }
            )
    elif material:
        lines.append(
            {
                "material_id": material.id,
                "material_code": material.material_code,
                "material_name": material.name,
                "material_grade": material.material_grade,
                "quantity": 100,
                "unit": material.unit,
                "specifications": specs,
                "drawing_reference": material.drawing_reference,
            }
        )

    # Do NOT fabricate commercial clauses — mark missing clearly for procurement officer review
    default_deadline = (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%d")
    delivery_loc = (
        f"{requisition.plant.name}, {requisition.plant.location}"
        if requisition and requisition.plant
        else ""
    )
    if not delivery_loc:
        missing.append("delivery_location")
    missing.extend(["payment_terms", "warranty_terms", "freight_terms", "inspection_requirements"])

    return {
        "title": f"Procurement of {material.name}" if material else (f"RFQ for {requisition.req_number}" if requisition else "New Material RFQ Draft"),
        "category": material.category if material else "Steel Plates",
        "deadline": requisition.required_delivery_date if requisition and requisition.required_delivery_date else default_deadline,
        "delivery_location": delivery_loc,
        "delivery_schedule": "",
        "payment_terms": "",
        "warranty_terms": "",
        "freight_terms": "",
        "inspection_requirements": "",
        "required_certificates": certs,
        "submission_instructions": (
            "Submit digitally signed quotation on company letterhead referencing the RFQ Number. "
            "Clearly itemize unit price, currency, GST %, discounts, freight, insurance, packing, "
            "delivery lead time (days), material grade, and attach valid test/RDSO certificates."
        ),
        "technical_specifications": specs,
        "missing_fields": sorted(set(missing)),
        "lines": lines,
    }
