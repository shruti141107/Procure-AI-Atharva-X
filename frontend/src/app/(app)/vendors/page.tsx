"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { MapPin, Search, ShieldAlert } from "lucide-react";
import { api } from "@/lib/api";
import type { Vendor } from "@/lib/types";
import { Button, Card, Input, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

export default function VendorsPage() {
  const [search, setSearch] = useState("");
  const [risk, setRisk] = useState("");

  const { data: vendors = [] } = useQuery<Vendor[]>({
    queryKey: ["vendors", search, risk],
    queryFn: async () => {
      const qs = new URLSearchParams();
      if (search) qs.set("q", search);
      if (risk) qs.set("risk_rating", risk);
      return (await api.get(`/api/vendors?${qs.toString()}`)).data;
    },
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Vendor Directory"
        code="VND-REG"
        subtitle="Approved and conditional rolling stock suppliers with RDSO certification health, OTD rates, and risk ratings."
        actions={<Link href="/vendor-discovery"><Button variant="accent">AI Vendor Discovery</Button></Link>}
      />

      <Card className="p-3 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-3.5 h-3.5 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2" />
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search vendor name, code, or city..." className="pl-8" />
        </div>
        <Select value={risk} onChange={(e) => setRisk(e.target.value)}>
          <option value="">All Risk Levels</option>
          <option value="LOW">LOW</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="HIGH">HIGH</option>
          <option value="CRITICAL">CRITICAL</option>
        </Select>
      </Card>

      <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
        {vendors.map((v) => (
          <Link key={v.id} href={`/vendors/${v.id}`} className="surface-card p-4 hover:border-[#185A9D] transition-colors flex flex-col">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <span className="font-mono-tech text-[11px] font-semibold text-[#185A9D]">{v.vendor_code}</span>
                <h3 className="font-heading text-[15px] font-semibold text-[#14263B] dark:text-white truncate">{v.company_name}</h3>
                <div className="text-[11.5px] text-[#64748B] flex items-center gap-1 mt-0.5">
                  <MapPin className="w-3 h-3" /> {v.location}, {v.state || v.country}
                </div>
              </div>
              <StatusBadge status={v.risk_rating} />
            </div>

            <div className="mt-3 flex flex-wrap gap-1">
              {v.material_categories.slice(0, 3).map((c) => (
                <span key={c} className="engineering-label text-[10px]">{c}</span>
              ))}
            </div>

            <div className="mt-4 pt-3 border-t border-[var(--border)] grid grid-cols-3 gap-2 text-center text-[11.5px]">
              <div>
                <div className="text-[#64748B] text-[10px] uppercase">Quality</div>
                <div className="font-mono-tech font-semibold text-[#0B2545] dark:text-white">{v.quality_score.toFixed(1)}</div>
              </div>
              <div>
                <div className="text-[#64748B] text-[10px] uppercase">OTD %</div>
                <div className={`font-mono-tech font-semibold ${v.on_time_delivery_rate >= 85 ? "text-[#16805B]" : "text-[#C33535]"}`}>{v.on_time_delivery_rate.toFixed(1)}%</div>
              </div>
              <div>
                <div className="text-[#64748B] text-[10px] uppercase">Lead</div>
                <div className="font-mono-tech font-semibold">{v.avg_lead_time_days}d</div>
              </div>
            </div>

            <div className="mt-3 flex items-center justify-between text-[11px]">
              <StatusBadge status={v.approval_status} />
              {v.expired_certs_count > 0 ? (
                <span className="text-[#C33535] font-semibold flex items-center gap-1">
                  <ShieldAlert className="w-3 h-3" /> {v.expired_certs_count} expired cert
                </span>
              ) : (
                <span className="font-mono-tech text-[#64748B]">Awarded: {v.total_awarded_formatted}</span>
              )}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
