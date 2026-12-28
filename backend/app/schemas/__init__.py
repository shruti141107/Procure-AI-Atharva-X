from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- AUTH ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)
    remember_me: bool = False


class PasswordResetRequest(BaseModel):
    email: EmailStr
    new_password: Optional[str] = None


class UserOut(ORMBase):
    id: int
    email: str
    full_name: str
    role: str
    role_label: str = ""
    department: str
    designation: str
    phone: str
    plant_id: Optional[int] = None
    plant_name: Optional[str] = None
    vendor_id: Optional[int] = None
    is_active: bool
    last_login_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=140)
    password: str = Field(min_length=8, max_length=128)
    role: str
    department: str = "Procurement"
    designation: str = ""
    phone: str = ""
    plant_id: Optional[int] = None
    vendor_id: Optional[int] = None


# --- MATERIALS ---
class MaterialCreate(BaseModel):
    material_code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=200)
    category: str
    description: str = ""
    unit: str = "nos"
    material_grade: str = ""
    technical_attributes: dict[str, Any] = Field(default_factory=dict)
    tolerances: dict[str, Any] = Field(default_factory=dict)
    required_certifications: list[str] = Field(default_factory=list)
    drawing_reference: str = ""
    preferred_supplier_ids: list[int] = Field(default_factory=list)
    estimated_unit_cost: Decimal = Decimal("0")
    currency: str = "INR"
    hsn_code: str = ""
    default_gst_percent: Decimal = Decimal("18.00")
    status: str = "ACTIVE"


class MaterialUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    unit: Optional[str] = None
    material_grade: Optional[str] = None
    technical_attributes: Optional[dict[str, Any]] = None
    tolerances: Optional[dict[str, Any]] = None
    required_certifications: Optional[list[str]] = None
    drawing_reference: Optional[str] = None
    estimated_unit_cost: Optional[Decimal] = None
    status: Optional[str] = None


# --- REQUISITIONS ---
class RequisitionLineIn(BaseModel):
    material_id: Optional[int] = None
    material_code: str = ""
    material_name: str
    quantity: Decimal = Field(gt=0)
    unit: str = "nos"
    estimated_unit_cost: Decimal = Decimal("0")
    technical_notes: str = ""


class RequisitionCreate(BaseModel):
    department: str
    plant_id: Optional[int] = None
    project_number: str = ""
    required_delivery_date: str
    priority: str = "NORMAL"
    technical_specs: str = ""
    estimated_budget: Decimal = Decimal("0")
    notes: str = ""
    lines: list[RequisitionLineIn] = Field(min_length=1)


# --- RFQ ---
class RFQCreate(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    requisition_id: Optional[int] = None
    material_id: Optional[int] = None
    plant_id: Optional[int] = None
    department: str = "Rolling Stock Procurement"
    category: str = "Steel Plates"
    financial_year: str = "FY 2026-27"
    deadline: str
    delivery_location: str = ""
    delivery_schedule: str = ""
    payment_terms: str = ""
    warranty_terms: str = ""
    freight_terms: str = ""
    inspection_requirements: str = ""
    required_certificates: list[str] = Field(default_factory=list)
    submission_instructions: str = ""
    technical_specifications: dict[str, Any] = Field(default_factory=dict)
    vendor_ids: list[int] = Field(default_factory=list)
    lines: list[dict[str, Any]] = Field(default_factory=list)


class RFQUpdate(BaseModel):
    title: Optional[str] = None
    deadline: Optional[str] = None
    delivery_location: Optional[str] = None
    delivery_schedule: Optional[str] = None
    payment_terms: Optional[str] = None
    warranty_terms: Optional[str] = None
    freight_terms: Optional[str] = None
    inspection_requirements: Optional[str] = None
    required_certificates: Optional[list[str]] = None
    submission_instructions: Optional[str] = None
    technical_specifications: Optional[dict[str, Any]] = None
    status: Optional[str] = None
    change_summary: str = "Updated RFQ draft"


# --- QUOTATION & EXTRACTION ---
class FieldCorrectionIn(BaseModel):
    field_key: str
    corrected_value: str
    reason: str = "Verified against source document"


class QuotationVerifyIn(BaseModel):
    notes: str = ""


# --- TECHNICAL EXCEPTION ---
class ExceptionResolveIn(BaseModel):
    spec_key: str
    resolution: str = Field(pattern="^(ACCEPTED_DEVIATION|WAIVED_WITH_CONDITION|UPHELD_REJECTION)$")
    reason: str = Field(min_length=5)
    evidence: str = ""


# --- SCORING / WHAT-IF ---
class ScoringWeightsIn(BaseModel):
    cost_weight: float = Field(ge=0, le=100)
    delivery_weight: float = Field(ge=0, le=100)
    quality_weight: float = Field(ge=0, le=100)
    reliability_weight: float = Field(ge=0, le=100)
    name: str = "Custom Policy"
    rfq_id: Optional[int] = None

    @field_validator("reliability_weight")
    @classmethod
    def check_total(cls, v: float, info):
        data = info.data
        total = (
            data.get("cost_weight", 0)
            + data.get("delivery_weight", 0)
            + data.get("quality_weight", 0)
            + v
        )
        if abs(total - 100.0) > 0.01:
            raise ValueError(f"Weights must sum to 100% (got {total:.2f}%)")
        return v


# --- VENDORS ---
class VendorCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    contact_person: str
    email: EmailStr
    phone: str = ""
    location: str = ""
    state: str = ""
    country: str = "India"
    gstin: str = ""
    material_categories: list[str] = Field(default_factory=list)
    manufacturing_capabilities: list[str] = Field(default_factory=list)
    production_capacity: str = ""
    approval_status: str = "APPROVED"


class ApprovalDecisionIn(BaseModel):
    decision: str = Field(pattern="^(APPROVED|REJECTED)$")
    reason: str = Field(min_length=5)


class AssistantQueryIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    rfq_id: Optional[int] = None
