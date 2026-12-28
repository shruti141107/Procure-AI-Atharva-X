"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowUpRight,
  Award,
  CheckCircle2,
  Clock,
  Download,
  FileText,
  IndianRupee,
  ShieldAlert,
  TrendingDown,
  Users,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { formatDateTime, formatINRCompact } from "@/lib/format";
import { useAppStore } from "@/store/appStore";
import type { DashboardSummary } from "@/lib/types";
import { FreightWagonDrawing } from "@/components/brand/FreightWagonDrawing";
import { RailwayTrackStepper } from "@/components/brand/RailwayTrackStepper";
import { CategoryRailwayIcon } from "@/components/brand/CategoryIcons";
import { Button, Skeleton, StatusBadge } from "@/components/ui/primitives";

const PIE_COLORS = ["#0B2545", "#185A9D", "#E87522", "#16805B", "#D97706", "#64748B", "#C33535"];

export default function DashboardPage() {
  const { plantId, financialYear, theme } = useAppStore();

  const { data, isLoading } = useQuery<DashboardSummary>({
    queryKey: ["dashboard", plantId, financialYear],
    queryFn: async () => {
      const qs = new URLSearchParams();
      if (plantId) qs.set("plant_id", String(plantId));
      if (financialYear) qs.set("financial_year", financialYear);
      return (await api.get(`/api/dashboard/summary?${qs.toString()}`)).data;
    },
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-32 w-full" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-24" />)}
        </div>
        <div className="grid lg:grid-cols-12 gap-4">
          <Skeleton className="lg:col-span-8 h-72" />
          <Skeleton className="lg:col-span-4 h-72" />
        </div>
      </div>
    );
  }

  const { kpis, charts, recent_rfqs, urgent_attention, approval_timeline } = data;

  const primaryKpis = [
    {
      label: "Total Procurement Value",
      value: kpis.total_procurement_value_formatted,
      sub: kpis.total_procurement_value_full,
      trend: "+11.4% vs FY25-26",
      icon: IndianRupee,
      accent: "border-t-[#0B2545]",
    },
    {
      label: "Active RFQs",
      value: String(kpis.active_rfqs),
      sub: `${kpis.total_rfqs} total in pipeline`,
      trend: `${kpis.pending_quotations} quotes pending review`,
      icon: FileText,
      accent: "border-t-[#185A9D]",
    },
    {
      label: "Registered Vendors",
      value: String(kpis.registered_vendors),
      sub: `${kpis.high_risk_vendors} flagged high/critical risk`,
      trend: "RDSO/ISO tracked",
      icon: Users,
      accent: "border-t-[#E87522]",
    },
    {
      label: "Estimated Savings",
      value: kpis.estimated_savings_formatted,
      sub: `Avg quote turnaround: ${kpis.avg_turnaround_hours}h`,
      trend: "L1 vs Est. Budget",
      icon: TrendingDown,
      accent: "border-t-[#16805B]",
    },
  ];

  const secondaryStrip = [
    { label: "Pending Quotations", value: kpis.pending_quotations, href: "/extraction", tone: "text-[#185A9D]" },
    { label: "Pending Approvals", value: kpis.pending_approvals, href: "/approvals", tone: "text-[#E87522]" },
    { label: "Technical Deviations", value: kpis.technical_deviations, href: "/technical-evaluation", tone: "text-[#C33535]" },
    { label: "High-Risk Vendors", value: kpis.high_risk_vendors, href: "/risk-intelligence", tone: "text-[#C33535]" },
    { label: "Open Risk Flags", value: kpis.open_risk_flags, href: "/risk-intelligence", tone: "text-[#D97706]" },
  ];

  return (
    <div className="space-y-4">
      {/* TOP DASHBOARD BANNER WITH FREIGHT WAGON TECHNICAL DRAWING */}
      <section className="surface-card overflow-hidden blueprint-grid-light">
        <div className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2 mb-1">
              <span className="engineering-label text-[#E87522]">CONTROL ROOM</span>
              <span className="font-mono-tech text-[11px] text-[#64748B]">{financialYear}</span>
            </div>
            <h1 className="font-heading text-2xl font-semibold text-[#0B2545] dark:text-white tracking-tight">
              Procurement Control Center
            </h1>
            <p className="text-[12.5px] text-[#476582] dark:text-slate-300 mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
              <span>{plantId ? `Plant Filter Active (#${plantId})` : "All Manufacturing Plants (Agarpara, Belgharia, Sodepur, Urla)"}</span>
              <span className="text-slate-300">•</span>
              <span className="font-mono-tech text-[11px]">Updated {formatDateTime(data.last_updated)}</span>
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <a href="/api/dashboard/export-csv" target="_blank" rel="noreferrer">
                <Button variant="secondary" size="sm">
                  <Download className="w-3.5 h-3.5" /> Export CSV
                </Button>
              </a>
              <Link href="/rfqs">
                <Button variant="accent" size="sm">
                  <FileText className="w-3.5 h-3.5" /> Manage RFQs
                </Button>
              </Link>
              <Link href="/vendor-ranking">
                <Button variant="primary" size="sm">
                  <Award className="w-3.5 h-3.5" /> View Rankings
                </Button>
              </Link>
            </div>
          </div>

          <div className="lg:w-[470px] shrink-0">
            <FreightWagonDrawing theme={theme} className="w-full h-auto" />
          </div>
        </div>

        {/* Railway-track horizontal procurement lifecycle stepper */}
        <div className="px-5 py-3 border-t border-[var(--border)] bg-[var(--card-subtle)]">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[10.5px] font-semibold uppercase tracking-[0.1em] text-[#64748B]">
              Active Pipeline Snapshot — RFQ-2026-041 (IS 2062 E350 Steel Plates)
            </span>
            <Link href="/approvals" className="text-[11px] font-medium text-[#185A9D] hover:underline flex items-center gap-0.5">
              Proceed to Approval <ArrowUpRight className="w-3 h-3" />
            </Link>
          </div>
          <RailwayTrackStepper currentStage={6} compact />
        </div>
      </section>

      {/* FOUR PRIMARY KPI CARDS */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {primaryKpis.map((k) => {
          const Icon = k.icon;
          return (
            <div key={k.label} className={`surface-card p-4 border-t-[3px] ${k.accent}`}>
              <div className="flex items-start justify-between">
                <span className="text-[11.5px] font-semibold uppercase tracking-wider text-[#64748B]">
                  {k.label}
                </span>
                <div className="w-7 h-7 rounded-[5px] bg-[#F3F6F9] dark:bg-[#102846] text-[#0B2545] dark:text-slate-200 flex items-center justify-center">
                  <Icon className="w-4 h-4" />
                </div>
              </div>
              <div className="font-heading text-[26px] font-semibold text-[#14263B] dark:text-white tabular-nums mt-1.5 leading-none">
                {k.value}
              </div>
              <div className="mt-2.5 flex items-center justify-between text-[11.5px] text-[#64748B] border-t border-[var(--border)] pt-2">
                <span className="truncate">{k.sub}</span>
                <span className="font-mono-tech text-[10.5px] text-[#16805B] dark:text-emerald-400 shrink-0 ml-2">
                  {k.trend}
                </span>
              </div>
            </div>
          );
        })}
      </section>

      {/* COMPACT OPERATIONAL STRIP */}
      <section className="surface-card grid grid-cols-2 sm:grid-cols-5 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border)]">
        {secondaryStrip.map((s) => (
          <Link key={s.label} href={s.href} className="p-3 hover:bg-[var(--card-subtle)] transition-colors flex items-center justify-between">
            <span className="text-[11.5px] text-[#64748B] font-medium">{s.label}</span>
            <span className={`font-mono-tech text-lg font-semibold ${s.tone}`}>{s.value}</span>
          </Link>
        ))}
      </section>

      {/* CHARTS ROW: 65% Expenditure + 35% RFQ Status */}
      <section className="grid lg:grid-cols-12 gap-4">
        <div className="surface-card p-4 lg:col-span-8">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="font-heading text-[15px] font-semibold text-[#14263B] dark:text-white">
                Monthly Procurement Expenditure vs Budget
              </h2>
              <p className="text-[11.5px] text-[#64748B]">Rolling stock material spend across FY 2026-27 (INR)</p>
            </div>
            <span className="engineering-label">EX-GST / LANDED</span>
          </div>
          <div className="h-[260px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.monthly_spend} margin={{ top: 8, right: 12, left: 6, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={theme === "dark" ? "#1E3A5C" : "#E5EAF0"} />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis tickFormatter={(v) => formatINRCompact(v).replace("₹", "")} tick={{ fontSize: 11, fill: "#64748B" }} width={64} />
                <Tooltip formatter={(val: number) => formatINRCompact(val)} contentStyle={{ borderRadius: 6, border: "1px solid #DCE3EB", fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="expenditure" name="Actual Spend" fill="#0B2545" radius={[3, 3, 0, 0]} />
                <Bar dataKey="budget" name="Budget Allocation" fill="#185A9D" fillOpacity={0.35} radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="surface-card p-4 lg:col-span-4 flex flex-col">
          <div className="mb-2">
            <h2 className="font-heading text-[15px] font-semibold text-[#14263B] dark:text-white">
              RFQ Status Distribution
            </h2>
            <p className="text-[11.5px] text-[#64748B]">Live pipeline counts across stages</p>
          </div>
          <div className="h-[220px] flex-1">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.rfq_status_dist}
                  dataKey="count"
                  nameKey="status"
                  innerRadius={50}
                  outerRadius={78}
                  paddingAngle={2}
                >
                  {charts.rfq_status_dist.map((_entry, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ borderRadius: 6, fontSize: 12 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-2 gap-1.5 text-[11px] pt-2 border-t border-[var(--border)]">
            {charts.rfq_status_dist.map((item, idx) => (
              <div key={item.status} className="flex items-center justify-between gap-1">
                <span className="flex items-center gap-1.5 truncate text-[#476582] dark:text-slate-300">
                  <span className="w-2 h-2 rounded-full shrink-0" style={{ background: PIE_COLORS[idx % PIE_COLORS.length] }} />
                  <span className="truncate">{item.status}</span>
                </span>
                <span className="font-mono-tech font-semibold">{item.count}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ACTIVE RFQ TABLE + CRITICAL ATTENTION PANEL */}
      <section className="grid lg:grid-cols-12 gap-4">
        <div className="surface-card lg:col-span-8 overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between">
            <div>
              <h2 className="font-heading text-[15px] font-semibold text-[#14263B] dark:text-white">
                Active RFQ Procurement Register
              </h2>
              <p className="text-[11.5px] text-[#64748B]">Click an RFQ ID to inspect specifications, quotations, and audit trail</p>
            </div>
            <Link href="/rfqs" className="text-xs font-medium text-[#185A9D] hover:underline">
              View all RFQs →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-[12.5px]">
              <thead className="bg-[var(--card-subtle)] text-[#476582] border-b border-[var(--border)]">
                <tr>
                  <th className="text-left px-3.5 py-2.5 font-semibold">RFQ ID</th>
                  <th className="text-left px-3 py-2.5 font-semibold">Material</th>
                  <th className="text-right px-3 py-2.5 font-semibold">Qty</th>
                  <th className="text-center px-3 py-2.5 font-semibold">Inv / Qtd</th>
                  <th className="text-right px-3 py-2.5 font-semibold">Est. Value</th>
                  <th className="text-left px-3 py-2.5 font-semibold">Status</th>
                  <th className="text-left px-3 py-2.5 font-semibold">Deadline</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {recent_rfqs.map((r) => (
                  <tr key={r.id} className="hover:bg-[var(--card-subtle)] transition-colors">
                    <td className="px-3.5 py-2.5 font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300 whitespace-nowrap">
                      <Link href={`/rfqs/${r.id}`} className="hover:underline">
                        {r.rfq_number}
                      </Link>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="flex items-center gap-2">
                        <span className="text-[#476582] shrink-0">
                          <CategoryRailwayIcon category={r.category} className="w-3.5 h-3.5" />
                        </span>
                        <span className="truncate max-w-[200px] font-medium" title={r.material}>
                          {r.material}
                        </span>
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono-tech whitespace-nowrap">{r.quantity}</td>
                    <td className="px-3 py-2.5 text-center font-mono-tech">
                      {r.vendors_invited} / <span className="text-[#16805B] font-semibold">{r.quotations_received}</span>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono-tech font-semibold whitespace-nowrap">
                      {r.estimated_value_formatted}
                    </td>
                    <td className="px-3 py-2.5">
                      <StatusBadge status={r.status} />
                    </td>
                    <td className="px-3 py-2.5 font-mono-tech text-[11.5px] text-[#64748B] whitespace-nowrap">
                      {r.deadline}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Critical Attention Panel */}
        <div className="surface-card lg:col-span-4 flex flex-col overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between bg-red-50/40 dark:bg-red-950/20">
            <h2 className="font-heading text-[14.5px] font-semibold text-[#14263B] dark:text-white flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-[#C33535]" />
              Critical Attention Required
            </h2>
            <span className="font-mono-tech text-[11px] font-semibold text-[#C33535]">{urgent_attention.length}</span>
          </div>
          <div className="divide-y divide-[var(--border)] flex-1 overflow-y-auto max-h-[340px]">
            {urgent_attention.map((item) => (
              <Link
                key={item.id}
                href={item.link}
                className="block px-4 py-2.5 hover:bg-[var(--card-subtle)] transition-colors"
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-[12.5px] font-semibold text-[#14263B] dark:text-slate-100 leading-snug">
                    {item.title}
                  </span>
                  <StatusBadge status={item.severity} />
                </div>
                <p className="text-[11.5px] text-[#64748B] mt-0.5 line-clamp-2">{item.detail}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* BOTTOM SECTION: Vendor Performance + Delivery Trend + Approval Timeline */}
      <section className="grid lg:grid-cols-12 gap-4">
        <div className="surface-card p-4 lg:col-span-5">
          <h2 className="font-heading text-[14.5px] font-semibold text-[#14263B] dark:text-white mb-0.5">
            Vendor Quality vs On-Time Delivery
          </h2>
          <p className="text-[11.5px] text-[#64748B] mb-3">Top rolling stock suppliers (0–100 index)</p>
          <div className="h-[220px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.vendor_performance} margin={{ top: 4, right: 8, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={theme === "dark" ? "#1E3A5C" : "#E5EAF0"} />
                <XAxis dataKey="vendor_code" tick={{ fontSize: 10, fill: "#64748B" }} />
                <YAxis domain={[60, 100]} tick={{ fontSize: 10, fill: "#64748B" }} />
                <Tooltip contentStyle={{ borderRadius: 6, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="quality" name="Quality" fill="#0B2545" radius={[2, 2, 0, 0]} />
                <Bar dataKey="delivery" name="OTD %" fill="#E87522" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="surface-card p-4 lg:col-span-4">
          <h2 className="font-heading text-[14.5px] font-semibold text-[#14263B] dark:text-white mb-0.5">
            Delivery Performance Trend
          </h2>
          <p className="text-[11.5px] text-[#64748B] mb-3">Monthly OTD % vs 92% target</p>
          <div className="h-[220px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.delivery_trend} margin={{ top: 4, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={theme === "dark" ? "#1E3A5C" : "#E5EAF0"} />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis domain={[75, 100]} tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip contentStyle={{ borderRadius: 6, fontSize: 12 }} />
                <Line type="monotone" dataKey="otd" name="Actual OTD %" stroke="#16805B" strokeWidth={2.5} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="target" name="Target (92%)" stroke="#E87522" strokeDasharray="4 4" strokeWidth={1.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="surface-card p-4 lg:col-span-3 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-heading text-[14.5px] font-semibold text-[#14263B] dark:text-white">
              Approval Timeline
            </h2>
            <Link href="/approvals" className="text-[11px] text-[#185A9D] hover:underline">Open</Link>
          </div>
          <div className="space-y-3 flex-1">
            {approval_timeline.map((a) => (
              <div key={a.id} className="flex gap-2.5 text-[12px]">
                <div className="mt-0.5 shrink-0">
                  {a.status === "APPROVED" ? (
                    <CheckCircle2 className="w-4 h-4 text-[#16805B]" />
                  ) : a.status === "REJECTED" ? (
                    <ShieldAlert className="w-4 h-4 text-[#C33535]" />
                  ) : (
                    <Clock className="w-4 h-4 text-[#E87522]" />
                  )}
                </div>
                <div className="min-w-0">
                  <div className="font-medium text-[#14263B] dark:text-slate-100 leading-snug line-clamp-2">
                    {a.title}
                  </div>
                  <div className="text-[11px] text-[#64748B] flex items-center gap-1.5 mt-0.5 font-mono-tech">
                    <span>{a.value_formatted}</span>•<span>{a.status}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
