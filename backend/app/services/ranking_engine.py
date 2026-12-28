from __future__ import annotations

from decimal import Decimal
from typing import Any

from app.core.formatting import format_inr_compact


def compute_vendor_rankings(
    entries: list[dict[str, Any]],
    *,
    cost_weight: float = 40.0,
    delivery_weight: float = 25.0,
    quality_weight: float = 20.0,
    reliability_weight: float = 15.0,
) -> list[dict[str, Any]]:
    """Deterministic explainable vendor ranking engine.

    Formulas:
      Cost Score = (Lowest Eligible Landed Cost / Vendor Landed Cost) * 100
      Delivery Score = (Shortest Eligible Lead Time / Vendor Lead Time) * 100
      Final Score = (Cost*wC + Delivery*wD + Quality*wQ + Reliability*wR) / 100

    Only technically eligible vendors with valid positive costs & lead times set the reference minimums.
    """
    total_w = cost_weight + delivery_weight + quality_weight + reliability_weight
    if abs(total_w - 100.0) > 0.01:
        raise ValueError(f"Scoring weights must total 100% (got {total_w:.2f}%)")

    eligible_entries = []
    ineligible_entries = []

    for e in entries:
        tech_status = e.get("technical_status", "COMPLIANT")
        cost = e.get("total_landed_cost")
        lead = e.get("delivery_lead_time_days")

        if tech_status == "NON_COMPLIANT":
            ineligible_entries.append({**e, "eligible": False, "ineligible_reason": e.get("rejection_reason") or "Technically non-compliant"})
        elif cost is None or Decimal(str(cost)) <= 0:
            ineligible_entries.append({**e, "eligible": False, "ineligible_reason": "Missing or invalid landed cost"})
        elif lead is None or int(lead) <= 0:
            ineligible_entries.append({**e, "eligible": False, "ineligible_reason": "Missing or non-positive delivery lead time"})
        elif tech_status == "MISSING_EVIDENCE":
            ineligible_entries.append({**e, "eligible": False, "ineligible_reason": e.get("rejection_reason") or "Missing mandatory technical evidence"})
        else:
            eligible_entries.append(e)

    min_cost = min((Decimal(str(e["total_landed_cost"])) for e in eligible_entries), default=None)
    min_lead = min((int(e["delivery_lead_time_days"]) for e in eligible_entries), default=None)

    ranked_results = []
    for e in eligible_entries:
        cost = Decimal(str(e["total_landed_cost"]))
        lead = int(e["delivery_lead_time_days"])
        quality = max(0.0, min(100.0, float(e.get("quality_score", 0.0))))
        reliability = max(0.0, min(100.0, float(e.get("reliability_score", 0.0))))

        cost_score = round(float((min_cost / cost) * Decimal("100")), 2) if min_cost and cost > 0 else 0.0
        delivery_score = round((min_lead / lead) * 100.0, 2) if min_lead and lead > 0 else 0.0

        final_score = round(
            (
                cost_score * (cost_weight / 100.0)
                + delivery_score * (delivery_weight / 100.0)
                + quality * (quality_weight / 100.0)
                + reliability * (reliability_weight / 100.0)
            ),
            2,
        )

        # Build clear human-readable explanation
        strengths = []
        if cost == min_cost:
            strengths.append(f"lowest eligible landed cost ({format_inr_compact(cost)})")
        else:
            diff_pct = round(float((cost - min_cost) / min_cost * 100), 1)
            strengths.append(f"landed cost is {diff_pct}% above L1 ({format_inr_compact(cost)})")
        if lead == min_lead:
            strengths.append(f"fastest delivery ({lead} days)")
        else:
            strengths.append(f"{lead}-day lead time ({lead - min_lead}d longer than fastest)")
        strengths.append(f"quality score {quality:.1f}/100 and reliability {reliability:.1f}/100")

        explanation = (
            f"Final weighted score {final_score:.2f}/100 "
            f"[Cost {cost_score:.1f}×{cost_weight:g}% + Delivery {delivery_score:.1f}×{delivery_weight:g}% + "
            f"Quality {quality:.1f}×{quality_weight:g}% + Reliability {reliability:.1f}×{reliability_weight:g}%]. "
            f"Key drivers: " + "; ".join(strengths) + "."
        )

        ranked_results.append(
            {
                **e,
                "eligible": True,
                "ineligible_reason": "",
                "cost_score": cost_score,
                "delivery_score": delivery_score,
                "quality_score": round(quality, 2),
                "reliability_score": round(reliability, 2),
                "final_score": final_score,
                "explanation": explanation,
            }
        )

    ranked_results.sort(key=lambda x: (-x["final_score"], -x["cost_score"], x["vendor_name"]))
    for idx, item in enumerate(ranked_results, start=1):
        item["rank"] = idx

    for item in ineligible_entries:
        item["rank"] = None
        item["cost_score"] = 0.0
        item["delivery_score"] = 0.0
        item["final_score"] = 0.0
        item["explanation"] = f"Excluded from eligible ranking: {item['ineligible_reason']}."

    return ranked_results + ineligible_entries
