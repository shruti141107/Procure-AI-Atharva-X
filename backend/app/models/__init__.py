from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================
# PLANTS & SYSTEM
# ============================================================


class Plant(Base):
    __tablename__ = "plants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    location: Mapped[str] = mapped_column(String(160))
    state: Mapped[str] = mapped_column(String(80), default="West Bengal")
    specialty: Mapped[str] = mapped_column(String(200), default="Freight Wagon Assembly")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    description: Mapped[str] = mapped_column(String(300), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    currency_from: Mapped[str] = mapped_column(String(8), index=True)
    currency_to: Mapped[str] = mapped_column(String(8), default="INR")
    rate: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    source: Mapped[str] = mapped_column(String(120), default="RBI Reference Rate")
    effective_date: Mapped[str] = mapped_column(String(20))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


# ============================================================
# USERS, AUTH, SESSIONS, AUDIT
# ============================================================


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(140))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(40), index=True)  # super_admin, procurement_officer, etc.
    department: Mapped[str] = mapped_column(String(120), default="Procurement")
    designation: Mapped[str] = mapped_column(String(120), default="")
    phone: Mapped[str] = mapped_column(String(40), default="")
    plant_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plants.id"), nullable=True)
    vendor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vendors.id"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    plant: Mapped[Optional[Plant]] = relationship("Plant", foreign_keys=[plant_id])
    vendor: Mapped[Optional["Vendor"]] = relationship("Vendor", foreign_keys=[vendor_id])


class RefreshSession(Base):
    __tablename__ = "refresh_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    jti: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(64))
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1")
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LoginEvent(Base):
    __tablename__ = "login_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    email: Mapped[str] = mapped_column(String(180), index=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    reason: Mapped[str] = mapped_column(String(120), default="Authenticated")
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1")
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user_email: Mapped[str] = mapped_column(String(180), default="system")
    user_role: Mapped[str] = mapped_column(String(40), default="system")
    action: Mapped[str] = mapped_column(String(80), index=True)
    entity_type: Mapped[str] = mapped_column(String(60), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    ip_address: Mapped[str] = mapped_column(String(64), default="127.0.0.1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


# ============================================================
# VENDORS & CERTIFICATIONS
# ============================================================


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vendor_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    company_name: Mapped[str] = mapped_column(String(200), index=True)
    contact_person: Mapped[str] = mapped_column(String(140))
    email: Mapped[str] = mapped_column(String(180), index=True)
    phone: Mapped[str] = mapped_column(String(40), default="")
    location: Mapped[str] = mapped_column(String(160), default="")
    state: Mapped[str] = mapped_column(String(80), default="")
    country: Mapped[str] = mapped_column(String(60), default="India")
    gstin: Mapped[str] = mapped_column(String(32), default="")
    material_categories: Mapped[list[str]] = mapped_column(JSON, default=list)
    manufacturing_capabilities: Mapped[list[str]] = mapped_column(JSON, default=list)
    production_capacity: Mapped[str] = mapped_column(String(180), default="")
    historical_orders: Mapped[int] = mapped_column(Integer, default=0)
    quality_score: Mapped[float] = mapped_column(Float, default=80.0)
    on_time_delivery_rate: Mapped[float] = mapped_column(Float, default=85.0)
    reliability_score: Mapped[float] = mapped_column(Float, default=82.0)
    rejection_rate: Mapped[float] = mapped_column(Float, default=1.5)
    avg_lead_time_days: Mapped[int] = mapped_column(Integer, default=30)
    risk_rating: Mapped[str] = mapped_column(String(20), default="LOW")  # LOW, MEDIUM, HIGH, CRITICAL
    approval_status: Mapped[str] = mapped_column(String(30), default="APPROVED")  # APPROVED, CONDITIONAL, SUSPENDED, PENDING
    total_awarded_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    certifications: Mapped[list["VendorCertification"]] = relationship(
        "VendorCertification", back_populates="vendor", cascade="all, delete-orphan"
    )
    performance_records: Mapped[list["VendorPerformanceRecord"]] = relationship(
        "VendorPerformanceRecord", back_populates="vendor", cascade="all, delete-orphan"
    )


class VendorCertification(Base):
    __tablename__ = "vendor_certifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), index=True)
    cert_name: Mapped[str] = mapped_column(String(160))
    cert_number: Mapped[str] = mapped_column(String(80), default="")
    issuing_body: Mapped[str] = mapped_column(String(160), default="")
    issue_date: Mapped[str] = mapped_column(String(20), default="")
    expiry_date: Mapped[str] = mapped_column(String(20), default="")
    status: Mapped[str] = mapped_column(String(24), default="VALID")  # VALID, EXPIRING_SOON, EXPIRED
    document_path: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    vendor: Mapped[Vendor] = relationship("Vendor", back_populates="certifications")


class VendorPerformanceRecord(Base):
    __tablename__ = "vendor_performance_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), index=True)
    period: Mapped[str] = mapped_column(String(24))  # e.g. 2026-Q1
    orders_delivered: Mapped[int] = mapped_column(Integer, default=0)
    on_time_count: Mapped[int] = mapped_column(Integer, default=0)
    rejected_lots: Mapped[int] = mapped_column(Integer, default=0)
    quality_index: Mapped[float] = mapped_column(Float, default=85.0)
    avg_delay_days: Mapped[float] = mapped_column(Float, default=0.0)
    spend_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))

    vendor: Mapped[Vendor] = relationship("Vendor", back_populates="performance_records")


# ============================================================
# MATERIAL MASTER, REQUISITIONS, BOM
# ============================================================


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    category: Mapped[str] = mapped_column(String(80), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    unit: Mapped[str] = mapped_column(String(24), default="nos")
    material_grade: Mapped[str] = mapped_column(String(100), default="")
    technical_attributes: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    tolerances: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    required_certifications: Mapped[list[str]] = mapped_column(JSON, default=list)
    drawing_reference: Mapped[str] = mapped_column(String(100), default="")
    preferred_supplier_ids: Mapped[list[int]] = mapped_column(JSON, default=list)
    estimated_unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    currency: Mapped[str] = mapped_column(String(8), default="INR")
    hsn_code: Mapped[str] = mapped_column(String(20), default="")
    default_gst_percent: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=Decimal("18.00"))
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MaterialRequisition(Base):
    __tablename__ = "material_requisitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    req_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    department: Mapped[str] = mapped_column(String(120))
    plant_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plants.id"), nullable=True)
    project_number: Mapped[str] = mapped_column(String(60), default="")
    required_delivery_date: Mapped[str] = mapped_column(String(20))
    priority: Mapped[str] = mapped_column(String(20), default="NORMAL")  # LOW, NORMAL, HIGH, URGENT
    technical_specs: Mapped[str] = mapped_column(Text, default="")
    estimated_budget: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    notes: Mapped[str] = mapped_column(Text, default="")
    bom_filename: Mapped[str] = mapped_column(String(240), default="")
    status: Mapped[str] = mapped_column(String(30), default="SUBMITTED")  # DRAFT, SUBMITTED, APPROVED, RFQ_CREATED, CLOSED
    created_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    plant: Mapped[Optional[Plant]] = relationship("Plant")
    lines: Mapped[list["RequisitionLine"]] = relationship(
        "RequisitionLine", back_populates="requisition", cascade="all, delete-orphan"
    )


class RequisitionLine(Base):
    __tablename__ = "requisition_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requisition_id: Mapped[int] = mapped_column(ForeignKey("material_requisitions.id", ondelete="CASCADE"), index=True)
    material_id: Mapped[Optional[int]] = mapped_column(ForeignKey("materials.id"), nullable=True)
    material_code: Mapped[str] = mapped_column(String(40), default="")
    material_name: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 4))
    unit: Mapped[str] = mapped_column(String(24))
    estimated_unit_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    technical_notes: Mapped[str] = mapped_column(Text, default="")

    requisition: Mapped[MaterialRequisition] = relationship("MaterialRequisition", back_populates="lines")


class BOMUpload(Base):
    __tablename__ = "bom_uploads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column(String(240))
    file_hash: Mapped[str] = mapped_column(String(64), default="")
    project_number: Mapped[str] = mapped_column(String(60), default="")
    plant_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plants.id"), nullable=True)
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="PREVIEW")  # PREVIEW, IMPORTED
    imported_requisition_id: Mapped[Optional[int]] = mapped_column(ForeignKey("material_requisitions.id"), nullable=True)
    rows_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    uploaded_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ============================================================
# RFQ MANAGEMENT
# ============================================================


class RFQ(Base):
    __tablename__ = "rfqs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_number: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(240))
    requisition_id: Mapped[Optional[int]] = mapped_column(ForeignKey("material_requisitions.id"), nullable=True)
    material_id: Mapped[Optional[int]] = mapped_column(ForeignKey("materials.id"), nullable=True)
    plant_id: Mapped[Optional[int]] = mapped_column(ForeignKey("plants.id"), nullable=True)
    department: Mapped[str] = mapped_column(String(120), default="Rolling Stock Procurement")
    category: Mapped[str] = mapped_column(String(80), default="Steel Plates")
    financial_year: Mapped[str] = mapped_column(String(16), default="FY 2026-27")
    issue_date: Mapped[str] = mapped_column(String(20))
    deadline: Mapped[str] = mapped_column(String(20))
    delivery_location: Mapped[str] = mapped_column(String(200), default="")
    delivery_schedule: Mapped[str] = mapped_column(String(200), default="")
    payment_terms: Mapped[str] = mapped_column(String(200), default="")
    warranty_terms: Mapped[str] = mapped_column(String(200), default="")
    freight_terms: Mapped[str] = mapped_column(String(200), default="")
    inspection_requirements: Mapped[str] = mapped_column(Text, default="")
    required_certificates: Mapped[list[str]] = mapped_column(JSON, default=list)
    submission_instructions: Mapped[str] = mapped_column(Text, default="")
    technical_specifications: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list)
    estimated_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(40), default="Draft", index=True)
    # States: Draft, Pending Review, Approved, Published, Quotation Received, Under Evaluation, Recommendation Ready, Closed, Cancelled
    lifecycle_stage: Mapped[int] = mapped_column(Integer, default=1)  # 1..7 for railway track stepper
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    approved_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    plant: Mapped[Optional[Plant]] = relationship("Plant")
    material: Mapped[Optional[Material]] = relationship("Material")
    lines: Mapped[list["RFQLine"]] = relationship("RFQLine", back_populates="rfq", cascade="all, delete-orphan")
    versions: Mapped[list["RFQVersion"]] = relationship("RFQVersion", back_populates="rfq", cascade="all, delete-orphan")
    invites: Mapped[list["RFQVendorInvite"]] = relationship("RFQVendorInvite", back_populates="rfq", cascade="all, delete-orphan")
    quotations: Mapped[list["Quotation"]] = relationship("Quotation", back_populates="rfq", cascade="all, delete-orphan")


class RFQLine(Base):
    __tablename__ = "rfq_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    material_id: Mapped[Optional[int]] = mapped_column(ForeignKey("materials.id"), nullable=True)
    material_code: Mapped[str] = mapped_column(String(40), default="")
    material_name: Mapped[str] = mapped_column(String(200))
    material_grade: Mapped[str] = mapped_column(String(100), default="")
    quantity: Mapped[Decimal] = mapped_column(Numeric(16, 4))
    unit: Mapped[str] = mapped_column(String(24))
    specifications: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    drawing_reference: Mapped[str] = mapped_column(String(100), default="")

    rfq: Mapped[RFQ] = relationship("RFQ", back_populates="lines")


class RFQVersion(Base):
    __tablename__ = "rfq_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    change_summary: Mapped[str] = mapped_column(String(300), default="Initial draft")
    created_by: Mapped[str] = mapped_column(String(140), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    rfq: Mapped[RFQ] = relationship("RFQ", back_populates="versions")


class RFQVendorInvite(Base):
    __tablename__ = "rfq_vendor_invites"
    __table_args__ = (UniqueConstraint("rfq_id", "vendor_id", name="uq_rfq_vendor"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="INVITED")  # INVITED, VIEWED, QUOTED, DECLINED
    invited_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    rfq: Mapped[RFQ] = relationship("RFQ", back_populates="invites")
    vendor: Mapped[Vendor] = relationship("Vendor")


# ============================================================
# QUOTATIONS & AI EXTRACTION
# ============================================================


class Quotation(Base):
    __tablename__ = "quotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quotation_number: Mapped[str] = mapped_column(String(60), index=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    quotation_date: Mapped[str] = mapped_column(String(20), default="")
    validity_date: Mapped[str] = mapped_column(String(20), default="")
    currency: Mapped[str] = mapped_column(String(8), default="INR")
    material_description: Mapped[str] = mapped_column(Text, default="")
    material_grade: Mapped[str] = mapped_column(String(100), default="")
    quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(16, 4), nullable=True)
    unit: Mapped[str] = mapped_column(String(24), default="")
    unit_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    discount_percent: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4), default=Decimal("0"))
    gst_percent: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 4), default=Decimal("18"))
    freight_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    insurance_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    packing_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    additional_charges: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), default=Decimal("0"))
    taxes_inclusive: Mapped[bool] = mapped_column(Boolean, default=False)
    freight_inclusive: Mapped[bool] = mapped_column(Boolean, default=False)
    delivery_lead_time_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    payment_terms: Mapped[str] = mapped_column(String(200), default="")
    warranty: Mapped[str] = mapped_column(String(200), default="")
    certifications_provided: Mapped[list[str]] = mapped_column(JSON, default=list)
    technical_specs_offered: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    commercial_conditions: Mapped[str] = mapped_column(Text, default="")

    # Document metadata
    original_filename: Mapped[str] = mapped_column(String(240), default="")
    stored_path: Mapped[str] = mapped_column(String(400), default="")
    file_mime: Mapped[str] = mapped_column(String(80), default="application/pdf")
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    sha256_hash: Mapped[str] = mapped_column(String(64), default="", index=True)
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    extraction_method: Mapped[str] = mapped_column(String(80), default="manual")
    extraction_status: Mapped[str] = mapped_column(String(30), default="PENDING_REVIEW")  # PROCESSING, PENDING_REVIEW, VERIFIED, NEEDS_ATTENTION
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    missing_fields: Mapped[list[str]] = mapped_column(JSON, default=list)
    prompt_injection_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_text_preview: Mapped[str] = mapped_column(Text, default="")
    turnaround_hours: Mapped[float] = mapped_column(Float, default=36.0)
    verified_by: Mapped[str] = mapped_column(String(140), default="")
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    rfq: Mapped[RFQ] = relationship("RFQ", back_populates="quotations")
    vendor: Mapped[Vendor] = relationship("Vendor")
    fields: Mapped[list["ExtractionField"]] = relationship(
        "ExtractionField", back_populates="quotation", cascade="all, delete-orphan"
    )
    corrections: Mapped[list["ExtractionCorrection"]] = relationship(
        "ExtractionCorrection", back_populates="quotation", cascade="all, delete-orphan"
    )


class ExtractionField(Base):
    __tablename__ = "extraction_fields"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quotation_id: Mapped[int] = mapped_column(ForeignKey("quotations.id", ondelete="CASCADE"), index=True)
    field_key: Mapped[str] = mapped_column(String(80), index=True)
    label: Mapped[str] = mapped_column(String(120))
    extracted_value: Mapped[str] = mapped_column(Text, default="")
    current_value: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(24), default="NEEDS_REVIEW")
    # VERIFIED (Green), NEEDS_REVIEW (Amber), MISSING (Red), CORRECTED (Blue)
    source_page: Mapped[int] = mapped_column(Integer, default=1)
    source_snippet: Mapped[str] = mapped_column(Text, default="")
    validation_message: Mapped[str] = mapped_column(String(300), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    quotation: Mapped[Quotation] = relationship("Quotation", back_populates="fields")


class ExtractionCorrection(Base):
    __tablename__ = "extraction_corrections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    quotation_id: Mapped[int] = mapped_column(ForeignKey("quotations.id", ondelete="CASCADE"), index=True)
    field_key: Mapped[str] = mapped_column(String(80))
    original_value: Mapped[str] = mapped_column(Text, default="")
    corrected_value: Mapped[str] = mapped_column(Text, default="")
    reviewer_name: Mapped[str] = mapped_column(String(140))
    reviewer_email: Mapped[str] = mapped_column(String(180))
    reason: Mapped[str] = mapped_column(String(300), default="Manual verification correction")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    quotation: Mapped[Quotation] = relationship("Quotation", back_populates="corrections")


# ============================================================
# EVALUATIONS, SCORING & RANKING
# ============================================================


class TechnicalEvaluation(Base):
    __tablename__ = "technical_evaluations"
    __table_args__ = (UniqueConstraint("rfq_id", "quotation_id", name="uq_tech_rfq_quote"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    quotation_id: Mapped[int] = mapped_column(ForeignKey("quotations.id", ondelete="CASCADE"), index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    overall_status: Mapped[str] = mapped_column(String(30))  # COMPLIANT, NON_COMPLIANT, REVIEW_REQUIRED, MISSING_EVIDENCE
    compliance_score: Mapped[float] = mapped_column(Float, default=0.0)
    passed_checks: Mapped[int] = mapped_column(Integer, default=0)
    total_checks: Mapped[int] = mapped_column(Integer, default=0)
    checks_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    rejection_reason: Mapped[str] = mapped_column(Text, default="")
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TechnicalException(Base):
    __tablename__ = "technical_exceptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evaluation_id: Mapped[int] = mapped_column(ForeignKey("technical_evaluations.id", ondelete="CASCADE"), index=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    spec_key: Mapped[str] = mapped_column(String(100))
    resolution: Mapped[str] = mapped_column(String(30))  # ACCEPTED_DEVIATION, WAIVED_WITH_CONDITION, UPHELD_REJECTION
    reason: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[str] = mapped_column(String(140))
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CommercialEvaluation(Base):
    __tablename__ = "commercial_evaluations"
    __table_args__ = (UniqueConstraint("rfq_id", "quotation_id", name="uq_comm_rfq_quote"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    quotation_id: Mapped[int] = mapped_column(ForeignKey("quotations.id", ondelete="CASCADE"), index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    currency_original: Mapped[str] = mapped_column(String(8), default="INR")
    exchange_rate_used: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("1.000000"))
    exchange_rate_source: Mapped[str] = mapped_column(String(120), default="Base INR")
    exchange_rate_date: Mapped[str] = mapped_column(String(20), default="")
    normalized_quantity: Mapped[Decimal] = mapped_column(Numeric(16, 4), default=Decimal("0"))
    normalized_unit: Mapped[str] = mapped_column(String(24), default="")
    basic_material_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    net_material_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    freight_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    insurance_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    packing_cost: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    additional_charges: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    total_landed_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 2), nullable=True)
    landed_cost_per_unit: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 4), nullable=True)
    calculation_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    issues_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ScoringConfig(Base):
    __tablename__ = "scoring_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="Standard Rolling Stock Policy")
    rfq_id: Mapped[Optional[int]] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=True, index=True)
    cost_weight: Mapped[float] = mapped_column(Float, default=40.0)
    delivery_weight: Mapped[float] = mapped_column(Float, default=25.0)
    quality_weight: Mapped[float] = mapped_column(Float, default=20.0)
    reliability_weight: Mapped[float] = mapped_column(Float, default=15.0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    saved_by: Mapped[str] = mapped_column(String(140), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class VendorRanking(Base):
    __tablename__ = "vendor_rankings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    quotation_id: Mapped[int] = mapped_column(ForeignKey("quotations.id", ondelete="CASCADE"), index=True)
    vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"), index=True)
    scoring_config_id: Mapped[Optional[int]] = mapped_column(ForeignKey("scoring_configs.id"), nullable=True)
    rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    eligible: Mapped[bool] = mapped_column(Boolean, default=True)
    ineligible_reason: Mapped[str] = mapped_column(String(300), default="")
    cost_score: Mapped[float] = mapped_column(Float, default=0.0)
    delivery_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.0)
    final_score: Mapped[float] = mapped_column(Float, default=0.0)
    explanation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# ============================================================
# RISK, WORKFLOW, APPROVALS, NOTIFICATIONS, RAG
# ============================================================


class RiskFlag(Base):
    __tablename__ = "risk_flags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[Optional[int]] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=True, index=True)
    vendor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vendors.id", ondelete="CASCADE"), nullable=True, index=True)
    quotation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("quotations.id", ondelete="CASCADE"), nullable=True)
    risk_type: Mapped[str] = mapped_column(String(60), index=True)
    severity: Mapped[str] = mapped_column(String(20), index=True)  # LOW, MEDIUM, HIGH, CRITICAL
    title: Mapped[str] = mapped_column(String(200))
    reason: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str] = mapped_column(Text, default="")
    suggested_action: Mapped[str] = mapped_column(Text, default="")
    statistical_metric: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(24), default="OPEN")  # OPEN, ACKNOWLEDGED, RESOLVED
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    recommended_vendor_id: Mapped[int] = mapped_column(ForeignKey("vendors.id"))
    recommended_quotation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("quotations.id"), nullable=True)
    final_score: Mapped[float] = mapped_column(Float, default=0.0)
    recommended_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    estimated_savings: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    rationale: Mapped[str] = mapped_column(Text, default="")
    evidence_summary: Mapped[list[str]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(30), default="PENDING_APPROVAL")  # PENDING_APPROVAL, APPROVED, REJECTED, REVISION_REQUESTED
    created_by: Mapped[str] = mapped_column(String(140), default="ProcureAI Decision Engine")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    rfq: Mapped[RFQ] = relationship("RFQ")
    vendor: Mapped[Vendor] = relationship("Vendor")


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rfq_id: Mapped[int] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"), index=True)
    recommendation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("recommendations.id"), nullable=True)
    approval_type: Mapped[str] = mapped_column(String(40), default="AWARD_RECOMMENDATION")  # RFQ_PUBLISH, AWARD_RECOMMENDATION, EXCEPTION_OVERRIDE
    title: Mapped[str] = mapped_column(String(220))
    summary: Mapped[str] = mapped_column(Text, default="")
    value_inr: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(24), default="PENDING", index=True)  # PENDING, APPROVED, REJECTED
    requested_by: Mapped[str] = mapped_column(String(140), default="")
    decided_by: Mapped[str] = mapped_column(String(140), default="")
    decision_reason: Mapped[str] = mapped_column(Text, default="")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    rfq: Mapped[RFQ] = relationship("RFQ")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    message: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(20), default="INFO")  # INFO, WARNING, CRITICAL, SUCCESS
    link: Mapped[str] = mapped_column(String(200), default="/dashboard")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DocumentChunk(Base):
    """RAG document chunk table. Uses JSON embeddings on SQLite; migrates to pgvector VECTOR in PostgreSQL."""

    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_type: Mapped[str] = mapped_column(String(40), index=True)  # rfq, quotation, vendor, technical, risk, material
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(240))
    content: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    embedding_json: Mapped[list[float]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
