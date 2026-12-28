"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Compass, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { Vendor } from "@/lib/types";
import { Card, Input, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

export default function VendorDiscoveryPage() {
  const [category, setCategory] = useState("Steel Plates");
  const [certification, setCertification] = useState("RDSO");
  const [minQuality, setMinQuality] = useState("75");

  const { data: results = [] } = useQuery<Vendor[]>({
    queryKey: ["vendor-discovery", category, certification, minQuality],
    queryFn: async () =>
      (await api.get(`/api/vendors/discover?category=${encodeURIComponent(category)}&certification=${encodeURIComponent(certification)}&min_quality=${minQuality}`)).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="AI-Assisted Vendor Discovery"
        code="VND-MATCH"
        subtitle="Match rolling stock procurement requirements against manufacturing capabilities, RDSO certifications, and historical reliability."
      />
      <Card className="grid sm:grid-cols-3 gap-3">
        <div>
          <label className="text-[11px] font-semibold uppercase text-[#64748B] block mb-1">Material Category</label>
          <Select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full">
            <option value="">Any Category</option>
            {["Steel Plates", "Bogie Assemblies", "Railway Couplers", "Railway Wheelsets", "Axles", "Bearings", "Brake Systems", "Fasteners", "Welding Consumables"].map((c) => (
              <option key={c}>{c}</option>
            ))}
          </Select>
        </div>
        <div>
          <label className="text-[11px] font-semibold uppercase text-[#64748B] block mb-1">Required Certification</label>
          <Input value={certification} onChange={(e) => setCertification(e.target.value)} placeholder="RDSO, ISO, BIS, IRIS..." />
        </div>
        <div>
          <label className="text-[11px] font-semibold uppercase text-[#64748B] block mb-1">Min Quality Score</label>
          <Input type="number" min={0} max={100} value={minQuality} onChange={(e) => setMinQuality(e.target.value)} />
        </div>
      </Card>

      <div className="space-y-2.5">
        {results.map((v) => (
          <Link key={v.id} href={`/vendors/${v.id}`} className="surface-card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:border-[#E87522] transition-colors">
            <div>
              <div className="flex items-center gap-2">
                <Compass className="w-4 h-4 text-[#185A9D]" />
                <span className="font-heading font-semibold text-[15px]">{v.company_name}</span>
                <StatusBadge status={v.risk_rating} />
              </div>
              <div className="text-xs text-[#64748B] mt-1">{v.location} • {v.production_capacity}</div>
              <div className="flex flex-wrap gap-1.5 mt-2">
                {(v.match_reasons || []).map((r, i) => (
                  <span key={i} className="engineering-label text-[10px] text-[#16805B]"><Sparkles className="w-2.5 h-2.5 inline mr-1" />{r}</span>
                ))}
              </div>
            </div>
            <div className="text-right shrink-0">
              <div className="font-mono-tech text-2xl font-bold text-[#0B2545] dark:text-white">{v.match_score?.toFixed(1)}%</div>
              <div className="text-[10.5px] text-[#64748B] uppercase font-mono-tech">Match Score</div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
