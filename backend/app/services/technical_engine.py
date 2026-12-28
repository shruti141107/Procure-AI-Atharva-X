from __future__ import annotations

import re
from typing import Any

from app.models import RFQ, Quotation, TechnicalException


def _extract_number(val: Any) -> float | None:
    if val is None:
        return None
    m = re.search(r"[-+]?\d*\.?\d+", str(val).replace(",", ""))
    if not m:
        return None
    try:
        return float(m.group(0))
    except Exception:
        return None


def _norm_text(val: Any) -> str:
    return re.sub(r"\s+", " ", str(val or "").strip().lower())


def _token_overlap(required: str, offered: str) -> float:
    req_tokens = set(re.findall(r"[a-z0-9]+", required.lower()))
    off_tokens = set(re.findall(r"[a-z0-9]+", offered.lower()))
    if not req_tokens:
        return 1.0
    return len(req_tokens & off_tokens) / len(req_tokens)


def evaluate_technical_compliance(
    rfq: RFQ,
    quotation: Quotation,
    exceptions: list[TechnicalException] | None = None,
) -> dict[str, Any]:
    """Deterministic hybrid technical compliance engine.
    Semantic overlap only aids evidence lookup — never overrides mandatory numerical/grade/cert rules.
    """
    checks: list[dict[str, Any]] = []
    req_specs: dict[str, Any] = rfq.technical_specifications or {}
    off_specs: dict[str, Any] = quotation.technical_specs_offered or {}

    resolved_map = {e.spec_key: e for e in (exceptions or [])}

    def add_check(
        spec_key: str,
        label: str,
        required: Any,
        offered: Any,
        status: str,
        deviation: str,
        evidence: str,
        mandatory: bool = True,
    ):
        exc = resolved_map.get(spec_key)
        resolved_note = ""
        if exc:
            if exc.resolution in {"ACCEPTED_DEVIATION", "WAIVED_WITH_CONDITION"}:
                status = "COMPLIANT"
                resolved_note = f"Resolved ({exc.resolution}) by {exc.resolved_by}: {exc.reason}"
            else:
                status = "NON_COMPLIANT"
                resolved_note = f"Rejection upheld by {exc.resolved_by}: {exc.reason}"
        checks.append(
            {
                "spec_key": spec_key,
                "label": label,
                "required": str(required) if required not in (None, "") else "Not specified",
                "offered": str(offered) if offered not in (None, "") else "Missing",
                "status": status,
                "deviation": deviation,
                "evidence": resolved_note or evidence,
                "mandatory": mandatory,
            }
        )

    # 1. Material Grade (mandatory exact / normalized match)
    req_grade = req_specs.get("material_grade") or (rfq.material.material_grade if rfq.material else "")
    off_grade = quotation.material_grade or off_specs.get("material_grade") or ""
    if req_grade:
        if not off_grade:
            add_check("material_grade", "Material Grade", req_grade, "", "MISSING_EVIDENCE", "Not provided", "Grade missing in quotation")
        elif _norm_text(req_grade) == _norm_text(off_grade) or _norm_text(req_grade) in _norm_text(off_grade):
            add_check("material_grade", "Material Grade", req_grade, off_grade, "COMPLIANT", "Exact match", f"Matches required grade {req_grade}")
        else:
            add_check("material_grade", "Material Grade", req_grade, off_grade, "NON_COMPLIANT", f"Offered '{off_grade}' vs required '{req_grade}'", "Mandatory steel/material grade mismatch")

    # 2. Numerical / Dimensional / Mechanical checks
    for key, req_val in req_specs.items():
        if key == "material_grade":
            continue
        label = key.replace("_", " ").title()
        off_val = off_specs.get(key)
        if off_val in (None, ""):
            add_check(key, label, req_val, "", "MISSING_EVIDENCE", "No evidence submitted", f"Quotation omits {label}")
            continue

        req_num = _extract_number(req_val)
        off_num = _extract_number(off_val)

        if req_num is not None and off_num is not None and any(k in key.lower() for k in ("thickness", "diameter", "tensile", "yield", "elongation", "load", "weight", "length", "width", "hardness", "pressure")):
            # Handle min requirements like "min 410 MPa" or tolerance "±0.5"
            req_str = str(req_val).lower()
            if "min" in req_str or "≥" in req_str or ">=" in req_str:
                if off_num >= req_num:
                    add_check(key, label, req_val, off_val, "COMPLIANT", f"+{round(off_num - req_num, 2)} above min", f"Meets minimum threshold ({off_num} >= {req_num})")
                else:
                    add_check(key, label, req_val, off_val, "NON_COMPLIANT", f"{round(off_num - req_num, 2)} below min", f"Below required minimum ({off_num} < {req_num})")
            elif "max" in req_str or "≤" in req_str or "<=" in req_str:
                if off_num <= req_num:
                    add_check(key, label, req_val, off_val, "COMPLIANT", "Within max limit", f"Satisfies maximum ({off_num} <= {req_num})")
                else:
                    add_check(key, label, req_val, off_val, "NON_COMPLIANT", f"+{round(off_num - req_num, 2)} over max", f"Exceeds maximum limit ({off_num} > {req_num})")
            else:
                tol = max(abs(req_num) * 0.02, 0.5)  # Default ±2% engineering check
                diff = round(off_num - req_num, 3)
                if abs(diff) <= tol:
                    add_check(key, label, req_val, off_val, "COMPLIANT", f"{diff:+g}" if diff else "Exact", "Within ±2% nominal tolerance")
                else:
                    add_check(key, label, req_val, off_val, "NON_COMPLIANT", f"{diff:+g} (outside ±{round(tol,2)})", "Exceeds nominal dimensional tolerance")
        else:
            # Exact / semantic support check
            if _norm_text(req_val) == _norm_text(off_val):
                add_check(key, label, req_val, off_val, "COMPLIANT", "Exact match", "Direct specification match")
            else:
                overlap = _token_overlap(str(req_val), str(off_val))
                if overlap >= 0.7:
                    add_check(key, label, req_val, off_val, "REVIEW_REQUIRED", "Equivalent phrasing", f"Semantic token overlap {round(overlap*100)}% — engineer review advised")
                else:
                    add_check(key, label, req_val, off_val, "NON_COMPLIANT", "Specification mismatch", f"Low alignment ({round(overlap*100)}%) against requirement")

    # 3. Required Certifications (mandatory — never waived by AI similarity)
    req_certs = rfq.required_certificates or []
    prov_certs_norm = [_norm_text(c) for c in (quotation.certifications_provided or [])]
    for cert in req_certs:
        cn = _norm_text(cert)
        matched = any(cn in p or p in cn or _token_overlap(cert, p) >= 0.8 for p in prov_certs_norm)
        spec_key = f"cert_{re.sub(r'[^a-z0-9]+', '_', cn)[:32]}"
        if matched:
            add_check(spec_key, f"Cert: {cert}", cert, cert, "COMPLIANT", "Provided", "Certificate listed in quotation submission")
        else:
            add_check(spec_key, f"Cert: {cert}", cert, "", "MISSING_EVIDENCE", "Certificate absent", f"Mandatory certificate '{cert}' missing")

    total = len(checks)
    passed = sum(1 for c in checks if c["status"] == "COMPLIANT")
    non_compliant = [c for c in checks if c["status"] == "NON_COMPLIANT"]
    missing = [c for c in checks if c["status"] == "MISSING_EVIDENCE"]
    review = [c for c in checks if c["status"] == "REVIEW_REQUIRED"]

    if non_compliant:
        overall = "NON_COMPLIANT"
        reason = "; ".join(f"{c['label']}: {c['deviation']}" for c in non_compliant[:3])
    elif missing:
        overall = "MISSING_EVIDENCE"
        reason = "; ".join(f"{c['label']} missing" for c in missing[:3])
    elif review:
        overall = "REVIEW_REQUIRED"
        reason = "; ".join(f"{c['label']} needs engineer review" for c in review[:2])
    else:
        overall = "COMPLIANT"
        reason = ""

    score = round((passed / max(total, 1)) * 100, 1) if total else 100.0
    return {
        "overall_status": overall,
        "compliance_score": score,
        "passed_checks": passed,
        "total_checks": total,
        "checks": checks,
        "rejection_reason": reason,
    }
