"use client";

import React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Mail, MapPin, Phone, ShieldAlert } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import type { Vendor } from "@/lib/types";
import { Button, Card, Skeleton, StatusBadge } from "@/components/ui/primitives";

interface VendorDetail extends Vendor {
  performance_history: { period: string; orders_delivered: number; on_time_count: number; quality_index: number; avg_delay_days: number }[];
  quotations: { id: number; quotation_number: string; rfq_number: string; unit_price: number | null; currency: string; delivery_lead_time_days: number | null; technical_status: string }[];
  risk_flags: { id: number; severity: string; title: string; reason: string; statistical_metric: string }[];
}

export default function VendorProfilePage() {
  const { id } = useParams<{ id: string }>();
  const { data: v, isLoading } = useQuery<VendorDetail>({
    queryKey: ["vendor", id],
    queryFn: async () => (await api.get(`/api/vendors/${id}`)).data,
  });

  if (isLoading || !v) return <Skeleton className="h-96 w-full" />;

  return (
    <div className="space-y-4">
      <div className="surface-card p-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-2">
            <Link href="/vendors"><Button variant="secondary" size="sm"><ArrowLeft className="w-3.5 h-3.5" /> Directory</Button></Link>
            <span className="font-mono-tech text-xs font-semibold text-[#185A9D]">{v.vendor_code}</span>
            <StatusBadge status={v.approval_status} />
            <StatusBadge status={v.risk_rating} />
          </div>
          <h1 className="font-heading text-2xl font-semibold">{v.company_name}</h1>
          <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[#64748B]">
            <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {v.location}, {v.state || v.country}</span>
            <span className="flex items-center gap-1"><Mail className="w-3.5 h-3.5" /> {v.email}</span>
            <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5" /> {v.phone}</span>
            <span className="font-mono-tech">GSTIN: {v.gstin}</span>
          </div>
        </div>
        <div className="text-right">
          <div className="text-[11px] uppercase text-[#64748B] font-semibold">Cumulative Awarded</div>
          <div className="font-mono-tech text-2xl font-bold text-[#0B2545] dark:text-white">{v.total_awarded_formatted}</div>
          <div className="text-[11px] text-[#64748B]">{v.historical_orders} historical orders • {v.production_capacity}</div>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          ["Quality Score", `${v.quality_score.toFixed(1)}/100`],
          ["On-Time Delivery", `${v.on_time_delivery_rate.toFixed(1)}%`],
          ["Reliability", `${v.reliability_score.toFixed(1)}/100`],
          ["Rejection Rate", `${v.rejection_rate.toFixed(1)}%`],
          ["Avg Lead Time", `${v.avg_lead_time_days} days`],
        ].map(([l, val]) => (
          <Card key={l} className="text-center py-3">
            <div className="text-[10.5px] uppercase text-[#64748B] font-semibold">{l}</div>
            <div className="font-mono-tech text-lg font-bold mt-1">{val}</div>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-7">
          <h3 className="font-heading text-sm font-semibold mb-2">Quarterly Quality Performance</h3>
          <div className="h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={v.performance_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis domain={[60, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="quality_index" name="Quality Index" fill="#0B2545" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="lg:col-span-5 space-y-2.5">
          <h3 className="font-heading text-sm font-semibold">Certifications & Compliance</h3>
          <div className="divide-y divide-[var(--border)] text-xs">
            {v.certifications.map((c) => (
              <div key={c.id} className="py-2 flex items-start justify-between gap-2">
                <div>
                  <div className="font-semibold">{c.cert_name}</div>
                  <div className="font-mono-tech text-[10.5px] text-[#64748B]">{c.cert_number} • Exp: {c.expiry_date}</div>
                </div>
                <StatusBadge status={c.status} />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <Card className="space-y-2">
          <h3 className="font-heading text-sm font-semibold">Quotation History</h3>
          <div className="divide-y divide-[var(--border)] text-xs">
            {v.quotations.map((q) => (
              <Link key={q.id} href={`/extraction/${q.id}`} className="py-2 flex items-center justify-between hover:bg-[var(--card-subtle)] px-1 rounded">
                <div>
                  <span className="font-mono-tech font-semibold">{q.quotation_number}</span>
                  <span className="ml-2 text-[#64748B]">{q.rfq_number}</span>
                </div>
                <StatusBadge status={q.technical_status} />
              </Link>
            ))}
            {v.quotations.length === 0 && <div className="text-[#64748B] py-2">No quotations submitted yet.</div>}
          </div>
        </Card>

        <Card className="space-y-2">
          <h3 className="font-heading text-sm font-semibold">Active Risk Flags</h3>
          <div className="space-y-2 text-xs">
            {v.risk_flags.map((rk) => (
              <div key={rk.id} className="p-2.5 rounded border border-[var(--border)]">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold flex items-center gap-1"><ShieldAlert className="w-3.5 h-3.5 text-[#C33535]" /> {rk.title}</span>
                  <StatusBadge status={rk.severity} />
                </div>
                <p className="text-[#64748B] mt-1">{rk.reason}</p>
              </div>
            ))}
            {v.risk_flags.length === 0 && <div className="text-[#16805B] py-2">No open risk flags for this supplier.</div>}
          </div>
        </Card>
      </div>
    </div>
  );
}
