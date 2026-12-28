from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.core.formatting import format_inr_compact
from app.models import (
    RFQ,
    ApprovalRequest,
    CommercialEvaluation,
    DocumentChunk,
    Material,
    Quotation,
    RiskFlag,
    TechnicalEvaluation,
    Vendor,
    VendorRanking,
)
from app.services.ai_service import call_configured_llm


def rebuild_knowledge_index(db: Session) -> int:
    """Index live DB entities into DocumentChunk table for hybrid RAG (pgvector in prod, TF-IDF locally)."""
    db.query(DocumentChunk).delete()
    chunks: list[DocumentChunk] = []

    for v in db.query(Vendor).all():
        certs = ", ".join(f"{c.cert_name} ({c.status}, exp {c.expiry_date})" for c in v.certifications) or "None"
        txt = (
            f"Vendor {v.vendor_code} {v.company_name} located in {v.location}, {v.state}. "
            f"Categories: {', '.join(v.material_categories)}. Capabilities: {', '.join(v.manufacturing_capabilities)}. "
            f"Quality: {v.quality_score}/100. On-Time Delivery: {v.on_time_delivery_rate}%. Reliability: {v.reliability_score}/100. "
            f"Rejection rate: {v.rejection_rate}%. Avg lead time: {v.avg_lead_time_days} days. "
            f"Risk rating: {v.risk_rating}. Status: {v.approval_status}. Certifications: {certs}."
        )
        chunks.append(
            DocumentChunk(
                source_type="vendor",
                source_id=str(v.id),
                title=f"Vendor: {v.company_name}",
                content=txt,
                metadata_json={"vendor_id": v.id, "risk_rating": v.risk_rating},
            )
        )

    for r in db.query(RFQ).all():
        txt = (
            f"RFQ {r.rfq_number}: {r.title}. Category: {r.category}. Status: {r.status}. "
            f"Estimated value: {format_inr_compact(r.estimated_value)}. Deadline: {r.deadline}. "
            f"Delivery location: {r.delivery_location}. Required certs: {', '.join(r.required_certificates)}. "
            f"Specs: {r.technical_specifications}."
        )
        chunks.append(
            DocumentChunk(
                source_type="rfq",
                source_id=str(r.id),
                title=f"RFQ: {r.rfq_number}",
                content=txt,
                metadata_json={"rfq_id": r.id, "rfq_number": r.rfq_number},
            )
        )

    for t in db.query(TechnicalEvaluation).all():
        v = db.get(Vendor, t.vendor_id)
        r = db.get(RFQ, t.rfq_id)
        txt = (
            f"Technical evaluation for {v.company_name if v else t.vendor_id} on {r.rfq_number if r else t.rfq_id}: "
            f"Status={t.overall_status}. Score={t.compliance_score}% ({t.passed_checks}/{t.total_checks} checks). "
            f"Rejection/Review reason: {t.rejection_reason or 'All checks compliant'}."
        )
        chunks.append(
            DocumentChunk(
                source_type="technical",
                source_id=str(t.id),
                title=f"Tech Eval: {r.rfq_number if r else t.rfq_id} / {v.company_name if v else t.vendor_id}",
                content=txt,
                metadata_json={"rfq_id": t.rfq_id, "vendor_id": t.vendor_id, "status": t.overall_status},
            )
        )

    for rk in db.query(RiskFlag).filter(RiskFlag.status == "OPEN").all():
        txt = f"Risk [{rk.severity}] {rk.title}: {rk.reason}. Evidence: {rk.evidence}. Suggested action: {rk.suggested_action}."
        chunks.append(
            DocumentChunk(
                source_type="risk",
                source_id=str(rk.id),
                title=f"Risk: {rk.title}",
                content=txt,
                metadata_json={"severity": rk.severity, "risk_type": rk.risk_type},
            )
        )

    for m in db.query(Material).all():
        txt = (
            f"Material {m.material_code} {m.name} ({m.category}). Grade: {m.material_grade}. "
            f"Unit: {m.unit}. Est. cost: {format_inr_compact(m.estimated_unit_cost)}. "
            f"Drawing: {m.drawing_reference}. Required certs: {', '.join(m.required_certifications)}."
        )
        chunks.append(
            DocumentChunk(
                source_type="material",
                source_id=str(m.id),
                title=f"Material: {m.material_code}",
                content=txt,
                metadata_json={"material_id": m.id},
            )
        )

    db.add_all(chunks)
    db.commit()
    return len(chunks)


def answer_procurement_query(db: Session, question: str, rfq_id: int | None = None) -> dict[str, Any]:
    """Answer natural language procurement questions with grounded DB citations."""
    chunks = db.query(DocumentChunk).all()
    if not chunks:
        rebuild_knowledge_index(db)
        chunks = db.query(DocumentChunk).all()

    citations: list[dict[str, Any]] = []
    context_lines: list[str] = []

    if chunks:
        corpus = [c.title + " " + c.content for c in chunks]
        vec = TfidfVectorizer(stop_words="english")
        mat = vec.fit_transform(corpus + [question])
        sims = cosine_similarity(mat[-1], mat[:-1]).flatten()
        top_idx = sims.argsort()[::-1][:6]
        for idx in top_idx:
            if sims[idx] > 0.04:
                c = chunks[int(idx)]
                citations.append(
                    {
                        "source_type": c.source_type,
                        "source_id": c.source_id,
                        "title": c.title,
                        "relevance": round(float(sims[idx]), 3),
                        "excerpt": c.content[:220],
                    }
                )
                context_lines.append(f"[{c.title}] {c.content}")

    q_low = question.lower()
    structured_answer = ""

    # Grounded deterministic synthesis for common executive queries
    if "expired" in q_low and "cert" in q_low:
        vendors = db.query(Vendor).all()
        hits = []
        for v in vendors:
            exp = [c for c in v.certifications if c.status == "EXPIRED"]
            if exp:
                hits.append(f"- **{v.company_name}** ({v.vendor_code}): {', '.join(c.cert_name + ' (expired ' + c.expiry_date + ')' for c in exp)}")
        structured_answer = (
            "The following vendors currently have **expired certifications** requiring hold/renewal:\n\n" + "\n".join(hits)
            if hits
            else "No vendors currently have expired certifications on record."
        )

    elif "delayed" in q_low or "late" in q_low or "on-time" in q_low:
        vendors = db.query(Vendor).order_by(Vendor.on_time_delivery_rate.asc()).limit(5).all()
        lines = [
            f"- **{v.company_name}**: On-Time Delivery **{v.on_time_delivery_rate:.1f}%** (Avg lead time {v.avg_lead_time_days} days, Risk: {v.risk_rating})"
            for v in vendors
            if v.on_time_delivery_rate < 88
        ]
        structured_answer = (
            "Suppliers with elevated **delivery delay risk** (lowest OTD rates):\n\n" + "\n".join(lines)
            if lines
            else "All active suppliers are meeting >=88% on-time delivery targets."
        )

    elif "reject" in q_low or "non-compliant" in q_low or "non compliant" in q_low:
        evals = db.query(TechnicalEvaluation).filter(TechnicalEvaluation.overall_status == "NON_COMPLIANT").all()
        lines = []
        for t in evals:
            v = db.query(Vendor).get(t.vendor_id)
            r = db.query(RFQ).get(t.rfq_id)
            lines.append(f"- **{v.company_name if v else t.vendor_id}** on **{r.rfq_number if r else t.rfq_id}**: {t.rejection_reason}")
        structured_answer = (
            "Technically **non-compliant / rejected** quotations found in the system:\n\n" + "\n".join(lines)
            if lines
            else "There are currently no technically rejected quotations."
        )

    elif "missing" in q_low:
        quotes = db.query(Quotation).all()
        lines = []
        for q in quotes:
            if q.missing_fields:
                v = db.query(Vendor).get(q.vendor_id)
                r = db.query(RFQ).get(q.rfq_id)
                lines.append(f"- **{q.quotation_number}** ({v.company_name if v else 'Vendor'} / {r.rfq_number if r else 'RFQ'}): missing `{', '.join(q.missing_fields)}`")
        structured_answer = (
            "Quotations currently flagged with **missing mandatory data**:\n\n" + "\n".join(lines)
            if lines
            else "All verified quotations contain complete mandatory pricing and technical fields."
        )

    elif "pending" in q_low and "approv" in q_low:
        apps = db.query(ApprovalRequest).filter(ApprovalRequest.status == "PENDING").all()
        lines = [
            f"- **{a.title}** ({a.approval_type}) — Value: **{format_inr_compact(a.value_inr)}**, requested by {a.requested_by}"
            for a in apps
        ]
        structured_answer = (
            f"There are **{len(apps)} pending approval(s)** in the Approval Center:\n\n" + "\n".join(lines)
            if apps
            else "No approvals are currently pending."
        )

    elif "best" in q_low or "recommend" in q_low or "steel" in q_low or "rank" in q_low or "compare" in q_low:
        rankings = db.query(VendorRanking).filter(VendorRanking.rank == 1).all()
        if rfq_id:
            rankings = [r for r in rankings if r.rfq_id == rfq_id]
        lines = []
        for rk in rankings:
            v = db.query(Vendor).get(rk.vendor_id)
            rfq = db.query(RFQ).get(rk.rfq_id)
            comm = db.query(CommercialEvaluation).filter(CommercialEvaluation.quotation_id == rk.quotation_id).first()
            cost_str = format_inr_compact(comm.total_landed_cost) if comm else "N/A"
            lines.append(
                f"- **{rfq.rfq_number if rfq else rk.rfq_id}** ({rfq.category if rfq else ''}): **#1 {v.company_name if v else rk.vendor_id}** — "
                f"Score **{rk.final_score:.2f}/100**, Landed Cost **{cost_str}** (Cost {rk.cost_score:.1f} | Delivery {rk.delivery_score:.1f} | Quality {rk.quality_score:.1f} | Reliability {rk.reliability_score:.1f})"
            )
        structured_answer = (
            "Top-ranked eligible vendors across active evaluated RFQs:\n\n" + "\n".join(lines)
            if lines
            else "No eligible rankings found matching that filter."
        )

    elif "landed cost" in q_low or "formula" in q_low or "calculate" in q_low:
        structured_answer = (
            "**Landed Cost Formula (Python Decimal precision):**\n\n"
            "`Basic Material Cost = Normalized Quantity × Unit Price × RBI FX Rate`\n"
            "`Net Material Cost = Basic Material Cost − Discount` (taxes extracted if tax-inclusive to prevent double-counting)\n"
            "`Total Landed Cost = Net Material Cost + GST/Taxes + Freight + Insurance + Packing + Additional Charges`\n\n"
            "**Scoring Formula:** `Cost (40%) + Delivery (25%) + Quality (20%) + Reliability (15%)`, "
            "where Cost and Delivery scores normalize strictly against the **lowest eligible** technically compliant vendor."
        )

    # Optionally enrich via configured LLM
    llm_answer = call_configured_llm(
        system_prompt=(
            "You are ProcureAI Assistant for a railway freight wagon manufacturing company. "
            "Answer concisely using ONLY the provided verified database context. Never fabricate numbers."
        ),
        user_prompt=f"Context:\n{chr(10).join(context_lines[:6])}\n\nQuestion: {question}",
    )

    final_answer = llm_answer or structured_answer or (
        "Based on retrieved procurement records:\n\n"
        + "\n".join(f"- **{c['title']}**: {c['excerpt']}..." for c in citations[:4])
        if citations
        else "I couldn't find matching procurement records for that query. Try asking about expired certifications, delayed suppliers, rejected vendors, pending approvals, or top-ranked steel plate suppliers."
    )

    return {
        "question": question,
        "answer": final_answer,
        "citations": citations,
        "retrieval_mode": "pgvector / TF-IDF Hybrid RAG",
        "llm_enhanced": bool(llm_answer),
    }
