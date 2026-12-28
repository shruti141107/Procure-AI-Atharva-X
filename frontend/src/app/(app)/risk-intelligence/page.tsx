"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { Button, Card, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

interface RiskResp {
  summary: { total: number; CRITICAL: number; HIGH: number; MEDIUM: number; LOW: number };
  flags: {
    id: number;
    rfq_number: string;
    vendor_name: string;
    risk_type: string;
    severity: string;
    title: string;
    reason: string;
    evidence: string;
    suggested_action: string;
    statistical_metric: string;
    status: string;
  }[];
}

export default function RiskIntelligencePage() {
  const qc = useQueryClient();
  const [sev, setSev] = useState("");

  const { data } = useQuery<RiskResp>({
    queryKey: ["risk-flags", sev],
    queryFn: async () => (await api.get(`/api/risk/flags${sev ? `?severity=${sev}` : ""}`)).data,
  });

  const scanMut = useMutation({
    mutationFn: async () => (await api.post("/api/risk/scan")).data,
    onSuccess: (res) => {
      toast.success(res.message);
      qc.invalidateQueries({ queryKey: ["risk-flags"] });
    },
  });

  const summary = data?.summary || { total: 0, CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };

  return (
    <div className="space-y-4">
      <PageHeader
        title="Risk Intelligence Engine"
        code="RISK-IQR"
        subtitle="Z-score & IQR price outlier analysis, HHI supplier concentration, expired RDSO certs, duplicate SHA-256 detection, and prompt-injection guards."
        actions={
          <>
            <Select value={sev} onChange={(e) => setSev(e.target.value)}>
              <option value="">All Severities</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </Select>
            <Button variant="accent" onClick={() => scanMut.mutate()} disabled={scanMut.isPending}>
              <RefreshCw className="w-3.5 h-3.5" /> Run Risk Scan
            </Button>
          </>
        }
      />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: "Critical", val: summary.CRITICAL, border: "border-t-[#C33535]", text: "text-[#C33535]" },
          { label: "High", val: summary.HIGH, border: "border-t-[#E87522]", text: "text-[#E87522]" },
          { label: "Medium", val: summary.MEDIUM, border: "border-t-[#D97706]", text: "text-[#D97706]" },
          { label: "Low", val: summary.LOW, border: "border-t-[#16805B]", text: "text-[#16805B]" },
        ].map((k) => (
          <Card key={k.label} className={`border-t-[3px] ${k.border}`}>
            <div className="text-[11px] uppercase font-semibold text-[#64748B]">{k.label} Flags</div>
            <div className={`font-mono-tech text-2xl font-bold mt-1 ${k.text}`}>{k.val}</div>
          </Card>
        ))}
      </div>

      <div className="space-y-3">
        {(data?.flags || []).map((f) => (
          <Card key={f.id} className="p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <ShieldAlert className={`w-4 h-4 shrink-0 ${f.severity === "CRITICAL" ? "text-[#C33535]" : f.severity === "HIGH" ? "text-[#E87522]" : "text-[#D97706]"}`} />
                <span className="font-heading font-semibold text-[14.5px]">{f.title}</span>
              </div>
              <div className="flex items-center gap-2">
                {f.statistical_metric && <span className="engineering-label">{f.statistical_metric}</span>}
                <StatusBadge status={f.severity} />
              </div>
            </div>
            <p className="text-[12.5px] text-[#476582] dark:text-slate-300 mt-1.5">{f.reason}</p>
            <div className="mt-2.5 grid sm:grid-cols-2 gap-2 text-[11.5px] border-t border-[var(--border)] pt-2">
              <div><strong className="text-[#14263B] dark:text-slate-200">Evidence:</strong> <span className="font-mono-tech text-[#64748B]">{f.evidence}</span></div>
              <div><strong className="text-[#14263B] dark:text-slate-200">Suggested Action:</strong> <span className="text-[#476582] dark:text-slate-300">{f.suggested_action}</span></div>
            </div>
          </Card>
        ))}
      </div>

      <p className="text-[11px] text-[#64748B] italic">
        Governance Note: Statistical anomalies (Z-score / IQR) indicate pricing variance requiring engineering scope verification — they never classify a supplier as fraudulent on their own.
      </p>
    </div>
  );
}
