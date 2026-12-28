from __future__ import annotations

from collections import Counter
from decimal import Decimal
from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from app.core.formatting import format_inr_compact
from app.models import RFQ, CommercialEvaluation, Quotation, RiskFlag, Vendor


def run_risk_intelligence_scan(db: Session, *, persist: bool = True) -> list[dict[str, Any]]:
    """Run statistical and rule-based procurement risk detection.
    Never accuses a vendor of fraud solely on statistical anomalies.
    """
    detected: list[dict[str, Any]] = []

    rfqs = db.query(RFQ).all()
    vendors = {v.id: v for v in db.query(Vendor).all()}

    # 1. Price outlier detection (IQR & Z-score) per RFQ
    for rfq in rfqs:
        comms = (
            db.query(CommercialEvaluation)
            .filter(CommercialEvaluation.rfq_id == rfq.id, CommercialEvaluation.total_landed_cost.isnot(None))
            .all()
        )
        costs = [float(c.total_landed_cost) for c in comms if c.total_landed_cost and c.total_landed_cost > 0]
        if len(costs) >= 3:
            arr = np.array(costs, dtype=float)
            mean = float(np.mean(arr))
            std = float(np.std(arr))
            q1, q3 = np.percentile(arr, [25, 75])
            iqr = float(q3 - q1)
            for c in comms:
                val = float(c.total_landed_cost)
                vendor = vendors.get(c.vendor_id)
                vname = vendor.company_name if vendor else f"Vendor #{c.vendor_id}"
                z = (val - mean) / std if std > 1e-6 else 0.0
                if val < (q1 - 1.5 * iqr) or z <= -1.25:
                    detected.append(
                        {
                            "rfq_id": rfq.id,
                            "vendor_id": c.vendor_id,
                            "quotation_id": c.quotation_id,
                            "risk_type": "ABNORMALLY_LOW_QUOTE",
                            "severity": "HIGH",
                            "title": f"Unusually Low Price — {vname}",
                            "reason": f"Landed cost {format_inr_compact(Decimal(str(val)))} is significantly below peer average ({format_inr_compact(Decimal(str(round(mean,2))))}). Statistical anomaly does not imply misconduct but warrants scope verification.",
                            "evidence": f"RFQ {rfq.rfq_number} | Mean: {format_inr_compact(Decimal(str(round(mean,2))))} | Z-score: {z:.2f} | IQR lower fence: {format_inr_compact(Decimal(str(round(q1-1.5*iqr,2))))}",
                            "suggested_action": "Verify material grade, exclusions, freight basis, and capacity to fulfill at quoted rate.",
                            "statistical_metric": f"Z={z:.2f}",
                        }
                    )
                elif val > (q3 + 1.5 * iqr) or z >= 1.25:
                    detected.append(
                        {
                            "rfq_id": rfq.id,
                            "vendor_id": c.vendor_id,
                            "quotation_id": c.quotation_id,
                            "risk_type": "ABNORMALLY_HIGH_QUOTE",
                            "severity": "MEDIUM",
                            "title": f"Above-Market Quotation — {vname}",
                            "reason": f"Landed cost {format_inr_compact(Decimal(str(val)))} exceeds peer RFQ median/mean ({format_inr_compact(Decimal(str(round(mean,2))))}).",
                            "evidence": f"RFQ {rfq.rfq_number} | Z-score: {z:.2f}",
                            "suggested_action": "Review cost breakdown for uncompetitive freight, FX buffer, or packing charges.",
                            "statistical_metric": f"Z={z:.2f}",
                        }
                    )

        # Duplicate SHA-256 document hash detection inside RFQ
        quotes = db.query(Quotation).filter(Quotation.rfq_id == rfq.id).all()
        hashes = Counter(q.sha256_hash for q in quotes if q.sha256_hash)
        for h, cnt in hashes.items():
            if cnt > 1:
                dup_quotes = [q for q in quotes if q.sha256_hash == h]
                detected.append(
                    {
                        "rfq_id": rfq.id,
                        "vendor_id": dup_quotes[0].vendor_id,
                        "quotation_id": dup_quotes[0].id,
                        "risk_type": "DUPLICATE_DOCUMENT",
                        "severity": "CRITICAL",
                        "title": f"Duplicate Quotation Document Detected ({rfq.rfq_number})",
                        "reason": f"{cnt} uploaded quotations share identical SHA-256 fingerprint ({h[:16]}...).",
                        "evidence": f"Matched SHA-256 hash across {cnt} submissions",
                        "suggested_action": "Confirm whether the supplier re-uploaded a revision or verify submission integrity.",
                        "statistical_metric": f"Hash×{cnt}",
                    }
                )

        # Missing fields / FX exposure
        for q in quotes:
            vendor = vendors.get(q.vendor_id)
            vname = vendor.company_name if vendor else f"Vendor #{q.vendor_id}"
            if q.missing_fields:
                detected.append(
                    {
                        "rfq_id": rfq.id,
                        "vendor_id": q.vendor_id,
                        "quotation_id": q.id,
                        "risk_type": "MISSING_DOCUMENTS",
                        "severity": "MEDIUM",
                        "title": f"Incomplete Quotation Data — {vname}",
                        "reason": f"Missing {len(q.missing_fields)} mandatory field(s): {', '.join(q.missing_fields[:4])}.",
                        "evidence": f"Quotation {q.quotation_number} on {rfq.rfq_number}",
                        "suggested_action": "Request formal clarification addendum from vendor before commercial ranking.",
                        "statistical_metric": f"{len(q.missing_fields)} missing",
                    }
                )
            if (q.currency or "INR").upper() != "INR":
                detected.append(
                    {
                        "rfq_id": rfq.id,
                        "vendor_id": q.vendor_id,
                        "quotation_id": q.id,
                        "risk_type": "CURRENCY_EXPOSURE",
                        "severity": "LOW",
                        "title": f"Foreign Currency Exposure ({q.currency}) — {vname}",
                        "reason": f"Quotation priced in {q.currency}; landed cost fluctuates with RBI FX movements.",
                        "evidence": f"Quotation {q.quotation_number} ({q.currency} to INR)",
                        "suggested_action": "Consider forward cover or INR-locked contract clause if awarded.",
                        "statistical_metric": q.currency,
                    }
                )
            if q.prompt_injection_flagged:
                detected.append(
                    {
                        "rfq_id": rfq.id,
                        "vendor_id": q.vendor_id,
                        "quotation_id": q.id,
                        "risk_type": "UNTRUSTED_INSTRUCTION",
                        "severity": "CRITICAL",
                        "title": f"Untrusted Embedded Text Flagged — {vname}",
                        "reason": "Uploaded document contains directive-like text resembling AI prompt injection. Content was ignored by the scoring engine.",
                        "evidence": f"Quotation {q.quotation_number} security scanner",
                        "suggested_action": "Inspect original PDF visually before advancing evaluation.",
                        "statistical_metric": "Guardrail Triggered",
                    }
                )

    # 2. Vendor certifications, quality, delivery delay
    for v in vendors.values():
        expired = [c for c in v.certifications if c.status == "EXPIRED"]
        if expired:
            detected.append(
                {
                    "rfq_id": None,
                    "vendor_id": v.id,
                    "quotation_id": None,
                    "risk_type": "EXPIRED_CERTIFICATION",
                    "severity": "CRITICAL",
                    "title": f"Expired Certification — {v.company_name}",
                    "reason": f"{len(expired)} mandatory certification(s) expired: {', '.join(c.cert_name for c in expired)}.",
                    "evidence": f"Expiry date(s): {', '.join(c.expiry_date for c in expired)}",
                    "suggested_action": "Hold new PO awards until renewed RDSO/ISO certificate is uploaded and verified.",
                    "statistical_metric": f"{len(expired)} expired",
                }
            )
        if v.on_time_delivery_rate < 75.0:
            detected.append(
                {
                    "rfq_id": None,
                    "vendor_id": v.id,
                    "quotation_id": None,
                    "risk_type": "DELIVERY_DELAY_RISK",
                    "severity": "HIGH",
                    "title": f"Chronically Delayed Deliveries — {v.company_name}",
                    "reason": f"Historical on-time delivery rate is {v.on_time_delivery_rate:.1f}% (below 75% threshold).",
                    "evidence": f"{v.historical_orders} historical orders | Avg lead time: {v.avg_lead_time_days}d",
                    "suggested_action": "Include liquidated damages (LD) clause and dual-source critical wagon assemblies.",
                    "statistical_metric": f"OTD {v.on_time_delivery_rate:.0f}%",
                }
            )
        if v.rejection_rate >= 4.0:
            detected.append(
                {
                    "rfq_id": None,
                    "vendor_id": v.id,
                    "quotation_id": None,
                    "risk_type": "POOR_QUALITY_HISTORY",
                    "severity": "HIGH",
                    "title": f"Elevated Lot Rejection Rate — {v.company_name}",
                    "reason": f"Quality rejection rate is {v.rejection_rate:.1f}% (target < 2.0% for rolling stock parts).",
                    "evidence": f"Quality score: {v.quality_score:.1f}/100 across {v.historical_orders} orders",
                    "suggested_action": "Mandate third-party RITES pre-dispatch inspection on upcoming lots.",
                    "statistical_metric": f"Rej {v.rejection_rate:.1f}%",
                }
            )

    # 3. Supplier concentration (HHI index)
    total_spend = sum(float(v.total_awarded_value or 0) for v in vendors.values())
    if total_spend > 0:
        shares = [(v, float(v.total_awarded_value or 0) / total_spend) for v in vendors.values()]
        hhi = sum((s * 100) ** 2 for _, s in shares)
        for v, s in shares:
            if s >= 0.30:
                detected.append(
                    {
                        "rfq_id": None,
                        "vendor_id": v.id,
                        "quotation_id": None,
                        "risk_type": "SUPPLIER_CONCENTRATION",
                        "severity": "MEDIUM",
                        "title": f"High Spend Concentration — {v.company_name}",
                        "reason": f"Accounts for {s*100:.1f}% of historical procurement spend (portfolio HHI: {hhi:.0f}).",
                        "evidence": f"Awarded value {format_inr_compact(v.total_awarded_value)} of {format_inr_compact(Decimal(str(round(total_spend,2))))}",
                        "suggested_action": "Qualify an alternate RDSO-approved supplier to reduce single-source vulnerability.",
                        "statistical_metric": f"Share {s*100:.1f}% | HHI {hhi:.0f}",
                    }
                )

    if persist:
        db.query(RiskFlag).filter(RiskFlag.status == "OPEN").delete()
        for item in detected:
            db.add(RiskFlag(**item, status="OPEN"))
        db.commit()

    return detected
