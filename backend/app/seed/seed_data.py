from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, sha256_bytes
from app.models import (
    RFQ,
    ApprovalRequest,
    AuditLog,
    CommercialEvaluation,
    ExchangeRate,
    ExtractionField,
    Material,
    MaterialRequisition,
    Notification,
    Plant,
    Quotation,
    Recommendation,
    RequisitionLine,
    RFQLine,
    RFQVendorInvite,
    RFQVersion,
    ScoringConfig,
    SystemSetting,
    TechnicalEvaluation,
    User,
    Vendor,
    VendorCertification,
    VendorPerformanceRecord,
    VendorRanking,
)
from app.services.commercial_engine import calculate_commercial_evaluation
from app.services.rag_service import rebuild_knowledge_index
from app.services.ranking_engine import compute_vendor_rankings
from app.services.report_service import build_sample_quotation_pdf
from app.services.risk_engine import run_risk_intelligence_scan
from app.services.technical_engine import evaluate_technical_compliance


def seed_database(db: Session) -> None:
    """Idempotently seed ProcureAI with rich, realistic Indian railway manufacturing data."""
    if db.query(User).first() is not None:
        return

    now = datetime.now(timezone.utc)

    # 1. PLANTS (Inspired by Eastern India rolling stock manufacturing units)
    plants = [
        Plant(code="PLT-AGP", name="Agarpara Works", location="Belghoria Expressway, North 24 Parganas", state="West Bengal", specialty="BOXNHL & BCNHL Freight Wagon Assembly"),
        Plant(code="PLT-BLG", name="Belgharia Heavy Engineering", location="Belgharia, Kolkata", state="West Bengal", specialty="Cast Steel Bogies, Couplers & Draft Gear"),
        Plant(code="PLT-SDP", name="Sodepur Fabrication Unit", location="Sodepur, Kolkata", state="West Bengal", specialty="Centre Sills, Underframes & Steel Plates"),
        Plant(code="PLT-URP", name="Urla Rolling Stock Bay", location="Urla Industrial Area, Raipur", state="Chhattisgarh", specialty="Special Purpose Wagons & Brake Rigging"),
    ]
    db.add_all(plants)
    db.flush()

    # 2. EXCHANGE RATES & SYSTEM SETTINGS
    db.add_all(
        [
            ExchangeRate(currency_from="USD", currency_to="INR", rate=Decimal("84.500000"), source="RBI Reference Rate", effective_date="2026-12-27"),
            ExchangeRate(currency_from="EUR", currency_to="INR", rate=Decimal("91.200000"), source="RBI Reference Rate", effective_date="2026-12-27"),
            SystemSetting(key="default_scoring_weights", value={"cost": 40, "delivery": 25, "quality": 20, "reliability": 15}, description="Default weighted evaluation policy for rolling stock RFQs"),
            SystemSetting(key="tax_policy", value={"default_gst_percent": 18, "prevent_double_counting": True}, description="Standard GST handling for domestic railway supply orders"),
            SystemSetting(key="ai_guardrails", value={"treat_docs_untrusted": True, "never_invent_missing_fields": True, "deterministic_math_only": True}, description="Safety rules governing extraction and scoring engines"),
        ]
    )

    # 3. DEFAULT SCORING CONFIG
    default_cfg = ScoringConfig(
        name="Standard Rolling Stock Policy",
        rfq_id=None,
        cost_weight=40.0,
        delivery_weight=25.0,
        quality_weight=20.0,
        reliability_weight=15.0,
        is_active=True,
        saved_by="System Policy",
    )
    db.add(default_cfg)
    db.flush()

    # 4. VENDORS (10 realistic railway manufacturing suppliers)
    vendor_specs = [
        {
            "vendor_code": "VND-1001", "company_name": "Kalinga Special Steels Ltd", "contact_person": "Rajesh Patnaik",
            "email": "bids@kalingasteel.in", "phone": "+91-674-2589100", "location": "Kalinganagar", "state": "Odisha",
            "gstin": "21AABCK4421M1Z5", "material_categories": ["Steel Plates", "Fabricated Components"],
            "manufacturing_capabilities": ["Hot Rolling Mill", "Ultrasonic Plate Testing", "Cortan/Weathering Steel"],
            "production_capacity": "18,000 MT/month", "historical_orders": 64, "quality_score": 94.5,
            "on_time_delivery_rate": 93.8, "reliability_score": 92.4, "rejection_rate": 0.9, "avg_lead_time_days": 22,
            "risk_rating": "LOW", "approval_status": "APPROVED", "total_awarded_value": Decimal("184500000"),
            "certs": [("ISO 9001:2015", "ISO-KSL-9921", "TUV Rheinland", "2024-03-10", "2027-03-09", "VALID"),
                      ("RDSO Approval (IS 2062)", "RDSO/STL/2024/118", "RDSO Lucknow", "2024-06-01", "2028-05-31", "VALID"),
                      ("BIS License CM/L-510", "CML-510291", "BIS India", "2024-01-15", "2027-06-15", "VALID")],
        },
        {
            "vendor_code": "VND-1002", "company_name": "Deccan Foundry & Forgings Pvt Ltd", "contact_person": "Suresh Kulkarni",
            "email": "tenders@deccanfoundry.in", "phone": "+91-20-27490312", "location": "Pune", "state": "Maharashtra",
            "gstin": "27AABCD8810F1Z2", "material_categories": ["Bogie Assemblies", "Railway Couplers", "Axles"],
            "manufacturing_capabilities": ["Steel Casting", "CNC Heavy Machining", "Magnetic Particle Inspection"],
            "production_capacity": "420 bogie sets/month", "historical_orders": 48, "quality_score": 91.2,
            "on_time_delivery_rate": 89.6, "reliability_score": 88.9, "rejection_rate": 1.4, "avg_lead_time_days": 34,
            "risk_rating": "LOW", "approval_status": "APPROVED", "total_awarded_value": Decimal("142000000"),
            "certs": [("ISO 9001:2015", "ISO-DFF-4120", "DNV GL", "2024-05-01", "2027-04-30", "VALID"),
                      ("RDSO WD-85016 (CASNUB)", "RDSO/BG/2023/442", "RDSO Lucknow", "2023-08-12", "2027-08-11", "VALID")],
        },
        {
            "vendor_code": "VND-1003", "company_name": "Hooghly Rail Components Co", "contact_person": "Anirban Chatterjee",
            "email": "sales@hooghlyrail.in", "phone": "+91-33-26712240", "location": "Howrah", "state": "West Bengal",
            "gstin": "19AABCH7712K1Z8", "material_categories": ["Steel Plates", "Brake Beam Assemblies", "Centre Sill Assemblies"],
            "manufacturing_capabilities": ["Heavy Plate Bending", "Submerged Arc Welding", "Shot Blasting"],
            "production_capacity": "4,500 MT/month", "historical_orders": 39, "quality_score": 78.4,
            "on_time_delivery_rate": 72.1, "reliability_score": 74.5, "rejection_rate": 4.3, "avg_lead_time_days": 38,
            "risk_rating": "HIGH", "approval_status": "CONDITIONAL", "total_awarded_value": Decimal("62500000"),
            "certs": [("ISO 9001:2015", "ISO-HRC-1029", "SGS India", "2023-04-12", "2027-01-18", "EXPIRING_SOON"),
                      ("RDSO Structural Fab", "RDSO/FAB/2021/077", "RDSO Lucknow", "2021-10-01", "2026-09-30", "EXPIRED")],
        },
        {
            "vendor_code": "VND-1004", "company_name": "Durgapur Alloy & Wheel Corp", "contact_person": "Manoj Sengupta",
            "email": "quotes@durgapuralloy.in", "phone": "+91-343-2548811", "location": "Durgapur", "state": "West Bengal",
            "gstin": "19AABCD3309Q1Z4", "material_categories": ["Railway Wheelsets", "Axles", "Steel Plates"],
            "manufacturing_capabilities": ["Wheel Forging Press", "Heat Treatment", "Ultrasonic Axle Testing"],
            "production_capacity": "1,600 wheelsets/month", "historical_orders": 52, "quality_score": 92.8,
            "on_time_delivery_rate": 91.5, "reliability_score": 90.2, "rejection_rate": 1.1, "avg_lead_time_days": 28,
            "risk_rating": "LOW", "approval_status": "APPROVED", "total_awarded_value": Decimal("198000000"),
            "certs": [("ISO 9001:2015", "ISO-DAW-7741", "Bureau Veritas", "2024-02-01", "2027-01-31", "VALID"),
                      ("RDSO IRS R-19/93", "RDSO/WHL/2024/009", "RDSO Lucknow", "2024-04-01", "2028-03-31", "VALID")],
        },
        {
            "vendor_code": "VND-1005", "company_name": "Bharat Precision Brake Systems", "contact_person": "Deepak Verma",
            "email": "rfq@bharatbrakes.in", "phone": "+91-44-26250041", "location": "Ambattur, Chennai", "state": "Tamil Nadu",
            "gstin": "33AABCB5529N1Z9", "material_categories": ["Brake Systems", "Brake Beam Assemblies"],
            "manufacturing_capabilities": ["Pneumatic Air Brake Testing", "Distributor Valve Calibration", "CNC Assembly"],
            "production_capacity": "950 air brake sets/month", "historical_orders": 44, "quality_score": 95.1,
            "on_time_delivery_rate": 94.2, "reliability_score": 93.8, "rejection_rate": 0.6, "avg_lead_time_days": 20,
            "risk_rating": "LOW", "approval_status": "APPROVED", "total_awarded_value": Decimal("94000000"),
            "certs": [("ISO/TS 22163 (IRIS)", "IRIS-BPB-3011", "TUV SUD", "2024-07-01", "2027-06-30", "VALID"),
                      ("RDSO Air Brake System", "RDSO/BRK/2024/204", "RDSO Lucknow", "2024-01-15", "2028-01-14", "VALID")],
        },
        {
            "vendor_code": "VND-1006", "company_name": "Vidarbha Heavy Castings", "contact_person": "Nitin Deshmukh",
            "email": "sales@vidarbhacast.in", "phone": "+91-712-2745199", "location": "Nagpur", "state": "Maharashtra",
            "gstin": "27AABCV1192R1Z1", "material_categories": ["Bogie Assemblies", "Railway Couplers"],
            "manufacturing_capabilities": ["Electric Arc Furnace", "Shell Molding", "Radiography NDT"],
            "production_capacity": "280 bogie sets/month", "historical_orders": 29, "quality_score": 84.0,
            "on_time_delivery_rate": 79.4, "reliability_score": 80.5, "rejection_rate": 2.9, "avg_lead_time_days": 40,
            "risk_rating": "MEDIUM", "approval_status": "APPROVED", "total_awarded_value": Decimal("48000000"),
            "certs": [("ISO 9001:2015", "ISO-VHC-8840", "IRClass", "2024-04-10", "2027-04-09", "VALID")],
        },
        {
            "vendor_code": "VND-1007", "company_name": "Chota Nagpur Fasteners & Springs", "contact_person": "Rakesh Tiwari",
            "email": "commercial@cnfasteners.in", "phone": "+91-657-2429901", "location": "Jamshedpur", "state": "Jharkhand",
            "gstin": "20AABCC9082P1Z7", "material_categories": ["Fasteners", "Suspension Systems"],
            "manufacturing_capabilities": ["Cold Heading", "Hot Coil Spring Forming", "Zinc-Flake Coating"],
            "production_capacity": "650 MT/month", "historical_orders": 57, "quality_score": 88.7,
            "on_time_delivery_rate": 86.2, "reliability_score": 87.1, "rejection_rate": 1.8, "avg_lead_time_days": 16,
            "risk_rating": "LOW", "approval_status": "APPROVED", "total_awarded_value": Decimal("38200000"),
            "certs": [("ISO 9001:2015", "ISO-CNF-5122", "Bureau Veritas", "2024-08-01", "2027-07-31", "VALID")],
        },
        {
            "vendor_code": "VND-1008", "company_name": "RheinStahl Rail GmbH", "contact_person": "Lukas Weber",
            "email": "export@rheinstahl-rail.example", "phone": "+49-201-5550192", "location": "Essen", "state": "NRW",
            "country": "Germany", "gstin": "EXEMPT-IMPORT-EU", "material_categories": ["Bearings", "Axles", "Railway Wheelsets"],
            "manufacturing_capabilities": ["Cartridge Tapered Roller Bearings", "EN 13262 Forged Wheels"],
            "production_capacity": "12,000 bearings/month", "historical_orders": 18, "quality_score": 96.4,
            "on_time_delivery_rate": 83.5, "reliability_score": 91.0, "rejection_rate": 0.4, "avg_lead_time_days": 52,
            "risk_rating": "MEDIUM", "approval_status": "APPROVED", "total_awarded_value": Decimal("71000000"),
            "certs": [("ISO/TS 22163 (IRIS)", "IRIS-RSR-9002", "TUV Nord", "2024-09-01", "2027-08-31", "VALID"),
                      ("EN 12080 Bearing Cert", "EN-12080-441", "DB Systemtechnik", "2023-11-01", "2027-10-31", "VALID")],
        },
        {
            "vendor_code": "VND-1009", "company_name": "Kaveri WeldTech Industries", "contact_person": "Karthik Subramanian",
            "email": "orders@kaveriweld.in", "phone": "+91-422-2590112", "location": "Coimbatore", "state": "Tamil Nadu",
            "gstin": "33AABCK7814T1Z6", "material_categories": ["Welding Consumables", "Electrical Systems"],
            "manufacturing_capabilities": ["Flux-Cored Wire Drawing", "SAW Flux Manufacturing"],
            "production_capacity": "320 MT/month", "historical_orders": 33, "quality_score": 89.5,
            "on_time_delivery_rate": 90.4, "reliability_score": 88.2, "rejection_rate": 1.2, "avg_lead_time_days": 14,
            "risk_rating": "LOW", "approval_status": "APPROVED", "total_awarded_value": Decimal("24500000"),
            "certs": [("AWS A5.1 / IRS M-28", "AWS-KW-1102", "Lloyds Register", "2024-03-01", "2027-02-28", "VALID")],
        },
        {
            "vendor_code": "VND-1010", "company_name": "Eastern Fabrication Works", "contact_person": "Pradeep Mondal",
            "email": "bids@easternfab.in", "phone": "+91-33-25387710", "location": "Kalyani", "state": "West Bengal",
            "gstin": "19AABCE6011D1Z3", "material_categories": ["Centre Sill Assemblies", "Fabricated Components", "Steel Plates"],
            "manufacturing_capabilities": ["Laser Cutting", "Gantry Welding", "Prime Painting"],
            "production_capacity": "1,200 MT/month", "historical_orders": 15, "quality_score": 73.2,
            "on_time_delivery_rate": 68.5, "reliability_score": 71.0, "rejection_rate": 5.1, "avg_lead_time_days": 45,
            "risk_rating": "CRITICAL", "approval_status": "SUSPENDED", "total_awarded_value": Decimal("18900000"),
            "certs": [("ISO 9001:2015", "ISO-EFW-2211", "Independent Audit", "2022-05-01", "2026-04-30", "EXPIRED")],
        },
    ]

    vendors: list[Vendor] = []
    for vs in vendor_specs:
        certs = vs.pop("certs")
        v = Vendor(**vs)
        for c_name, c_num, body, idate, edate, st in certs:
            v.certifications.append(VendorCertification(cert_name=c_name, cert_number=c_num, issuing_body=body, issue_date=idate, expiry_date=edate, status=st))
        for q_i, per in enumerate(["2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"]):
            delivered = max(3, int(v.historical_orders / 8))
            on_time = max(1, int(round(delivered * (v.on_time_delivery_rate / 100.0))))
            v.performance_records.append(
                VendorPerformanceRecord(
                    period=per,
                    orders_delivered=delivered,
                    on_time_count=on_time,
                    rejected_lots=1 if v.rejection_rate > 3.5 and q_i % 2 == 0 else 0,
                    quality_index=round(min(99.0, max(65.0, v.quality_score + (q_i - 1.5) * 1.1)), 1),
                    avg_delay_days=round(max(0.0, (100 - v.on_time_delivery_rate) * 0.28), 1),
                    spend_value=(v.total_awarded_value / Decimal("8")).quantize(Decimal("0.01")),
                )
            )
        vendors.append(v)
    db.add_all(vendors)
    db.flush()

    # 5. USERS (All 7 RBAC roles!)
    demo_pw = hash_password("ProcureAI@2027")
    users = [
        User(email="admin@procureai.rail", full_name="Arjun Mehta", password_hash=demo_pw, role="super_admin", department="IT & Enterprise Systems", designation="VP Digital Procurement", plant_id=plants[0].id),
        User(email="officer@procureai.rail", full_name="Priya Banerjee", password_hash=demo_pw, role="procurement_officer", department="Strategic Sourcing", designation="Senior Procurement Officer", plant_id=plants[0].id),
        User(email="tech@procureai.rail", full_name="Dr. Vikram Rao", password_hash=demo_pw, role="technical_evaluator", department="Rolling Stock Design", designation="Chief Metallurgical Engineer", plant_id=plants[1].id),
        User(email="finance@procureai.rail", full_name="Sneha Kulkarni", password_hash=demo_pw, role="finance_officer", department="Costing & Finance", designation="Deputy Finance Controller", plant_id=plants[0].id),
        User(email="manager@procureai.rail", full_name="Subir Chakraborty", password_hash=demo_pw, role="procurement_manager", department="Materials Management", designation="GM Procurement", plant_id=plants[0].id),
        User(email="vendor@kalingasteel.in", full_name="Rajesh Patnaik", password_hash=demo_pw, role="vendor", department="External Supplier", designation="Key Account Director", vendor_id=vendors[0].id),
        User(email="auditor@procureai.rail", full_name="Meera Nair", password_hash=demo_pw, role="auditor", department="Internal Audit & Vigilance", designation="Chief Procurement Auditor", plant_id=plants[0].id),
    ]
    db.add_all(users)
    db.flush()

    # 6. MATERIALS (14 Railway Manufacturing Categories)
    mat_specs = [
        ("STL-PL-12MM", "High Tensile Structural Steel Plate 12mm", "Steel Plates", "MT", "IS 2062 E350", "DRG/WGN/PL-1204", Decimal("68500"), {"material_grade": "IS 2062 E350", "thickness_mm": "12 mm", "tensile_strength": "min 490 MPa", "yield_strength": "min 350 MPa", "elongation": "min 20%", "ultrasonic_test": "Class B EN 10160"}, ["ISO 9001:2015", "RDSO Approval (IS 2062)", "BIS License CM/L-510"]),
        ("BOG-CAS-22HS", "CASNUB 22HS Bogie Frame Assembly", "Bogie Assemblies", "set", "IRS M-2 Cast Steel", "RDSO/WD-85016", Decimal("295000"), {"material_grade": "IRS M-2 Cast Steel", "axle_load": "22.9 tonnes", "tensile_strength": "min 480 MPa", "wheel_base": "2000 mm"}, ["ISO 9001:2015", "RDSO WD-85016 (CASNUB)"]),
        ("CPL-CBC-HT", "High Tensile Centre Buffer Coupler (Non-Transition)", "Railway Couplers", "nos", "AAR Grade E", "RDSO/WD-80025", Decimal("78000"), {"material_grade": "AAR Grade E", "tensile_strength": "min 827 MPa", "weight_kg": "410 kg"}, ["ISO 9001:2015", "RDSO Approval"]),
        ("BRK-BM-UNIT", "Unitized Freight Wagon Brake Beam Assembly", "Brake Beam Assemblies", "nos", "IS 2062 E250", "RDSO/WD-96012", Decimal("18400"), {"material_grade": "IS 2062 E250", "proof_load": "min 110 kN"}, ["ISO 9001:2015"]),
        ("CSL-BOXNHL-01", "BOXNHL Centre Sill Sub-Assembly (Rolled Z-Section)", "Centre Sill Assemblies", "set", "IRSM-41 Corten", "TEX/CSL/2026-09", Decimal("215000"), {"material_grade": "IRSM-41 Corten", "length_mm": "9784 mm", "thickness_mm": "12 mm"}, ["ISO 9001:2015", "RDSO Structural Fab"]),
        ("WHL-BG-915", "Solid Forged BG Freight Wheelset (915mm Tread)", "Railway Wheelsets", "set", "IRS R-19/93", "RDSO/W-1201", Decimal("248000"), {"material_grade": "IRS R-19/93", "diameter_mm": "915 mm", "hardness_bhn": "min 255 BHN"}, ["ISO 9001:2015", "RDSO IRS R-19/93"]),
        ("AXL-BG-22T", "Forged Freight Wagon Axle (22.9T Load)", "Axles", "nos", "IRS R-16/95", "RDSO/AX-229", Decimal("52000"), {"material_grade": "IRS R-16/95", "tensile_strength": "min 550 MPa"}, ["ISO 9001:2015"]),
        ("BRG-CTRB-E", "Cartridge Tapered Roller Bearing (Class E)", "Bearings", "nos", "EN 12080 Steel", "RDSO/WD-88014", Decimal("29500"), {"material_grade": "EN 12080", "class_rating": "Class E 6x11"}, ["ISO/TS 22163 (IRIS)", "EN 12080 Bearing Cert"]),
        ("BRK-AIR-BG", "Twin-Pipe Graduated Release Air Brake System", "Brake Systems", "set", "IS 15103", "RDSO/BRK-044", Decimal("142000"), {"material_grade": "IS 15103", "test_pressure": "min 6 bar"}, ["ISO/TS 22163 (IRIS)", "RDSO Air Brake System"]),
        ("SUS-COIL-22", "Helical Suspension Coil Spring Set (Outer+Inner)", "Suspension Systems", "set", "IS 3195 60Si7", "RDSO/SP-22HS", Decimal("14200"), {"material_grade": "IS 3195 60Si7"}, ["ISO 9001:2015"]),
        ("FST-HT-M20", "High Tensile Structural Bolts & Locknuts M20", "Fasteners", "kg", "Grade 10.9", "IS 1364", Decimal("165"), {"material_grade": "Grade 10.9"}, ["ISO 9001:2015"]),
        ("ELC-HNS-04", "Wagon Underframe Wiring & Sensor Harness Kit", "Electrical Systems", "set", "FR-LSH Copper", "TEX/ELC/019", Decimal("38000"), {"material_grade": "FR-LSH"}, ["ISO 9001:2015"]),
        ("FAB-DR-LOCK", "Side Discharge Door Locking Mechanism Kit", "Fabricated Components", "set", "IS 2062 E250", "TEX/FAB/402", Decimal("26800"), {"material_grade": "IS 2062 E250"}, ["ISO 9001:2015"]),
        ("WLD-SAW-WIRE", "SAW Welding Wire EM12K (4.0mm Coil)", "Welding Consumables", "MT", "AWS A5.17 EM12K", "IRS/M-28", Decimal("128000"), {"material_grade": "AWS A5.17 EM12K"}, ["AWS A5.1 / IRS M-28"]),
    ]
    materials: list[Material] = []
    for code, name, cat, unit, grade, drg, cost, attrs, certs in mat_specs:
        materials.append(
            Material(
                material_code=code, name=name, category=cat, description=f"Railway rolling stock grade {name} for freight wagon production.",
                unit=unit, material_grade=grade, drawing_reference=drg, estimated_unit_cost=cost,
                technical_attributes=attrs, required_certifications=certs, hsn_code="7208" if "Steel" in cat else "8607",
                tolerances={"dimensional": "±0.5 mm" if "Steel" in cat else "Per RDSO drawing"},
            )
        )
    db.add_all(materials)
    db.flush()

    # 7. MATERIAL REQUISITIONS
    reqs = [
        MaterialRequisition(
            req_number="MR-2026-4011", department="Wagon Fabrication — Bay 2", plant_id=plants[0].id,
            project_number="IR-BOXNHL-2027-01", required_delivery_date="2027-01-30", priority="URGENT",
            technical_specs="IS 2062 E350 normalized plates, ultrasonic tested per EN 10160 Class B.",
            estimated_budget=Decimal("34250000"), status="RFQ_CREATED", created_by_id=users[1].id,
            lines=[RequisitionLine(material_id=materials[0].id, material_code="STL-PL-12MM", material_name=materials[0].name, quantity=Decimal("500"), unit="MT", estimated_unit_cost=Decimal("68500"))],
        ),
        MaterialRequisition(
            req_number="MR-2026-4012", department="Bogie Assembly Line", plant_id=plants[1].id,
            project_number="IR-BCNHL-2027-04", required_delivery_date="2027-02-18", priority="HIGH",
            technical_specs="Complete CASNUB 22HS bogie frames with RDSO WD-85016 conformance.",
            estimated_budget=Decimal("23600000"), status="RFQ_CREATED", created_by_id=users[1].id,
            lines=[RequisitionLine(material_id=materials[1].id, material_code="BOG-CAS-22HS", material_name=materials[1].name, quantity=Decimal("80"), unit="set", estimated_unit_cost=Decimal("295000"))],
        ),
    ]
    db.add_all(reqs)
    db.flush()

    # 8. RFQs across lifecycle stages
    rfqs = [
        RFQ(
            rfq_number="RFQ-2026-041", title="500 MT High Tensile Structural Steel Plates (12mm, IS 2062 E350)",
            requisition_id=reqs[0].id, material_id=materials[0].id, plant_id=plants[0].id,
            category="Steel Plates", financial_year="FY 2026-27", issue_date="2026-12-01", deadline="2026-12-30",
            delivery_location="Agarpara Works, North 24 Parganas, WB", delivery_schedule="2 equal lots: Jan 15 & Jan 30, 2027",
            payment_terms="30 days from RITES clearance & GRN", warranty_terms="12 months metallurgical conformance",
            freight_terms="FOR Destination (Agarpara Works)", inspection_requirements="RITES Pre-Dispatch Ultrasonic & Chemical Test",
            required_certificates=["ISO 9001:2015", "RDSO Approval (IS 2062)", "BIS License CM/L-510"],
            submission_instructions="Submit signed commercial & technical offer referencing RFQ-2026-041. Include mill TC & GST breakup.",
            technical_specifications={"material_grade": "IS 2062 E350", "thickness_mm": "12 mm", "tensile_strength": "min 490 MPa", "yield_strength": "min 350 MPa", "elongation": "min 20%"},
            estimated_value=Decimal("34250000"), status="Recommendation Ready", lifecycle_stage=6, version=2,
            created_by_id=users[1].id, approved_by_id=users[4].id,
            lines=[RFQLine(material_id=materials[0].id, material_code="STL-PL-12MM", material_name=materials[0].name, material_grade="IS 2062 E350", quantity=Decimal("500"), unit="MT", drawing_reference="DRG/WGN/PL-1204")],
        ),
        RFQ(
            rfq_number="RFQ-2026-042", title="80 Sets CASNUB 22HS Cast Steel Bogie Frame Assemblies",
            requisition_id=reqs[1].id, material_id=materials[1].id, plant_id=plants[1].id,
            category="Bogie Assemblies", financial_year="FY 2026-27", issue_date="2026-12-05", deadline="2027-01-06",
            delivery_location="Belgharia Heavy Engineering, Kolkata", delivery_schedule="Staggered 20 sets/week",
            payment_terms="45 days net after final inspection", warranty_terms="24 months from commissioning",
            freight_terms="Ex-Works + actual transit insurance", inspection_requirements="RDSO / RITES dimensional & MPT inspection",
            required_certificates=["ISO 9001:2015", "RDSO WD-85016 (CASNUB)"],
            technical_specifications={"material_grade": "IRS M-2 Cast Steel", "tensile_strength": "min 480 MPa", "wheel_base": "2000 mm"},
            estimated_value=Decimal("23600000"), status="Under Evaluation", lifecycle_stage=5, version=1,
            created_by_id=users[1].id, approved_by_id=users[4].id,
            lines=[RFQLine(material_id=materials[1].id, material_code="BOG-CAS-22HS", material_name=materials[1].name, material_grade="IRS M-2 Cast Steel", quantity=Decimal("80"), unit="set", drawing_reference="RDSO/WD-85016")],
        ),
        RFQ(
            rfq_number="RFQ-2026-043", title="120 Sets BG Solid Forged Freight Wheelsets (915mm)",
            material_id=materials[5].id, plant_id=plants[0].id,
            category="Railway Wheelsets", financial_year="FY 2026-27", issue_date="2026-12-09", deadline="2027-01-12",
            delivery_location="Agarpara Works, WB", delivery_schedule="60 sets in Feb, 60 sets in Mar 2027",
            payment_terms="LC 60 days or 30 days RTGS", warranty_terms="36 months or 4 lakh km",
            freight_terms="CIF Kolkata Port / FOR Plant", inspection_requirements="100% Ultrasonic & Hardness Testing",
            required_certificates=["ISO 9001:2015", "RDSO IRS R-19/93"],
            technical_specifications={"material_grade": "IRS R-19/93", "diameter_mm": "915 mm", "hardness_bhn": "min 255 BHN"},
            estimated_value=Decimal("29760000"), status="Quotation Received", lifecycle_stage=4, version=1,
            created_by_id=users[1].id, approved_by_id=users[4].id,
            lines=[RFQLine(material_id=materials[5].id, material_code="WHL-BG-915", material_name=materials[5].name, material_grade="IRS R-19/93", quantity=Decimal("120"), unit="set", drawing_reference="RDSO/W-1201")],
        ),
        RFQ(
            rfq_number="RFQ-2026-044", title="150 Sets Twin-Pipe Graduated Release Air Brake Systems",
            material_id=materials[8].id, plant_id=plants[3].id,
            category="Brake Systems", financial_year="FY 2026-27", issue_date="2026-12-12", deadline="2027-01-15",
            delivery_location="Urla Rolling Stock Bay, Raipur", delivery_schedule="50 sets/month",
            payment_terms="30 days from GRN", warranty_terms="24 months",
            freight_terms="FOR Urla Works", inspection_requirements="Pneumatic endurance bench test",
            required_certificates=["ISO/TS 22163 (IRIS)", "RDSO Air Brake System"],
            technical_specifications={"material_grade": "IS 15103", "test_pressure": "min 6 bar"},
            estimated_value=Decimal("21300000"), status="Published", lifecycle_stage=3, version=1,
            created_by_id=users[1].id, approved_by_id=users[4].id,
            lines=[RFQLine(material_id=materials[8].id, material_code="BRK-AIR-BG", material_name=materials[8].name, material_grade="IS 15103", quantity=Decimal("150"), unit="set", drawing_reference="RDSO/BRK-044")],
        ),
        RFQ(
            rfq_number="RFQ-2026-045", title="200 Nos High Tensile Centre Buffer Couplers (AAR Grade E)",
            material_id=materials[2].id, plant_id=plants[1].id,
            category="Railway Couplers", financial_year="FY 2026-27", issue_date="2026-12-14", deadline="2027-01-20",
            delivery_location="Belgharia Heavy Engineering, Kolkata", delivery_schedule="Quarterly call-off",
            payment_terms="", warranty_terms="", freight_terms="FOR Destination", inspection_requirements="RITES witness load test",
            required_certificates=["ISO 9001:2015"], missing_fields=["payment_terms", "warranty_terms"],
            technical_specifications={"material_grade": "AAR Grade E", "tensile_strength": "min 827 MPa"},
            estimated_value=Decimal("15600000"), status="Pending Review", lifecycle_stage=2, version=1,
            created_by_id=users[1].id,
            lines=[RFQLine(material_id=materials[2].id, material_code="CPL-CBC-HT", material_name=materials[2].name, material_grade="AAR Grade E", quantity=Decimal("200"), unit="nos", drawing_reference="RDSO/WD-80025")],
        ),
        RFQ(
            rfq_number="RFQ-2026-046", title="60 MT SAW Welding Wire EM12K (4.0mm Coils)",
            material_id=materials[13].id, plant_id=plants[2].id,
            category="Welding Consumables", financial_year="FY 2026-27", issue_date="2026-11-05", deadline="2026-11-28",
            delivery_location="Sodepur Fabrication Unit, WB", delivery_schedule="Immediate single lot",
            payment_terms="30 days from receipt", warranty_terms="12 months shelf life",
            freight_terms="FOR Destination", inspection_requirements="Batch chemical composition certificate",
            required_certificates=["AWS A5.1 / IRS M-28"],
            technical_specifications={"material_grade": "AWS A5.17 EM12K"},
            estimated_value=Decimal("7680000"), status="Closed", lifecycle_stage=7, version=2,
            created_by_id=users[1].id, approved_by_id=users[4].id,
            lines=[RFQLine(material_id=materials[13].id, material_code="WLD-SAW-WIRE", material_name=materials[13].name, material_grade="AWS A5.17 EM12K", quantity=Decimal("60"), unit="MT", drawing_reference="IRS/M-28")],
        ),
    ]
    db.add_all(rfqs)
    db.flush()

    # Invites & Versions
    invite_map = {
        0: [0, 2, 3, 9],
        1: [1, 5, 9],
        2: [3, 7, 1],
        3: [4, 6],
        4: [1, 5],
        5: [8],
    }
    for rfq_idx, v_idxs in invite_map.items():
        r = rfqs[rfq_idx]
        db.add(RFQVersion(rfq_id=r.id, version=r.version, change_summary="Baseline issued specification", created_by="Priya Banerjee"))
        for vi in v_idxs:
            db.add(RFQVendorInvite(rfq_id=r.id, vendor_id=vendors[vi].id, status="QUOTED" if rfq_idx in (0, 1, 2, 5) else "INVITED"))
    db.flush()

    # 9. QUOTATIONS WITH REAL GENERATED PDF FILES ON DISK
    def make_quote(
        rfq: RFQ,
        vendor: Vendor,
        qnum: str,
        qdate: str,
        price: str,
        qty: str,
        unit: str,
        currency: str,
        gst: str,
        disc: str,
        freight: str,
        ins: str,
        lead: int,
        grade: str,
        certs: list[str],
        specs_off: dict,
        pay: str,
        warr: str,
        status: str,
        missing: list[str] | None = None,
        conf: float = 0.92,
        turnaround: float = 28.0,
    ) -> Quotation:
        fname = f"{qnum.replace('/', '_')}.pdf"
        fpath = str(settings.uploads_dir / fname)
        pdf_bytes = build_sample_quotation_pdf(
            vendor_name=vendor.company_name,
            quotation_number=qnum,
            rfq_number=rfq.rfq_number,
            quotation_date=qdate,
            validity_date="2027-02-28",
            material_description=rfq.title,
            material_grade=grade,
            quantity=qty,
            unit=unit,
            unit_price=price,
            currency=currency,
            gst_percent=gst,
            discount_percent=disc,
            freight_cost=freight,
            insurance_cost=ins,
            delivery_days=lead,
            payment_terms=pay,
            warranty=warr,
            certifications=certs,
            extra_specs=specs_off,
            output_path=fpath,
        )
        q = Quotation(
            quotation_number=qnum,
            rfq_id=rfq.id,
            vendor_id=vendor.id,
            quotation_date=qdate,
            validity_date="2027-02-28",
            currency=currency,
            material_description=rfq.title,
            material_grade=grade,
            quantity=Decimal(qty),
            unit=unit,
            unit_price=Decimal(price),
            discount_percent=Decimal(disc),
            gst_percent=Decimal(gst),
            freight_cost=Decimal(freight) if freight else None,
            insurance_cost=Decimal(ins) if ins else None,
            packing_cost=Decimal("0"),
            delivery_lead_time_days=lead,
            payment_terms=pay,
            warranty=warr,
            certifications_provided=certs,
            technical_specs_offered=specs_off,
            original_filename=fname,
            stored_path=fpath,
            file_mime="application/pdf",
            file_size_bytes=len(pdf_bytes),
            sha256_hash=sha256_bytes(pdf_bytes),
            page_count=1,
            extraction_method="PyMuPDF (Digital PDF)",
            extraction_status=status,
            overall_confidence=conf,
            missing_fields=missing or [],
            raw_text_preview=f"{vendor.company_name} | {qnum} | {rfq.rfq_number} | Grade {grade} | {qty} {unit} @ {currency} {price}",
            turnaround_hours=turnaround,
            verified_by="Priya Banerjee" if status == "VERIFIED" else "",
            verified_at=now if status == "VERIFIED" else None,
        )
        # Field-level extraction provenance
        field_defs = [
            ("quotation_number", "Quotation Number", qnum, 0.98, f"Quotation Number: {qnum}"),
            ("rfq_reference", "RFQ Reference", rfq.rfq_number, 0.99, f"RFQ Reference: {rfq.rfq_number}"),
            ("material_grade", "Material Grade", grade, 0.95, f"Material Grade: {grade}"),
            ("quantity", "Quantity", qty, 0.96, f"Qty: {qty} {unit}"),
            ("unit_price", "Unit Price", price, 0.94, f"Rate: {currency} {price}"),
            ("currency", "Currency", currency, 0.99, f"Currency: {currency}"),
            ("gst_percent", "GST (%)", gst, 0.92, f"GST @ {gst}%"),
            ("discount_percent", "Discount (%)", disc, 0.89, f"Trade Discount: {disc}%"),
            ("freight_cost", "Freight Charges", freight, 0.87 if freight else 0.0, f"Freight: {freight}" if freight else ""),
            ("insurance_cost", "Insurance Charges", ins, 0.86 if ins else 0.0, f"Insurance: {ins}" if ins else ""),
            ("delivery_lead_time_days", "Delivery Lead Time (Days)", str(lead), 0.93, f"Delivery: {lead} days from PO"),
            ("payment_terms", "Payment Terms", pay, 0.88 if pay else 0.0, f"Payment: {pay}" if pay else ""),
            ("warranty", "Warranty Terms", warr, 0.90 if warr else 0.0, f"Warranty: {warr}" if warr else ""),
            ("certifications", "Certifications", ", ".join(certs), 0.91 if certs else 0.0, ", ".join(certs)),
        ]
        for fk, lbl, val, cf, snip in field_defs:
            fst = "MISSING" if (not val and fk in (missing or [])) else ("VERIFIED" if cf >= 0.90 else "NEEDS_REVIEW")
            q.fields.append(
                ExtractionField(
                    field_key=fk,
                    label=lbl,
                    extracted_value=val,
                    current_value=val,
                    confidence=cf,
                    status=fst,
                    source_page=1,
                    source_snippet=snip,
                    validation_message="Mandatory field missing — verify supplier PDF" if fst == "MISSING" else "",
                )
            )
        return q

    quotes = [
        # RFQ-2026-041 (Steel Plates 500 MT) — 4 bids including 1 NON_COMPLIANT grade mismatch & 1 abnormally low missing freight
        make_quote(rfqs[0], vendors[0], "KSL-Q-2612-08", "2026-12-10", "65800", "500", "MT", "INR", "18", "2.0", "420000", "95000", 21, "IS 2062 E350", ["ISO 9001:2015", "RDSO Approval (IS 2062)", "BIS License CM/L-510"], {"material_grade": "IS 2062 E350", "thickness_mm": "12 mm", "tensile_strength": "515 MPa", "yield_strength": "368 MPa", "elongation": "22%"}, "30 days from RITES clearance", "12 months", "VERIFIED", conf=0.96, turnaround=22),
        make_quote(rfqs[0], vendors[3], "DAW-Q-2612-14", "2026-12-11", "67900", "500", "MT", "INR", "18", "1.5", "380000", "88000", 26, "IS 2062 E350", ["ISO 9001:2015", "RDSO Approval (IS 2062)", "BIS License CM/L-510"], {"material_grade": "IS 2062 E350", "thickness_mm": "12.0 mm", "tensile_strength": "502 MPa", "yield_strength": "358 MPa", "elongation": "21%"}, "30 days net", "12 months", "VERIFIED", conf=0.94, turnaround=31),
        make_quote(rfqs[0], vendors[2], "HRC-Q-2612-03", "2026-12-12", "63200", "500", "MT", "INR", "18", "0.0", "310000", "0", 36, "IS 2062 E250", ["ISO 9001:2015"], {"material_grade": "IS 2062 E250", "thickness_mm": "12 mm", "tensile_strength": "430 MPa", "yield_strength": "265 MPa", "elongation": "20%"}, "15 days advance", "6 months", "NEEDS_ATTENTION", missing=["insurance_cost"], conf=0.81, turnaround=44),
        make_quote(rfqs[0], vendors[9], "EFW-Q-2612-09", "2026-12-14", "51400", "500", "MT", "INR", "18", "0.0", "", "", 44, "IS 2062 E350", ["ISO 9001:2015", "RDSO Approval (IS 2062)", "BIS License CM/L-510"], {"material_grade": "IS 2062 E350", "thickness_mm": "12 mm", "tensile_strength": "495 MPa", "yield_strength": "352 MPa", "elongation": "20%"}, "", "12 months", "NEEDS_ATTENTION", missing=["freight_cost", "insurance_cost", "payment_terms"], conf=0.69, turnaround=52),

        # RFQ-2026-042 (Bogie Assemblies 80 sets)
        make_quote(rfqs[1], vendors[1], "DFF-Q-2612-21", "2026-12-13", "286000", "80", "set", "INR", "18", "2.5", "240000", "65000", 32, "IRS M-2 Cast Steel", ["ISO 9001:2015", "RDSO WD-85016 (CASNUB)"], {"material_grade": "IRS M-2 Cast Steel", "tensile_strength": "508 MPa", "wheel_base": "2000 mm"}, "45 days net", "24 months", "VERIFIED", conf=0.95, turnaround=26),
        make_quote(rfqs[1], vendors[5], "VHC-Q-2612-05", "2026-12-15", "294500", "80", "set", "INR", "18", "1.0", "285000", "72000", 39, "IRS M-2 Cast Steel", ["ISO 9001:2015", "RDSO WD-85016 (CASNUB)"], {"material_grade": "IRS M-2 Cast Steel", "tensile_strength": "492 MPa", "wheel_base": "2002 mm"}, "45 days net", "24 months", "PENDING_REVIEW", conf=0.88, turnaround=38),

        # RFQ-2026-043 (Wheelsets 120 sets — mix of INR and EUR!)
        make_quote(rfqs[2], vendors[3], "DAW-Q-2612-31", "2026-12-16", "241000", "120", "set", "INR", "18", "1.0", "320000", "85000", 29, "IRS R-19/93", ["ISO 9001:2015", "RDSO IRS R-19/93"], {"material_grade": "IRS R-19/93", "diameter_mm": "915 mm", "hardness_bhn": "268 BHN"}, "30 days RTGS", "36 months", "VERIFIED", conf=0.95, turnaround=24),
        make_quote(rfqs[2], vendors[7], "RSR-Q-2612-EU1", "2026-12-17", "2890", "120", "set", "EUR", "18", "0.0", "6800", "1900", 48, "IRS R-19/93", ["ISO 9001:2015", "RDSO IRS R-19/93"], {"material_grade": "IRS R-19/93", "diameter_mm": "915 mm", "hardness_bhn": "274 BHN"}, "LC 60 days", "36 months", "PENDING_REVIEW", conf=0.91, turnaround=40),

        # RFQ-2026-046 (Closed Welding Consumables)
        make_quote(rfqs[5], vendors[8], "KW-Q-2611-04", "2026-11-18", "124500", "60", "MT", "INR", "18", "2.0", "85000", "18000", 14, "AWS A5.17 EM12K", ["AWS A5.1 / IRS M-28"], {"material_grade": "AWS A5.17 EM12K"}, "30 days from receipt", "12 months", "VERIFIED", conf=0.97, turnaround=18),
    ]
    db.add_all(quotes)
    db.flush()

    # 10. RUN REAL TECHNICAL, COMMERCIAL, AND RANKING ENGINES
    for rfq in [rfqs[0], rfqs[1], rfqs[2], rfqs[5]]:
        r_quotes = [q for q in quotes if q.rfq_id == rfq.id]
        for q in r_quotes:
            tres = evaluate_technical_compliance(rfq, q)
            db.add(TechnicalEvaluation(rfq_id=rfq.id, quotation_id=q.id, vendor_id=q.vendor_id, overall_status=tres["overall_status"], compliance_score=tres["compliance_score"], passed_checks=tres["passed_checks"], total_checks=tres["total_checks"], checks_json=tres["checks"], rejection_reason=tres["rejection_reason"]))
            cres = calculate_commercial_evaluation(db, rfq, q)
            issues = cres.pop("issues")
            db.add(CommercialEvaluation(rfq_id=rfq.id, quotation_id=q.id, vendor_id=q.vendor_id, issues_json=issues, **cres))
        db.flush()

        tech_map = {t.quotation_id: t for t in db.query(TechnicalEvaluation).filter(TechnicalEvaluation.rfq_id == rfq.id).all()}
        comm_map = {c.quotation_id: c for c in db.query(CommercialEvaluation).filter(CommercialEvaluation.rfq_id == rfq.id).all()}
        vmap = {v.id: v for v in vendors}
        entries = []
        for q in r_quotes:
            v = vmap[q.vendor_id]
            t = tech_map[q.id]
            c = comm_map[q.id]
            entries.append(
                {
                    "quotation_id": q.id,
                    "vendor_id": v.id,
                    "vendor_name": v.company_name,
                    "technical_status": t.overall_status,
                    "rejection_reason": t.rejection_reason,
                    "total_landed_cost": float(c.total_landed_cost) if c.total_landed_cost is not None else None,
                    "delivery_lead_time_days": q.delivery_lead_time_days,
                    "quality_score": v.quality_score,
                    "reliability_score": v.reliability_score,
                }
            )
        ranked = compute_vendor_rankings(entries)
        for item in ranked:
            db.add(
                VendorRanking(
                    rfq_id=rfq.id, quotation_id=item["quotation_id"], vendor_id=item["vendor_id"],
                    scoring_config_id=default_cfg.id, rank=item["rank"], eligible=item["eligible"],
                    ineligible_reason=item["ineligible_reason"], cost_score=item["cost_score"],
                    delivery_score=item["delivery_score"], quality_score=item["quality_score"],
                    reliability_score=item["reliability_score"], final_score=item["final_score"],
                    explanation=item["explanation"],
                )
            )
    db.flush()

    # 11. RECOMMENDATIONS & APPROVALS
    top_steel = db.query(VendorRanking).filter(VendorRanking.rfq_id == rfqs[0].id, VendorRanking.rank == 1).first()
    if top_steel:
        c_top = db.query(CommercialEvaluation).filter(CommercialEvaluation.quotation_id == top_steel.quotation_id).first()
        rec1 = Recommendation(
            rfq_id=rfqs[0].id, recommended_vendor_id=top_steel.vendor_id, recommended_quotation_id=top_steel.quotation_id,
            final_score=top_steel.final_score, recommended_value=c_top.total_landed_cost or Decimal("0"),
            estimated_savings=Decimal("1840000"),
            rationale=top_steel.explanation,
            evidence_summary=["IS 2062 E350 fully compliant", "RITES/RDSO certifications valid", "21-day lead time (fastest eligible)"],
            status="PENDING_APPROVAL", created_by="ProcureAI Decision Engine",
        )
        db.add(rec1)
        db.flush()
        db.add(
            ApprovalRequest(
                rfq_id=rfqs[0].id, recommendation_id=rec1.id, approval_type="AWARD_RECOMMENDATION",
                title="Award Approval: RFQ-2026-041 → Kalinga Special Steels Ltd",
                summary=top_steel.explanation, value_inr=c_top.total_landed_cost or Decimal("0"),
                status="PENDING", requested_by="Priya Banerjee",
            )
        )

    db.add(
        ApprovalRequest(
            rfq_id=rfqs[4].id, approval_type="RFQ_PUBLISH",
            title="Publish Approval: RFQ-2026-045 (Centre Buffer Couplers)",
            summary="Review missing commercial clauses (payment_terms, warranty_terms) before publishing.",
            value_inr=rfqs[4].estimated_value, status="PENDING", requested_by="Priya Banerjee",
        )
    )
    db.add(
        ApprovalRequest(
            rfq_id=rfqs[5].id, approval_type="AWARD_RECOMMENDATION",
            title="Award Approval: RFQ-2026-046 → Kaveri WeldTech Industries",
            summary="Single RDSO-qualified AWS A5.17 EM12K wire award approved for Sodepur Unit.",
            value_inr=Decimal("8745000"), status="APPROVED", requested_by="Priya Banerjee",
            decided_by="Subir Chakraborty", decision_reason="Meets specification and urgent line requirement.", decided_at=now,
        )
    )

    # 12. NOTIFICATIONS & AUDIT LOGS
    db.add_all(
        [
            Notification(title="Technical Non-Compliance Flagged", message="Hooghly Rail Components Co offered IS 2062 E250 instead of required E350 on RFQ-2026-041.", severity="CRITICAL", link="/technical-evaluation"),
            Notification(title="Expired Vendor Certifications", message="2 suppliers (Hooghly Rail, Eastern Fabrication) have expired RDSO/ISO certificates.", severity="WARNING", link="/certifications"),
            Notification(title="Award Recommendation Ready", message="RFQ-2026-041 ranking completed. Kalinga Special Steels ranked #1 with 97.4 score.", severity="SUCCESS", link="/vendor-ranking"),
            Notification(title="AI Extraction Attention", message="EFW-Q-2612-09 missing freight, insurance & payment terms; flagged as abnormally low quote.", severity="WARNING", link="/extraction"),
        ]
    )
    db.add_all(
        [
            AuditLog(user_id=users[1].id, user_email=users[1].email, user_role=users[1].role, action="RFQ_CREATED", entity_type="rfq", entity_id=str(rfqs[0].id), details={"rfq_number": "RFQ-2026-041"}),
            AuditLog(user_id=users[2].id, user_email=users[2].email, user_role=users[2].role, action="TECH_EVAL_COMPLETED", entity_type="rfq", entity_id=str(rfqs[0].id), details={"non_compliant": 1, "compliant": 3}),
            AuditLog(user_id=users[4].id, user_email=users[4].email, user_role=users[4].role, action="APPROVAL_APPROVED", entity_type="rfq", entity_id=str(rfqs[5].id), details={"rfq_number": "RFQ-2026-046"}),
        ]
    )
    db.commit()

    # 13. RUN RISK INTELLIGENCE SCAN & BUILD RAG INDEX
    run_risk_intelligence_scan(db, persist=True)
    rebuild_knowledge_index(db)
