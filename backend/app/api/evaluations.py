from __future__ import annotations

from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.core.formatting import format_inr, format_inr_compact
from app.core.security import record_audit_log
from app.models import (
    RFQ,
    ApprovalRequest,
    CommercialEvaluation,
    Quotation,
    Recommendation,
    ScoringConfig,
    TechnicalEvaluation,
    TechnicalException,
    User,
    Vendor,
    VendorRanking,
)
from app.schemas import ExceptionResolveIn, ScoringWeightsIn
from app.services.commercial_engine import calculate_commercial_evaluation
from app.services.ranking_engine import compute_vendor_rankings
from app.services.report_service import build_comparative_pdf, build_comparative_xlsx
from app.services.technical_engine import evaluate_technical_compliance

router = APIRouter(prefix="/api/evaluations", tags=["Technical, Commercial & Ranking"])


def _recompute_rfq_evaluations(db: Session, rfq: RFQ) -> None:
    quotes = db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()
    for q in quotes:
        existing_tech = db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id, TechnicalEvaluation.quotation_id == q.id).first()
        excs = db.query(TechnicalException).filter(TechnicalException.evaluation_id == existing_tech.id).all() if existing_tech else []
        tres = evaluate_technical_compliance(rfq, q, excs)
        if existing_tech:
            existing_tech.overall_status = tres["overall_status"]
            existing_tech.compliance_score = tres["compliance_score"]
            existing_tech.passed_checks = tres["passed_checks"]
            existing_tech.total_checks = tres["total_checks"]
            existing_tech.checks_json = tres["checks"]
            existing_tech.rejection_reason = tres["rejection_reason"]
        else:
            db.add(
                TechnicalEvaluation(
                    rfq_id=rfq.id,
                    quotation_id=q.id,
                    vendor_id=q.vendor_id,
                    overall_status=tres["overall_status"],
                    compliance_score=tres["compliance_score"],
                    passed_checks=tres["passed_checks"],
                    total_checks=tres["total_checks"],
                    checks_json=tres["checks"],
                    rejection_reason=tres["rejection_reason"],
                )
            )

        cres = calculate_commercial_evaluation(db, rfq, q)
        existing_comm = db.query(CommercialEvaluation).filter(CommercialEvaluation.rfq_id == rfq.id, CommercialEvaluation.quotation_id == q.id).first()
        if existing_comm:
            for k, v in cres.items():
                if k == "issues":
                    existing_comm.issues_json = v
                else:
                    setattr(existing_comm, k, v)
        else:
            issues = cres.pop("issues")
            db.add(CommercialEvaluation(rfq_id=rfq.id, quotation_id=q.id, vendor_id=q.vendor_id, issues_json=issues, **cres))

    db.flush()
    _recompute_rankings_for_rfq(db, rfq)
    rfq.lifecycle_stage = max(rfq.lifecycle_stage, 6)
    db.commit()


def _recompute_rankings_for_rfq(
    db: Session,
    rfq: RFQ,
    weights: tuple[float, float, float, float] | None = None,
    config_id: int | None = None,
) -> list[dict[str, Any]]:
    if weights is None:
        cfg = (
            db.query(ScoringConfig)
            .filter((ScoringConfig.rfq_id == rfq.id) | (ScoringConfig.rfq_id.is_(None)))
            .order_by(ScoringConfig.rfq_id.desc(), ScoringConfig.id.desc())
            .first()
        )
        if cfg:
            weights = (cfg.cost_weight, cfg.delivery_weight, cfg.quality_weight, cfg.reliability_weight)
            config_id = cfg.id
        else:
            weights = (40.0, 25.0, 20.0, 15.0)

    quotes = db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()
    techs = {t.quotation_id: t for t in db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id).all()}
    comms = {c.quotation_id: c for c in db.query(CommercialEvaluation).filter(CommercialEvaluation.rfq_id == rfq.id).all()}
    vendors = {v.id: v for v in db.query(Vendor).all()}

    entries = []
    for q in quotes:
        v = vendors.get(q.vendor_id)
        t = techs.get(q.id)
        c = comms.get(q.id)
        if not v:
            continue
        entries.append(
            {
                "rfq_id": rfq.id,
                "quotation_id": q.id,
                "quotation_number": q.quotation_number,
                "vendor_id": v.id,
                "vendor_name": v.company_name,
                "vendor_code": v.vendor_code,
                "risk_rating": v.risk_rating,
                "technical_status": t.overall_status if t else "REVIEW_REQUIRED",
                "compliance_score": t.compliance_score if t else 0.0,
                "rejection_reason": t.rejection_reason if t else "",
                "total_landed_cost": float(c.total_landed_cost) if c and c.total_landed_cost is not None else None,
                "total_landed_cost_formatted": format_inr_compact(c.total_landed_cost) if c else "—",
                "total_landed_cost_full": format_inr(c.total_landed_cost) if c else "—",
                "delivery_lead_time_days": q.delivery_lead_time_days,
                "quality_score": v.quality_score,
                "reliability_score": v.reliability_score,
                "on_time_delivery_rate": v.on_time_delivery_rate,
            }
        )

    ranked = compute_vendor_rankings(
        entries,
        cost_weight=weights[0],
        delivery_weight=weights[1],
        quality_weight=weights[2],
        reliability_weight=weights[3],
    )

    if config_id is not None or weights == (40.0, 25.0, 20.0, 15.0):
        db.query(VendorRanking).filter(VendorRanking.rfq_id == rfq.id).delete()
        for item in ranked:
            db.add(
                VendorRanking(
                    rfq_id=rfq.id,
                    quotation_id=item["quotation_id"],
                    vendor_id=item["vendor_id"],
                    scoring_config_id=config_id,
                    rank=item["rank"],
                    eligible=item["eligible"],
                    ineligible_reason=item["ineligible_reason"],
                    cost_score=item["cost_score"],
                    delivery_score=item["delivery_score"],
                    quality_score=item["quality_score"],
                    reliability_score=item["reliability_score"],
                    final_score=item["final_score"],
                    explanation=item["explanation"],
                )
            )
    return ranked


@router.post("/rfq/{rfq_id}/run")
def run_all_evaluations(
    rfq_id: int,
    user: User = Depends(require_permission("technical:read")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    _recompute_rfq_evaluations(db, rfq)
    return {"message": f"Technical, commercial, and ranking evaluations refreshed for {rfq.rfq_number}."}


@router.get("/rfq/{rfq_id}/technical")
def get_technical_matrix(
    rfq_id: int,
    user: User = Depends(require_permission("technical:read")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    evals = db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id).all()
    if not evals and rfq.quotations:
        _recompute_rfq_evaluations(db, rfq)
        evals = db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id).all()

    vendors = {v.id: v for v in db.query(Vendor).all()}
    quotes = {q.id: q for q in db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()}

    # Build unified matrix rows keyed by spec_key
    spec_rows: dict[str, dict[str, Any]] = {}
    vendor_cols = []
    for ev in evals:
        v = vendors.get(ev.vendor_id)
        q = quotes.get(ev.quotation_id)
        excs = db.query(TechnicalException).filter(TechnicalException.evaluation_id == ev.id).all()
        vendor_cols.append(
            {
                "evaluation_id": ev.id,
                "quotation_id": ev.quotation_id,
                "quotation_number": q.quotation_number if q else "",
                "vendor_id": ev.vendor_id,
                "vendor_name": v.company_name if v else str(ev.vendor_id),
                "overall_status": ev.overall_status,
                "compliance_score": ev.compliance_score,
                "passed_checks": ev.passed_checks,
                "total_checks": ev.total_checks,
                "rejection_reason": ev.rejection_reason,
                "exceptions": [
                    {
                        "id": e.id,
                        "spec_key": e.spec_key,
                        "resolution": e.resolution,
                        "reason": e.reason,
                        "evidence": e.evidence,
                        "resolved_by": e.resolved_by,
                        "resolved_at": e.resolved_at.isoformat(),
                    }
                    for e in excs
                ],
            }
        )
        for chk in ev.checks_json or []:
            sk = chk["spec_key"]
            if sk not in spec_rows:
                spec_rows[sk] = {"spec_key": sk, "label": chk["label"], "required": chk["required"], "offers": {}}
            spec_rows[sk]["offers"][str(ev.vendor_id)] = {
                "offered": chk["offered"],
                "status": chk["status"],
                "deviation": chk["deviation"],
                "evidence": chk["evidence"],
            }

    return {
        "rfq_id": rfq.id,
        "rfq_number": rfq.rfq_number,
        "title": rfq.title,
        "vendors": vendor_cols,
        "matrix": list(spec_rows.values()),
    }


@router.post("/technical/{evaluation_id}/exceptions")
def resolve_technical_exception(
    evaluation_id: int,
    payload: ExceptionResolveIn,
    user: User = Depends(require_permission("technical:resolve_exception")),
    db: Session = Depends(get_db),
):
    ev = db.query(TechnicalEvaluation).filter(TechnicalEvaluation.id == evaluation_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Technical evaluation not found.")
    exc = TechnicalException(
        evaluation_id=ev.id,
        rfq_id=ev.rfq_id,
        spec_key=payload.spec_key,
        resolution=payload.resolution,
        reason=payload.reason,
        evidence=payload.evidence,
        resolved_by=user.full_name,
    )
    db.add(exc)
    db.flush()
    rfq = db.query(RFQ).filter(RFQ.id == ev.rfq_id).first()
    if rfq:
        _recompute_rfq_evaluations(db, rfq)
    record_audit_log(
        db,
        user_id=user.id,
        user_email=user.email,
        user_role=user.role,
        action="TECH_EXCEPTION_RESOLVED",
        entity_type="technical_evaluation",
        entity_id=str(ev.id),
        details={"spec_key": payload.spec_key, "resolution": payload.resolution, "reason": payload.reason},
    )
    db.commit()
    return {"message": "Technical exception recorded and evaluation updated."}


@router.get("/rfq/{rfq_id}/commercial")
def get_commercial_statement(
    rfq_id: int,
    user: User = Depends(require_permission("commercial:read")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    comms = db.query(CommercialEvaluation).filter(CommercialEvaluation.rfq_id == rfq.id).all()
    if not comms and rfq.quotations:
        _recompute_rfq_evaluations(db, rfq)
        comms = db.query(CommercialEvaluation).filter(CommercialEvaluation.rfq_id == rfq.id).all()

    techs = {t.quotation_id: t for t in db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id).all()}
    rankings = {r.quotation_id: r for r in db.query(VendorRanking).filter(VendorRanking.rfq_id == rfq.id).all()}
    vendors = {v.id: v for v in db.query(Vendor).all()}
    quotes = {q.id: q for q in db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()}

    eligible_costs = [
        c.total_landed_cost
        for c in comms
        if c.total_landed_cost is not None
        and techs.get(c.quotation_id)
        and techs[c.quotation_id].overall_status not in {"NON_COMPLIANT", "MISSING_EVIDENCE"}
    ]
    lowest_eligible = min(eligible_costs) if eligible_costs else None

    items = []
    for c in comms:
        v = vendors.get(c.vendor_id)
        q = quotes.get(c.quotation_id)
        t = techs.get(c.quotation_id)
        rk = rankings.get(c.quotation_id)
        diff = (c.total_landed_cost - lowest_eligible) if (c.total_landed_cost is not None and lowest_eligible is not None) else None
        diff_pct = float(diff / lowest_eligible * 100) if (diff is not None and lowest_eligible and lowest_eligible > 0) else None
        items.append(
            {
                "quotation_id": c.quotation_id,
                "quotation_number": q.quotation_number if q else "",
                "vendor_id": c.vendor_id,
                "vendor_name": v.company_name if v else "",
                "vendor_code": v.vendor_code if v else "",
                "technical_status": t.overall_status if t else "REVIEW_REQUIRED",
                "rejection_reason": t.rejection_reason if t else "",
                "currency_original": c.currency_original,
                "exchange_rate_used": float(c.exchange_rate_used),
                "exchange_rate_source": c.exchange_rate_source,
                "exchange_rate_date": c.exchange_rate_date,
                "normalized_quantity": float(c.normalized_quantity),
                "normalized_unit": c.normalized_unit,
                "basic_material_cost": float(c.basic_material_cost),
                "basic_formatted": format_inr(c.basic_material_cost),
                "discount_amount": float(c.discount_amount),
                "discount_formatted": format_inr(c.discount_amount),
                "net_material_cost": float(c.net_material_cost),
                "net_formatted": format_inr(c.net_material_cost),
                "tax_amount": float(c.tax_amount),
                "tax_formatted": format_inr(c.tax_amount),
                "freight_cost": float(c.freight_cost),
                "freight_formatted": format_inr(c.freight_cost),
                "insurance_cost": float(c.insurance_cost),
                "insurance_formatted": format_inr(c.insurance_cost),
                "packing_cost": float(c.packing_cost),
                "additional_charges": float(c.additional_charges),
                "total_landed_cost": float(c.total_landed_cost) if c.total_landed_cost is not None else None,
                "total_formatted": format_inr(c.total_landed_cost),
                "total_compact": format_inr_compact(c.total_landed_cost),
                "landed_cost_per_unit": float(c.landed_cost_per_unit) if c.landed_cost_per_unit is not None else None,
                "unit_formatted": format_inr(c.landed_cost_per_unit, decimals=2),
                "diff_from_l1": float(diff) if diff is not None else None,
                "diff_from_l1_formatted": format_inr_compact(diff) if diff is not None else "—",
                "diff_pct": round(diff_pct, 2) if diff_pct is not None else None,
                "delivery_lead_time_days": q.delivery_lead_time_days if q else None,
                "payment_terms": q.payment_terms if q else "",
                "warranty": q.warranty if q else "",
                "calculation_valid": c.calculation_valid,
                "issues": c.issues_json or [],
                "rank": rk.rank if rk else None,
                "final_score": rk.final_score if rk else 0.0,
                "is_recommended": bool(rk and rk.rank == 1),
            }
        )

    items.sort(key=lambda x: (0 if x["is_recommended"] else 1, x["total_landed_cost"] if x["total_landed_cost"] is not None else 9e18))
    return {
        "rfq_id": rfq.id,
        "rfq_number": rfq.rfq_number,
        "title": rfq.title,
        "lowest_eligible_cost": float(lowest_eligible) if lowest_eligible is not None else None,
        "lowest_eligible_formatted": format_inr(lowest_eligible),
        "vendors": items,
    }


@router.get("/rfq/{rfq_id}/commercial/export/{fmt}")
def export_commercial_statement(
    rfq_id: int,
    fmt: str,
    user: User = Depends(require_permission("reports:export")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    comms = db.query(CommercialEvaluation).filter(CommercialEvaluation.rfq_id == rfq.id).all()
    techs = {t.quotation_id: t for t in db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id).all()}
    rankings = {r.quotation_id: r for r in db.query(VendorRanking).filter(VendorRanking.rfq_id == rfq.id).all()}
    vendors = {v.id: v for v in db.query(Vendor).all()}
    quotes = {q.id: q for q in db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()}

    if fmt == "pdf":
        data = build_comparative_pdf(rfq, comms, techs, rankings, vendors, quotes)
        return Response(content=data, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={rfq.rfq_number}_Comparative.pdf"})
    if fmt == "xlsx":
        data = build_comparative_xlsx(rfq, comms, techs, rankings, vendors, quotes)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={rfq.rfq_number}_Comparative.xlsx"},
        )
    raise HTTPException(status_code=400, detail="Unsupported format. Use 'pdf' or 'xlsx'.")


@router.get("/rfq/{rfq_id}/rankings")
def get_rankings(
    rfq_id: int,
    user: User = Depends(require_permission("ranking:read")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    cfg = (
        db.query(ScoringConfig)
        .filter((ScoringConfig.rfq_id == rfq.id) | (ScoringConfig.rfq_id.is_(None)))
        .order_by(ScoringConfig.rfq_id.desc(), ScoringConfig.id.desc())
        .first()
    )
    weights = (cfg.cost_weight, cfg.delivery_weight, cfg.quality_weight, cfg.reliability_weight) if cfg else (40.0, 25.0, 20.0, 15.0)
    ranked = _recompute_rankings_for_rfq(db, rfq, weights=weights)
    db.commit()
    return {
        "rfq_id": rfq.id,
        "rfq_number": rfq.rfq_number,
        "title": rfq.title,
        "weights": {
            "cost_weight": weights[0],
            "delivery_weight": weights[1],
            "quality_weight": weights[2],
            "reliability_weight": weights[3],
            "policy_name": cfg.name if cfg else "Standard Rolling Stock Policy",
        },
        "rankings": ranked,
    }


@router.post("/rfq/{rfq_id}/rankings/simulate")
def simulate_what_if(
    rfq_id: int,
    payload: ScoringWeightsIn,
    user: User = Depends(require_permission("ranking:read")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    # Compare against baseline saved rankings
    base_map = {r.quotation_id: r for r in db.query(VendorRanking).filter(VendorRanking.rfq_id == rfq.id).all()}
    sim_results = _recompute_rankings_for_rfq(
        db,
        rfq,
        weights=(payload.cost_weight, payload.delivery_weight, payload.quality_weight, payload.reliability_weight),
        config_id=None,
    )
    db.rollback()  # Simulation must not persist until explicitly saved
    for item in sim_results:
        prev = base_map.get(item["quotation_id"])
        item["previous_rank"] = prev.rank if prev else None
        item["previous_score"] = prev.final_score if prev else 0.0
        item["score_delta"] = round(item["final_score"] - (prev.final_score if prev else 0.0), 2)
    return {"weights": payload.model_dump(), "rankings": sim_results}


@router.post("/rfq/{rfq_id}/rankings/save-config")
def save_scoring_config(
    rfq_id: int,
    payload: ScoringWeightsIn,
    user: User = Depends(require_permission("ranking:save_config")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    cfg = ScoringConfig(
        name=payload.name,
        rfq_id=rfq.id,
        cost_weight=payload.cost_weight,
        delivery_weight=payload.delivery_weight,
        quality_weight=payload.quality_weight,
        reliability_weight=payload.reliability_weight,
        is_active=True,
        saved_by=user.full_name,
    )
    db.add(cfg)
    db.flush()
    ranked = _recompute_rankings_for_rfq(
        db, rfq, weights=(payload.cost_weight, payload.delivery_weight, payload.quality_weight, payload.reliability_weight), config_id=cfg.id
    )
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="SCORING_POLICY_SAVED", entity_type="rfq", entity_id=str(rfq.id), details=payload.model_dump())
    db.commit()
    return {"message": "Scoring policy saved and official rankings updated.", "rankings": ranked}


@router.post("/rfq/{rfq_id}/submit-recommendation")
def submit_award_recommendation(
    rfq_id: int,
    user: User = Depends(require_permission("ranking:read")),
    db: Session = Depends(get_db),
):
    rfq = db.query(RFQ).filter(RFQ.id == rfq_id).first()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found.")
    top = db.query(VendorRanking).filter(VendorRanking.rfq_id == rfq.id, VendorRanking.rank == 1).first()
    if not top:
        raise HTTPException(status_code=400, detail="No eligible top-ranked vendor available for recommendation.")
    vendor = db.query(Vendor).filter(Vendor.id == top.vendor_id).first()
    comm = db.query(CommercialEvaluation).filter(CommercialEvaluation.quotation_id == top.quotation_id).first()
    val = comm.total_landed_cost if comm and comm.total_landed_cost else Decimal("0")
    savings = max(Decimal("0"), (rfq.estimated_value or Decimal("0")) - val)

    rec = Recommendation(
        rfq_id=rfq.id,
        recommended_vendor_id=top.vendor_id,
        recommended_quotation_id=top.quotation_id,
        final_score=top.final_score,
        recommended_value=val,
        estimated_savings=savings,
        rationale=top.explanation,
        evidence_summary=[
            f"Final Weighted Score: {top.final_score:.2f}/100",
            f"Landed Cost: {format_inr_compact(val)}",
            f"Estimated Savings vs Budget: {format_inr_compact(savings)}",
        ],
        status="PENDING_APPROVAL",
        created_by=user.full_name,
    )
    db.add(rec)
    db.flush()
    db.add(
        ApprovalRequest(
            rfq_id=rfq.id,
            recommendation_id=rec.id,
            approval_type="AWARD_RECOMMENDATION",
            title=f"Award Approval: {rfq.rfq_number} → {vendor.company_name if vendor else top.vendor_id}",
            summary=top.explanation,
            value_inr=val,
            status="PENDING",
            requested_by=user.full_name,
        )
    )
    rfq.status = "Recommendation Ready"
    rfq.lifecycle_stage = 6
    record_audit_log(db, user_id=user.id, user_email=user.email, user_role=user.role, action="RECOMMENDATION_SUBMITTED", entity_type="recommendation", entity_id=str(rec.id))
    db.commit()
    return {"message": "Recommendation submitted to Approval Center.", "recommendation_id": rec.id}
