from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

import xlsxwriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.formatting import format_inr
from app.models import RFQ, CommercialEvaluation, Quotation, TechnicalEvaluation, Vendor, VendorRanking

NAVY = colors.HexColor("#0B2545")
BLUE = colors.HexColor("#103B66")
ORANGE = colors.HexColor("#E87522")
BORDER = colors.HexColor("#DCE3EB")
LIGHT_BG = colors.HexColor("#F3F6F9")
GREEN = colors.HexColor("#16805B")
RED = colors.HexColor("#C33535")


def build_rfq_pdf(rfq: RFQ) -> bytes:
    """Generate an enterprise railway-manufacturing RFQ PDF document."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Heading1"], textColor=NAVY, fontSize=16, spaceAfter=4)
    sub_style = ParagraphStyle("sub", parent=styles["Normal"], textColor=colors.HexColor("#64748B"), fontSize=9)
    h2_style = ParagraphStyle("h2", parent=styles["Heading2"], textColor=BLUE, fontSize=11, spaceBefore=10, spaceAfter=4)
    body_style = ParagraphStyle("body", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#14263B"))

    elements: list[Any] = [
        Paragraph("ProcureAI  |  REQUEST FOR QUOTATION", title_style),
        Paragraph(f"Rolling Stock Manufacturing Procurement  •  Generated {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')}", sub_style),
        Spacer(1, 6 * mm),
    ]

    meta_data = [
        ["RFQ Number", rfq.rfq_number, "Status", rfq.status],
        ["Title", rfq.title, "Category", rfq.category],
        ["Issue Date", rfq.issue_date, "Submission Deadline", rfq.deadline],
        ["Department", rfq.department, "Financial Year", rfq.financial_year],
        ["Delivery Location", rfq.delivery_location or "[REVIEW REQUIRED]", "Est. Value", format_inr(rfq.estimated_value)],
    ]
    t = Table(meta_data, colWidths=[34 * mm, 64 * mm, 34 * mm, 46 * mm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#14263B")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(t)

    elements.append(Paragraph("1. Line Items & Material Requirements", h2_style))
    line_rows = [["Code", "Material Name", "Grade", "Qty", "Unit", "Drawing Ref."]]
    for ln in rfq.lines:
        line_rows.append([ln.material_code, ln.material_name, ln.material_grade or "—", str(ln.quantity), ln.unit, ln.drawing_reference or "—"])
    lt = Table(line_rows, colWidths=[26 * mm, 60 * mm, 26 * mm, 18 * mm, 16 * mm, 32 * mm])
    lt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(lt)

    elements.append(Paragraph("2. Technical Specifications", h2_style))
    spec_rows = [["Parameter", "Required Specification"]]
    for k, v in (rfq.technical_specifications or {}).items():
        spec_rows.append([k.replace("_", " ").title(), str(v)])
    if len(spec_rows) == 1:
        spec_rows.append(["Specifications", "[REVIEW REQUIRED — No specifications populated]"])
    st = Table(spec_rows, colWidths=[60 * mm, 118 * mm])
    st.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(st)

    elements.append(Paragraph("3. Commercial Terms & Mandatory Certifications", h2_style))
    terms_rows = [
        ["Payment Terms", rfq.payment_terms or "[REVIEW REQUIRED]"],
        ["Warranty Terms", rfq.warranty_terms or "[REVIEW REQUIRED]"],
        ["Freight Terms", rfq.freight_terms or "[REVIEW REQUIRED]"],
        ["Delivery Schedule", rfq.delivery_schedule or "[REVIEW REQUIRED]"],
        ["Inspection Requirements", rfq.inspection_requirements or "[REVIEW REQUIRED]"],
        ["Required Certificates", ", ".join(rfq.required_certificates) if rfq.required_certificates else "[REVIEW REQUIRED]"],
    ]
    ct = Table(terms_rows, colWidths=[48 * mm, 130 * mm])
    ct.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(ct)

    if rfq.submission_instructions:
        elements.append(Paragraph("4. Vendor Submission Instructions", h2_style))
        elements.append(Paragraph(rfq.submission_instructions, body_style))

    doc.build(elements)
    return buf.getvalue()


def build_comparative_pdf(
    rfq: RFQ,
    comms: list[CommercialEvaluation],
    techs: dict[int, TechnicalEvaluation],
    rankings: dict[int, VendorRanking],
    vendors: dict[int, Vendor],
    quotes: dict[int, Quotation],
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    styles = getSampleStyleSheet()
    elements: list[Any] = [
        Paragraph(f"Commercial Comparative Statement — {rfq.rfq_number}", ParagraphStyle("h1", parent=styles["Heading1"], textColor=NAVY, fontSize=14)),
        Paragraph(f"{rfq.title}  |  All figures normalized to INR using Python Decimal precision", ParagraphStyle("sub", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#64748B"))),
        Spacer(1, 5 * mm),
    ]

    headers = ["Vendor", "Quote #", "Tech Status", "Basic Cost", "Discount", "GST / Tax", "Freight+Ins.", "Total Landed Cost", "Lead (d)", "Score / Rank"]
    rows = [headers]
    for c in comms:
        v = vendors.get(c.vendor_id)
        q = quotes.get(c.quotation_id)
        t = techs.get(c.quotation_id)
        rk = rankings.get(c.quotation_id)
        rows.append(
            [
                v.company_name if v else str(c.vendor_id),
                q.quotation_number if q else "—",
                t.overall_status if t else "—",
                format_inr(c.basic_material_cost),
                format_inr(c.discount_amount),
                format_inr(c.tax_amount),
                format_inr(c.freight_cost + c.insurance_cost + c.packing_cost),
                format_inr(c.total_landed_cost),
                str(q.delivery_lead_time_days) if q and q.delivery_lead_time_days else "—",
                f"{rk.final_score:.1f} (#{rk.rank})" if rk and rk.rank else "EXCLUDED",
            ]
        )

    tbl = Table(rows, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("ALIGN", (3, 1), (8, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(tbl)
    doc.build(elements)
    return buf.getvalue()


def build_comparative_xlsx(
    rfq: RFQ,
    comms: list[CommercialEvaluation],
    techs: dict[int, TechnicalEvaluation],
    rankings: dict[int, VendorRanking],
    vendors: dict[int, Vendor],
    quotes: dict[int, Quotation],
) -> bytes:
    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True})
    ws = wb.add_worksheet("Comparative Statement")

    hdr_fmt = wb.add_format({"bold": True, "bg_color": "#0B2545", "font_color": "#FFFFFF", "border": 1})
    title_fmt = wb.add_format({"bold": True, "font_size": 13, "font_color": "#0B2545"})
    money_fmt = wb.add_format({"num_format": "₹#,##,##0.00", "border": 1})
    text_fmt = wb.add_format({"border": 1})
    ok_fmt = wb.add_format({"border": 1, "font_color": "#16805B", "bold": True})
    bad_fmt = wb.add_format({"border": 1, "font_color": "#C33535", "bold": True})

    ws.write(0, 0, f"ProcureAI — Commercial Comparative Statement ({rfq.rfq_number})", title_fmt)
    ws.write(1, 0, rfq.title)

    headers = [
        "Vendor",
        "Quotation No",
        "Original Currency",
        "FX Rate",
        "Technical Status",
        "Basic Material Cost (INR)",
        "Discount (INR)",
        "Net Material (INR)",
        "GST / Tax (INR)",
        "Freight (INR)",
        "Insurance (INR)",
        "Packing & Addl (INR)",
        "Total Landed Cost (INR)",
        "Landed / Unit (INR)",
        "Lead Time (Days)",
        "Score",
        "Rank",
    ]
    for col, h in enumerate(headers):
        ws.write(3, col, h, hdr_fmt)
        ws.set_column(col, col, 18 if col > 0 else 28)

    for row_idx, c in enumerate(comms, start=4):
        v = vendors.get(c.vendor_id)
        q = quotes.get(c.quotation_id)
        t = techs.get(c.quotation_id)
        rk = rankings.get(c.quotation_id)
        st = t.overall_status if t else "—"
        ws.write(row_idx, 0, v.company_name if v else str(c.vendor_id), text_fmt)
        ws.write(row_idx, 1, q.quotation_number if q else "—", text_fmt)
        ws.write(row_idx, 2, c.currency_original, text_fmt)
        ws.write(row_idx, 3, float(c.exchange_rate_used), text_fmt)
        ws.write(row_idx, 4, st, ok_fmt if st == "COMPLIANT" else bad_fmt)
        ws.write_number(row_idx, 5, float(c.basic_material_cost), money_fmt)
        ws.write_number(row_idx, 6, float(c.discount_amount), money_fmt)
        ws.write_number(row_idx, 7, float(c.net_material_cost), money_fmt)
        ws.write_number(row_idx, 8, float(c.tax_amount), money_fmt)
        ws.write_number(row_idx, 9, float(c.freight_cost), money_fmt)
        ws.write_number(row_idx, 10, float(c.insurance_cost), money_fmt)
        ws.write_number(row_idx, 11, float(c.packing_cost + c.additional_charges), money_fmt)
        ws.write_number(row_idx, 12, float(c.total_landed_cost or 0), money_fmt)
        ws.write_number(row_idx, 13, float(c.landed_cost_per_unit or 0), money_fmt)
        ws.write(row_idx, 14, q.delivery_lead_time_days if q and q.delivery_lead_time_days else "—", text_fmt)
        ws.write(row_idx, 15, round(rk.final_score, 2) if rk else 0, text_fmt)
        ws.write(row_idx, 16, f"#{rk.rank}" if rk and rk.rank else "EXCLUDED", text_fmt)

    wb.close()
    return buf.getvalue()


def build_bom_template_xlsx() -> bytes:
    buf = io.BytesIO()
    wb = xlsxwriter.Workbook(buf, {"in_memory": True})
    ws = wb.add_worksheet("BOM Template")
    hdr = wb.add_format({"bold": True, "bg_color": "#0B2545", "font_color": "#FFFFFF"})
    headers = ["material_code", "material_name", "category", "material_grade", "quantity", "unit", "estimated_unit_cost", "technical_notes"]
    for i, h in enumerate(headers):
        ws.write(0, i, h, hdr)
        ws.set_column(i, i, 22)
    sample = [
        ["STL-PL-12MM", "High Tensile Structural Steel Plate 12mm", "Steel Plates", "IS 2062 E350", 120, "MT", 68500, "Ultrasonic tested, Mill TC required"],
        ["BOG-CAS-22HS", "CASNUB 22HS Bogie Frame Assembly", "Bogie Assemblies", "IRS M-2 Cast Steel", 24, "set", 295000, "RDSO WD-85016 approved"],
        ["CPL-CBC-HT", "High Tensile Centre Buffer Coupler", "Railway Couplers", "AAR Grade E", 48, "nos", 78000, "RITES pre-dispatch inspection"],
    ]
    for r_i, row in enumerate(sample, start=1):
        for c_i, val in enumerate(row):
            ws.write(r_i, c_i, val)
    wb.close()
    return buf.getvalue()


def build_sample_quotation_pdf(
    *,
    vendor_name: str,
    quotation_number: str,
    rfq_number: str,
    quotation_date: str,
    validity_date: str,
    material_description: str,
    material_grade: str,
    quantity: str,
    unit: str,
    unit_price: str,
    currency: str,
    gst_percent: str,
    discount_percent: str,
    freight_cost: str,
    insurance_cost: str,
    delivery_days: int,
    payment_terms: str,
    warranty: str,
    certifications: list[str],
    extra_specs: dict[str, Any] | None = None,
    output_path: str | None = None,
) -> bytes:
    """Create realistic supplier quotation PDF documents for demos and split-screen PDF review."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = getSampleStyleSheet()
    elements: list[Any] = [
        Paragraph(vendor_name.upper(), ParagraphStyle("vh", parent=styles["Heading1"], textColor=NAVY, fontSize=14, spaceAfter=2)),
        Paragraph("COMMERCIAL & TECHNICAL QUOTATION  |  Rolling Stock Division", ParagraphStyle("vs", parent=styles["Normal"], fontSize=8.5, textColor=ORANGE)),
        Spacer(1, 5 * mm),
    ]
    info = [
        ["Quotation Number", quotation_number, "RFQ Reference", rfq_number],
        ["Quotation Date", quotation_date, "Validity Date", validity_date],
        ["Vendor", vendor_name, "Currency", currency],
        ["Payment Terms", payment_terms, "Delivery Lead Time", f"{delivery_days} days"],
        ["Warranty", warranty, "Certifications", ", ".join(certifications) or "—"],
    ]
    it = Table(info, colWidths=[34 * mm, 60 * mm, 32 * mm, 52 * mm])
    it.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(it)
    elements.append(Spacer(1, 6 * mm))

    price_tbl = Table(
        [
            ["Item Description", "Material Grade", "Quantity", "Unit", "Unit Price", "GST %", "Discount %"],
            [material_description, material_grade, quantity, unit, f"{currency} {unit_price}", f"{gst_percent}%", f"{discount_percent}%"],
        ],
        colWidths=[54 * mm, 28 * mm, 18 * mm, 14 * mm, 28 * mm, 18 * mm, 18 * mm],
    )
    price_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(price_tbl)
    elements.append(Spacer(1, 5 * mm))

    charges = Table(
        [
            ["Additional Charge Head", "Amount"],
            ["Freight Charges", f"{currency} {freight_cost}" if freight_cost else "Not stated"],
            ["Insurance Charges", f"{currency} {insurance_cost}" if insurance_cost else "Not stated"],
        ],
        colWidths=[80 * mm, 98 * mm],
    )
    charges.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(charges)

    if extra_specs:
        elements.append(Spacer(1, 5 * mm))
        srows = [["Technical Parameter", "Offered Value"]]
        for k, v in extra_specs.items():
            srows.append([k.replace("_", " ").title(), str(v)])
        st = Table(srows, colWidths=[68 * mm, 110 * mm])
        st.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(st)

    doc.build(elements)
    pdf_bytes = buf.getvalue()
    if output_path:
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)
    return pdf_bytes
