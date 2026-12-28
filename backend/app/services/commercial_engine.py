from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.core.formatting import convert_quantity, normalize_unit, to_decimal
from app.models import RFQ, ExchangeRate, Quotation

TWO_DP = Decimal("0.01")
FOUR_DP = Decimal("0.0001")


def get_fx_rate(db: Session, currency: str) -> tuple[Decimal, str, str]:
    cur = (currency or "INR").upper().strip()
    if cur == "INR":
        return Decimal("1.000000"), "Base Currency (INR)", "2026-12-27"
    fx = (
        db.query(ExchangeRate)
        .filter(ExchangeRate.currency_from == cur, ExchangeRate.currency_to == "INR")
        .order_by(ExchangeRate.id.desc())
        .first()
    )
    if fx:
        return Decimal(str(fx.rate)), fx.source, fx.effective_date
    defaults = {"USD": Decimal("84.500000"), "EUR": Decimal("91.200000")}
    return defaults.get(cur, Decimal("1.000000")), "Default Reference Rate (Configure in Settings)", "2026-12-27"


def calculate_commercial_evaluation(
    db: Session,
    rfq: RFQ,
    quotation: Quotation,
) -> dict[str, Any]:
    """Calculate total landed cost strictly using Python Decimal.
    Never silently treats missing mandatory pricing fields as zero.
    Prevents double-counting inclusive taxes or freight.
    """
    issues: list[str] = []
    cur = (quotation.currency or "INR").upper()
    fx_rate, fx_source, fx_date = get_fx_rate(db, cur)

    qty = to_decimal(quotation.quantity)
    unit_price = to_decimal(quotation.unit_price)
    target_unit = normalize_unit(rfq.lines[0].unit if rfq.lines else (quotation.unit or "nos"))
    quote_unit = normalize_unit(quotation.unit or target_unit)

    if qty is None or qty <= 0:
        issues.append("Missing or non-positive quantity — cannot compute landed cost")
    if unit_price is None or unit_price <= 0:
        issues.append("Missing or non-positive unit price — cannot compute landed cost")

    normalized_qty = qty or Decimal("0")
    effective_unit_price_inr = (unit_price or Decimal("0")) * fx_rate

    if qty is not None and qty > 0 and quote_unit and target_unit and quote_unit != target_unit:
        try:
            normalized_qty = convert_quantity(qty, quote_unit, target_unit)
            if normalized_qty > 0 and unit_price is not None:
                # Re-express unit price in target unit basis
                ratio = qty / normalized_qty
                effective_unit_price_inr = (unit_price * ratio) * fx_rate
        except ValueError as exc:
            issues.append(str(exc))

    if issues:
        return {
            "currency_original": cur,
            "exchange_rate_used": fx_rate,
            "exchange_rate_source": fx_source,
            "exchange_rate_date": fx_date,
            "normalized_quantity": normalized_qty,
            "normalized_unit": target_unit,
            "basic_material_cost": Decimal("0.00"),
            "discount_amount": Decimal("0.00"),
            "net_material_cost": Decimal("0.00"),
            "tax_amount": Decimal("0.00"),
            "freight_cost": Decimal("0.00"),
            "insurance_cost": Decimal("0.00"),
            "packing_cost": Decimal("0.00"),
            "additional_charges": Decimal("0.00"),
            "total_landed_cost": None,
            "landed_cost_per_unit": None,
            "calculation_valid": False,
            "issues": issues,
        }

    # Exact Decimal calculations
    basic_cost = (normalized_qty * effective_unit_price_inr).quantize(TWO_DP, rounding=ROUND_HALF_UP)

    disc_pct = to_decimal(quotation.discount_percent, Decimal("0")) or Decimal("0")
    discount_amt = (basic_cost * disc_pct / Decimal("100")).quantize(TWO_DP, rounding=ROUND_HALF_UP)
    net_material = (basic_cost - discount_amt).quantize(TWO_DP, rounding=ROUND_HALF_UP)

    gst_pct = to_decimal(quotation.gst_percent)
    if gst_pct is None:
        issues.append("GST % missing — tax treatment requires review")
        tax_amt = Decimal("0.00")
    elif quotation.taxes_inclusive:
        # Back-calculate embedded tax without double-counting
        tax_amt = (net_material - (net_material / (Decimal("1") + gst_pct / Decimal("100")))).quantize(
            TWO_DP, rounding=ROUND_HALF_UP
        )
        net_material_ex_tax = (net_material - tax_amt).quantize(TWO_DP, rounding=ROUND_HALF_UP)
        net_material = net_material_ex_tax
    else:
        tax_amt = (net_material * gst_pct / Decimal("100")).quantize(TWO_DP, rounding=ROUND_HALF_UP)

    # Freight — prevent double counting if marked freight-inclusive
    if quotation.freight_inclusive:
        freight_inr = Decimal("0.00")
    elif quotation.freight_cost is None:
        issues.append("Freight cost not stated (verify FOR/Ex-Works basis)")
        freight_inr = Decimal("0.00")
    else:
        freight_inr = (to_decimal(quotation.freight_cost, Decimal("0")) * fx_rate).quantize(TWO_DP, rounding=ROUND_HALF_UP)

    if quotation.insurance_cost is None:
        insurance_inr = Decimal("0.00")
        issues.append("Insurance cost not explicitly stated")
    else:
        insurance_inr = (to_decimal(quotation.insurance_cost, Decimal("0")) * fx_rate).quantize(
            TWO_DP, rounding=ROUND_HALF_UP
        )

    packing_inr = ((to_decimal(quotation.packing_cost, Decimal("0")) or Decimal("0")) * fx_rate).quantize(
        TWO_DP, rounding=ROUND_HALF_UP
    )
    additional_inr = ((to_decimal(quotation.additional_charges, Decimal("0")) or Decimal("0")) * fx_rate).quantize(
        TWO_DP, rounding=ROUND_HALF_UP
    )

    total_landed = (
        net_material + tax_amt + freight_inr + insurance_inr + packing_inr + additional_inr
    ).quantize(TWO_DP, rounding=ROUND_HALF_UP)

    per_unit = (total_landed / normalized_qty).quantize(FOUR_DP, rounding=ROUND_HALF_UP) if normalized_qty > 0 else None

    return {
        "currency_original": cur,
        "exchange_rate_used": fx_rate,
        "exchange_rate_source": fx_source,
        "exchange_rate_date": fx_date,
        "normalized_quantity": normalized_qty,
        "normalized_unit": target_unit,
        "basic_material_cost": basic_cost,
        "discount_amount": discount_amt,
        "net_material_cost": net_material,
        "tax_amount": tax_amt,
        "freight_cost": freight_inr,
        "insurance_cost": insurance_inr,
        "packing_cost": packing_inr,
        "additional_charges": additional_inr,
        "total_landed_cost": total_landed,
        "landed_cost_per_unit": per_unit,
        "calculation_valid": len([i for i in issues if "cannot compute" in i or "Incompatible" in i]) == 0,
        "issues": issues,
    }
