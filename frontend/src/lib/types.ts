export interface User {
  id: number;
  email: string;
  full_name: string;
  role: string;
  role_label: string;
  department: string;
  designation: string;
  phone: string;
  plant_id: number | null;
  plant_name: string | null;
  vendor_id: number | null;
  is_active: boolean;
  last_login_at?: string | null;
}

export interface Plant {
  id: number;
  code: string;
  name: string;
  location: string;
  specialty: string;
}

export interface DashboardSummary {
  last_updated: string;
  kpis: {
    total_procurement_value: number;
    total_procurement_value_formatted: string;
    total_procurement_value_full: string;
    active_rfqs: number;
    total_rfqs: number;
    pending_quotations: number;
    total_quotations: number;
    registered_vendors: number;
    pending_approvals: number;
    technical_deviations: number;
    high_risk_vendors: number;
    estimated_savings: number;
    estimated_savings_formatted: string;
    avg_turnaround_hours: number;
    open_risk_flags: number;
    commercial_evals_count: number;
  };
  risk_summary: Record<string, number>;
  charts: {
    monthly_spend: { month: string; expenditure: number; budget: number; savings: number }[];
    rfq_status_dist: { status: string; count: number }[];
    category_spend: { category: string; value: number; formatted: string }[];
    vendor_performance: {
      vendor_code: string;
      name: string;
      full_name: string;
      quality: number;
      delivery: number;
      reliability: number;
      risk_rating: string;
    }[];
    turnaround_trend: { month: string; hours: number }[];
    delivery_trend: { month: string; otd: number; target: number }[];
    risk_heatmap: { category: string; LOW: number; MEDIUM: number; HIGH: number; CRITICAL: number }[];
  };
  recent_rfqs: {
    id: number;
    rfq_number: string;
    title: string;
    material: string;
    category: string;
    quantity: string;
    vendors_invited: number;
    quotations_received: number;
    estimated_value: number;
    estimated_value_formatted: string;
    status: string;
    lifecycle_stage: number;
    deadline: string;
    plant_name: string;
  }[];
  urgent_attention: {
    id: string;
    type: string;
    severity: string;
    title: string;
    detail: string;
    link: string;
  }[];
  approval_timeline: {
    id: number;
    title: string;
    approval_type: string;
    status: string;
    value_formatted: string;
    requested_by: string;
    decided_by: string;
    requested_at: string;
  }[];
}

export interface Material {
  id: number;
  material_code: string;
  name: string;
  category: string;
  description: string;
  unit: string;
  material_grade: string;
  technical_attributes: Record<string, string>;
  tolerances: Record<string, string>;
  required_certifications: string[];
  drawing_reference: string;
  estimated_unit_cost: number;
  estimated_unit_cost_formatted: string;
  currency: string;
  hsn_code: string;
  default_gst_percent: number;
  status: string;
}

export interface Vendor {
  id: number;
  vendor_code: string;
  company_name: string;
  contact_person: string;
  email: string;
  phone: string;
  location: string;
  state: string;
  country: string;
  gstin: string;
  material_categories: string[];
  manufacturing_capabilities: string[];
  production_capacity: string;
  historical_orders: number;
  quality_score: number;
  on_time_delivery_rate: number;
  reliability_score: number;
  rejection_rate: number;
  avg_lead_time_days: number;
  risk_rating: string;
  approval_status: string;
  total_awarded_value: number;
  total_awarded_formatted: string;
  certifications_count: number;
  expired_certs_count: number;
  certifications: {
    id: number;
    cert_name: string;
    cert_number: string;
    issuing_body: string;
    issue_date: string;
    expiry_date: string;
    status: string;
  }[];
  match_score?: number;
  match_reasons?: string[];
}

export interface RFQItem {
  id: number;
  rfq_number: string;
  title: string;
  requisition_id: number | null;
  material_id: number | null;
  plant_id: number | null;
  plant_name: string;
  department: string;
  category: string;
  financial_year: string;
  issue_date: string;
  deadline: string;
  estimated_value: number;
  estimated_value_formatted: string;
  estimated_value_full: string;
  status: string;
  lifecycle_stage: number;
  version: number;
  missing_fields: string[];
  vendors_invited: number;
  quotations_received: number;
  delivery_location?: string;
  delivery_schedule?: string;
  payment_terms?: string;
  warranty_terms?: string;
  freight_terms?: string;
  inspection_requirements?: string;
  required_certificates?: string[];
  submission_instructions?: string;
  technical_specifications?: Record<string, string>;
  lines?: {
    id: number;
    material_code: string;
    material_name: string;
    material_grade: string;
    quantity: number;
    unit: string;
    drawing_reference: string;
  }[];
  invites?: {
    id: number;
    vendor_id: number;
    vendor_code: string;
    company_name: string;
    email: string;
    risk_rating: string;
    status: string;
  }[];
  versions?: {
    version: number;
    change_summary: string;
    created_by: string;
    created_at: string;
  }[];
  quotations?: {
    id: number;
    quotation_number: string;
    vendor_id: number;
    vendor_name: string;
    unit_price: number | null;
    currency: string;
    delivery_lead_time_days: number | null;
    extraction_status: string;
    overall_confidence: number;
    missing_fields: string[];
  }[];
}

export interface ExtractionFieldItem {
  id: number;
  field_key: string;
  label: string;
  extracted_value: string;
  current_value: string;
  confidence: number;
  status: string;
  source_page: number;
  source_snippet: string;
  validation_message: string;
}

export interface QuotationItem {
  id: number;
  quotation_number: string;
  rfq_id: number;
  rfq_number: string;
  rfq_title: string;
  vendor_id: number;
  vendor_name: string;
  vendor_code: string;
  quotation_date: string;
  validity_date: string;
  currency: string;
  material_description: string;
  material_grade: string;
  quantity: number | null;
  unit: string;
  unit_price: number | null;
  discount_percent: number;
  gst_percent: number | null;
  freight_cost: number | null;
  insurance_cost: number | null;
  delivery_lead_time_days: number | null;
  payment_terms: string;
  warranty: string;
  certifications_provided: string[];
  original_filename: string;
  file_mime: string;
  sha256_hash: string;
  page_count: number;
  extraction_method: string;
  extraction_status: string;
  overall_confidence: number;
  missing_fields: string[];
  prompt_injection_flagged: boolean;
  verified_by: string;
  verified_at: string | null;
  created_at: string;
  has_file: boolean;
  est_basic_formatted: string;
  raw_text_preview?: string;
  fields?: ExtractionFieldItem[];
  corrections?: {
    id: number;
    field_key: string;
    original_value: string;
    corrected_value: string;
    reviewer_name: string;
    reason: string;
    created_at: string;
  }[];
}

export interface RankingRow {
  rfq_id: number;
  quotation_id: number;
  quotation_number: string;
  vendor_id: number;
  vendor_name: string;
  vendor_code: string;
  risk_rating: string;
  technical_status: string;
  compliance_score: number;
  rejection_reason: string;
  total_landed_cost: number | null;
  total_landed_cost_formatted: string;
  total_landed_cost_full: string;
  delivery_lead_time_days: number | null;
  quality_score: number;
  reliability_score: number;
  on_time_delivery_rate: number;
  eligible: boolean;
  ineligible_reason: string;
  rank: number | null;
  cost_score: number;
  delivery_score: number;
  final_score: number;
  explanation: string;
  previous_rank?: number | null;
  previous_score?: number;
  score_delta?: number;
}
