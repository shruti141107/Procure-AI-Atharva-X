import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Calculator,
  CheckCircle2,
  FileSearch,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TrainTrack,
} from "lucide-react";
import { ProcureAILogo } from "@/components/brand/ProcureAILogo";
import { RailwayTrackStepper } from "@/components/brand/RailwayTrackStepper";
import { FreightWagonDrawing } from "@/components/brand/FreightWagonDrawing";

const FEATURES = [
  {
    icon: FileSearch,
    title: "AI Quotation Extraction",
    desc: "Automated PyMuPDF & OCR extraction across PDF, XLSX, CSV and scanned supplier quotes with SHA-256 fingerprinting and split-screen human verification.",
  },
  {
    icon: ShieldCheck,
    title: "Technical Compliance Engine",
    desc: "Deterministic validation of IS 2062 steel grades, tensile tolerances, and RDSO/BIS certifications. Non-compliant bids are transparently excluded.",
  },
  {
    icon: Calculator,
    title: "Decimal Landed Cost Engine",
    desc: "Exact Python Decimal financial math normalizing INR/USD/EUR FX rates, MT/kg conversions, GST treatment, freight, and insurance with zero double-counting.",
  },
  {
    icon: Scale,
    title: "Explainable Vendor Ranking",
    desc: "Configurable Cost (40%), Delivery (25%), Quality (20%), and Reliability (15%) weighting with instant What-If simulation and audit-ready rationale.",
  },
  {
    icon: ShieldAlert,
    title: "Statistical Risk Intelligence",
    desc: "Z-score and IQR anomaly detection, HHI supplier concentration, expired RDSO certificate alerts, duplicate hash checks, and prompt-injection guardrails.",
  },
  {
    icon: Sparkles,
    title: "RAG Procurement Assistant",
    desc: "Ask contextual questions across live RFQs, quotations, evaluations, and compliance records with grounded citations backed by PostgreSQL & pgvector.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#F3F6F9] text-[#14263B]">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 h-[68px] bg-[#0B2545]/95 backdrop-blur border-b border-white/10">
        <div className="max-w-[1320px] mx-auto h-full px-6 flex items-center justify-between">
          <Link href="/">
            <ProcureAILogo variant="light" size="md" />
          </Link>
          <div className="hidden md:flex items-center gap-6 text-[13px] text-slate-200">
            <a href="#workflow" className="hover:text-white transition-colors">Workflow</a>
            <a href="#capabilities" className="hover:text-white transition-colors">Capabilities</a>
            <a href="#engineering" className="hover:text-white transition-colors">Architecture</a>
          </div>
          <div className="flex items-center gap-2.5">
            <Link
              href="/login"
              className="h-9 px-4 rounded-[6px] border border-white/25 text-white text-[13px] font-medium hover:bg-white/10 inline-flex items-center transition-colors"
            >
              Sign In
            </Link>
            <Link
              href="/login?demo=true"
              className="h-9 px-4 rounded-[6px] bg-[#E87522] text-white text-[13px] font-medium hover:bg-[#D46619] inline-flex items-center gap-1.5 transition-colors"
            >
              Explore Demo
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </header>

      {/* HERO SECTION with photorealistic freight wagon assembly plant */}
      <section className="relative overflow-hidden bg-[#0B2545] text-white">
        <img
          src="/images/hero-wagon-plant.jpg"
          alt="Freight wagons under assembly inside a heavy engineering manufacturing bay"
          className="absolute inset-0 w-full h-full object-cover object-center opacity-45"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-[#0B2545] via-[#0B2545]/88 to-[#0B2545]/55 blueprint-grid" />

        <div className="relative max-w-[1320px] mx-auto px-6 py-20 lg:py-28">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-[4px] border border-[#E87522]/40 bg-[#E87522]/15 text-[#FDBA74] text-[11px] font-mono-tech uppercase tracking-[0.08em] mb-6">
              <TrainTrack className="w-3.5 h-3.5" />
              TechTriad Hackathon • Kshitij 2027 • Rolling Stock Procurement
            </div>
            <h1 className="font-heading text-4xl sm:text-5xl font-bold leading-[1.1] tracking-tight">
              Intelligent Procurement.
              <br />
              <span className="text-[#E87522]">Stronger Railway</span> Manufacturing.
            </h1>
            <p className="mt-5 text-[16px] text-slate-200 leading-relaxed max-w-xl">
              Transform material requirements into transparent, evidence-based procurement decisions through AI-powered quotation analysis, technical compliance validation, and explainable vendor intelligence.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                href="/login"
                className="h-11 px-6 rounded-[6px] bg-[#E87522] hover:bg-[#D46619] text-white font-semibold text-sm inline-flex items-center gap-2 transition-colors"
              >
                Access Procurement Portal
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href="/login?demo=true"
                className="h-11 px-6 rounded-[6px] border border-white/30 bg-white/5 hover:bg-white/15 text-white font-medium text-sm inline-flex items-center gap-2 transition-colors"
              >
                Explore Demo
              </Link>
            </div>
            <div className="mt-10 grid grid-cols-3 gap-6 max-w-lg border-t border-white/15 pt-6">
              <div>
                <div className="font-mono-tech text-xl font-semibold text-white">14+</div>
                <div className="text-[11px] text-slate-300 uppercase tracking-wider mt-0.5">Rolling Stock Categories</div>
              </div>
              <div>
                <div className="font-mono-tech text-xl font-semibold text-white">Decimal</div>
                <div className="text-[11px] text-slate-300 uppercase tracking-wider mt-0.5">Exact INR Landed Cost</div>
              </div>
              <div>
                <div className="font-mono-tech text-xl font-semibold text-white">7 Roles</div>
                <div className="text-[11px] text-slate-300 uppercase tracking-wider mt-0.5">RBAC & Audit Governance</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Procurement Workflow Track Stepper */}
      <section id="workflow" className="max-w-[1320px] mx-auto px-6 py-14">
        <div className="surface-card p-6 lg:p-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-6">
            <div>
              <span className="engineering-label text-[#E87522]">END-TO-END LIFECYCLE</span>
              <h2 className="font-heading text-2xl font-semibold text-[#0B2545] mt-2">
                Industrial Procurement Workflow
              </h2>
              <p className="text-sm text-[#64748B] mt-1">
                From wagon Bill of Materials requisition to human-approved purchase award recommendation.
              </p>
            </div>
            <span className="font-mono-tech text-xs text-[#476582]">
              STAGE 01 → 07 • FULL AUDIT TRAIL
            </span>
          </div>
          <RailwayTrackStepper currentStage={5} />
        </div>
      </section>

      {/* Core Platform Capabilities */}
      <section id="capabilities" className="max-w-[1320px] mx-auto px-6 pb-16">
        <div className="mb-8">
          <span className="engineering-label">ENTERPRISE MODULES</span>
          <h2 className="font-heading text-2xl font-semibold text-[#0B2545] mt-2">
            Engineered for Heavy Railway Supply Chains
          </h2>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="surface-card p-5 hover:border-[#185A9D]/50 transition-colors">
                <div className="w-9 h-9 rounded-[6px] bg-[#0B2545] text-[#E87522] flex items-center justify-center mb-3.5">
                  <Icon className="w-4.5 h-4.5" />
                </div>
                <h3 className="font-heading text-[15px] font-semibold text-[#14263B]">{f.title}</h3>
                <p className="text-[13px] text-[#64748B] leading-relaxed mt-1.5">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Technical Blueprint Banner */}
      <section id="engineering" className="bg-white border-y border-[#DCE3EB] blueprint-grid-light">
        <div className="max-w-[1320px] mx-auto px-6 py-12 grid lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-6">
            <span className="engineering-label">PRECISION ARCHITECTURE</span>
            <h2 className="font-heading text-2xl font-semibold text-[#0B2545] mt-2">
              Deterministic Math Meets Auditable AI
            </h2>
            <p className="text-[13.5px] text-[#476582] leading-relaxed mt-2">
              ProcureAI separates document parsing from engineering decisions. Supplier PDFs are treated as untrusted data — never permitted to override mandatory technical grades, RDSO certifications, or mathematical scoring formulas.
            </p>
            <div className="mt-4 grid sm:grid-cols-2 gap-2.5 text-[12.5px]">
              {[
                "FastAPI + SQLAlchemy 2.0 + Alembic",
                "Next.js 15 App Router + TypeScript",
                "PostgreSQL 16 + pgvector RAG",
                "Argon2id + JWT HTTP-Only Cookies",
                "PyMuPDF + pdfplumber + OCR Pipeline",
                "ReportLab PDF & XlsxWriter Exports",
              ].map((item) => (
                <div key={item} className="flex items-center gap-2 text-[#14263B] font-medium">
                  <CheckCircle2 className="w-4 h-4 text-[#16805B] shrink-0" />
                  <span>{item}</span>
                </div>
              ))}
            </div>
          </div>
          <div className="lg:col-span-6 surface-card p-4 bg-[#F8FAFC]">
            <FreightWagonDrawing theme="light" className="w-full h-auto" />
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#0B2545] text-slate-300">
        <div className="max-w-[1320px] mx-auto px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4">
          <ProcureAILogo variant="light" size="sm" />
          <div className="text-[12px] text-slate-400 text-center sm:text-right">
            ProcureAI — Original Enterprise Prototype for TechTriad Hackathon, Kshitij 2027.
            <br />
            Not affiliated with any government agency or official railway emblem.
          </div>
        </div>
      </footer>
    </div>
  );
}
