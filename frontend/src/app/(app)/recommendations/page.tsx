"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Award, CheckCircle2 } from "lucide-react";
import { api } from "@/lib/api";
import { Button, Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface RecItem {
  id: number;
  rfq_id: number;
  rfq_number: string;
  rfq_title: string;
  vendor_name: string;
  final_score: number;
  recommended_value_formatted: string;
  estimated_savings_formatted: string;
  rationale: string;
  evidence_summary: string[];
  status: string;
}

export default function RecommendationsPage() {
  const { data: recs = [] } = useQuery<RecItem[]>({
    queryKey: ["recommendations"],
    queryFn: async () => (await api.get("/api/recommendations")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Award Recommendations" code="REC-LOG" subtitle="Auditable procurement award proposals generated from technical compliance and weighted ranking engines." />
      <div className="space-y-3">
        {recs.map((r) => (
          <Card key={r.id} className="p-4 border-l-4 border-l-[#16805B]">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Award className="w-4 h-4 text-[#16805B]" />
                  <span className="font-mono-tech text-xs font-semibold text-[#185A9D]">{r.rfq_number}</span>
                  <StatusBadge status={r.status} />
                </div>
                <h3 className="font-heading text-lg font-semibold mt-1">{r.vendor_name}</h3>
                <p className="text-xs text-[#64748B]">{r.rfq_title}</p>
              </div>
              <div className="text-right font-mono-tech">
                <div className="text-2xl font-bold text-[#16805B]">{r.final_score.toFixed(1)}<span className="text-xs text-[#64748B]">/100</span></div>
                <div className="text-xs">{r.recommended_value_formatted} • Save {r.estimated_savings_formatted}</div>
              </div>
            </div>
            <p className="text-[12.5px] text-[#476582] dark:text-slate-300 mt-2">{r.rationale}</p>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {r.evidence_summary.map((e, i) => (
                <span key={i} className="inline-flex items-center gap-1 text-[11px] text-[#16805B] bg-emerald-50 dark:bg-emerald-950/40 px-2 py-0.5 rounded border border-emerald-200 dark:border-emerald-800">
                  <CheckCircle2 className="w-3 h-3" /> {e}
                </span>
              ))}
            </div>
            <div className="mt-3 pt-2 border-t border-[var(--border)] flex justify-end gap-2">
              <Link href={`/rfqs/${r.rfq_id}`}><Button variant="secondary" size="sm">View RFQ</Button></Link>
              <Link href="/approvals"><Button variant="primary" size="sm">Open Approval Center</Button></Link>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
