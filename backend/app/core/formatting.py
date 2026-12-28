from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Optional

try:
    import pint

    _ureg = pint.UnitRegistry()
    # Define railway industrial units
    _ureg.define("metric_tonne = 1000 * kilogram = MT = mt = tonne")
    _ureg.define("piece = [] = pcs = pc = nos = no = unit = each = EA = set = SET")
except Exception:
    _ureg = None

UNIT_ALIASES: dict[str, str] = {
    "mt": "MT",
    "metric ton": "MT",
    "metric tonne": "MT",
    "metric tonnes": "MT",
    "tonne": "MT",
    "tonnes": "MT",
    "t": "MT",
    "kg": "kg",
    "kgs": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "mm": "mm",
    "cm": "cm",
    "m": "m",
    "meter": "m",
    "metre": "m",
    "nos": "nos",
    "no": "nos",
    "pc": "nos",
    "pcs": "nos",
    "piece": "nos",
    "pieces": "nos",
    "each": "nos",
    "ea": "nos",
    "set": "set",
    "sets": "set",
    "unit": "nos",
    "units": "nos",
}

MASS_UNITS = {"kg", "MT", "g"}
LENGTH_UNITS = {"mm", "cm", "m"}
COUNT_UNITS = {"nos"}
SET_UNITS = {"set"}


def normalize_unit(unit: Optional[str]) -> str:
    if not unit:
        return ""
    cleaned = unit.strip().lower()
    return UNIT_ALIASES.get(cleaned, unit.strip())


def convert_quantity(value: Decimal, from_unit: str, to_unit: str) -> Decimal:
    """Convert compatible engineering quantities using Pint / exact Decimal factors."""
    fu = normalize_unit(from_unit)
    tu = normalize_unit(to_unit)
    if not fu or not tu or fu == tu:
        return value

    # Exact railway procurement conversions with Decimal precision
    if fu == "kg" and tu == "MT":
        return (value / Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if fu == "MT" and tu == "kg":
        return (value * Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if fu == "mm" and tu == "m":
        return (value / Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if fu == "m" and tu == "mm":
        return (value * Decimal("1000")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if fu == "cm" and tu == "mm":
        return (value * Decimal("10")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if fu == "mm" and tu == "cm":
        return (value / Decimal("10")).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    if _ureg is not None:
        try:
            q = float(value) * _ureg(fu)
            converted = q.to(tu).magnitude
            return Decimal(str(converted)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        except Exception as exc:
            raise ValueError(f"Incompatible unit conversion: cannot convert '{from_unit}' to '{to_unit}'") from exc

    raise ValueError(f"Incompatible unit conversion: cannot convert '{from_unit}' to '{to_unit}'")


def to_decimal(val: object, default: Optional[Decimal] = None) -> Optional[Decimal]:
    if val is None or val == "":
        return default
    if isinstance(val, Decimal):
        return val
    try:
        cleaned = str(val).replace(",", "").replace("₹", "").replace("$", "").replace("€", "").strip()
        if not cleaned:
            return default
        return Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return default


def format_inr(amount: Decimal | float | int | None, decimals: int = 0) -> str:
    """Format currency using Indian numbering system: ₹10,30,000."""
    if amount is None:
        return "—"
    d = to_decimal(amount, Decimal("0"))
    if d is None:
        return "—"
    negative = d < 0
    d = abs(d)
    q_fmt = "1." + ("0" * decimals) if decimals > 0 else "1"
    quantized = d.quantize(Decimal(q_fmt), rounding=ROUND_HALF_UP)
    s = f"{quantized:.{decimals}f}"
    parts = s.split(".")
    int_part = parts[0]
    frac_part = f".{parts[1]}" if len(parts) > 1 else ""

    if len(int_part) <= 3:
        formatted = int_part
    else:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3

    return f"{'-' if negative else ''}₹{formatted}{frac_part}"


def format_inr_compact(amount: Decimal | float | int | None) -> str:
    """Format large Indian railway procurement values: ₹2.45 Cr, ₹15.75 Lakh."""
    if amount is None:
        return "—"
    d = to_decimal(amount, Decimal("0")) or Decimal("0")
    abs_d = abs(d)
    sign = "-" if d < 0 else ""
    if abs_d >= Decimal("10000000"):
        cr = (abs_d / Decimal("10000000")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return f"{sign}₹{cr} Cr"
    if abs_d >= Decimal("100000"):
        lakh = (abs_d / Decimal("100000")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return f"{sign}₹{lakh} Lakh"
    return format_inr(d, decimals=0)
