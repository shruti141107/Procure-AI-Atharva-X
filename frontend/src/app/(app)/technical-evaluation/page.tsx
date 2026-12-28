"use client";

import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckSquare, RefreshCw, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { RFQItem } from "@/lib/types";
import { Button, Card, Input, PageHeader, Select, Skeleton, StatusBadge } from "@/components/ui/primitives";

interface TechMatrixResponse {
  rfq_id: number;
  rfq_number: string;
  title: string;
  vendors: {
    evaluation_id: number;
    quotation_id: number;
    quotation_number: string;
    vendor_id: number;
    vendor_name: string;
    overall_status: string;
    compliance_score: number;
    passed_checks: number;
    total_checks: number;
    rejection_reason: string;
  }[];
  matrix: {
    spec_key: string;
    label: string;
    required: string;
    offers: Record<string, { offered: string; status: string; deviation: string; evidence: string }>;
  }[];
}

export default function TechnicalEvaluationPage() {
  const qc = useQueryClient();
  const [rfqId, setRfqId] = useState<number | null>(null);
  const [excModal, setExcModal] = useState<{ evaluation_id: number; spec_key: string; vendor_name: string } | null>(null);
  const [resolution, setResolution] = useState("ACCEPTED_DEVIATION");
  const [reason, setReason] = useState("");

  const { data: rfqs = [] } = useQuery<RFQItem[]>({
    queryKey: ["rfqs"],
    queryFn: async () => (await api.get("/api/rfqs")).data,
  });

  useEffect(() => {
    if (!rfqId && rfqs.length > 0) {
      const withQuotes = rfqs.find((r) => r.quotations_received > 0) || rfqs[0];
      setRfqId(withQuotes.id);
    }
  }, [rfqs, rfqId]);

  const { data: tech, isLoading } = useQuery<TechMatrixResponse>({
    queryKey: ["tech-matrix", rfqId],
    queryFn: async () => (await api.get(`/api/evaluations/rfq/${rfqId}/technical`)).data,
    enabled: Boolean(rfqId),
  });

  const rerunMut = useMutation({
    mutationFn: async () => (await api.post(`/api/evaluations/rfq/${rfqId}/run`)).data,
    onSuccess: () => {
      toast.success("Technical & commercial engines recomputed.");
      qc.invalidateQueries({ queryKey: ["tech-matrix", rfqId] });
    },
  });

  const resolveMut = useMutation({
    mutationFn: async () => {
      if (!excModal) return;
      return (await api.post(`/api/evaluations/technical/${excModal.evaluation_id}/exceptions`, {
        spec_key: excModal.spec_key,
        resolution,
        reason,
      })).data;
    },
    onSuccess: () => {
      toast.success("Exception resolution logged to audit history.");
      setExcModal(null);
      setReason("");
      qc.invalidateQueries({ queryKey: ["tech-matrix", rfqId] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Technical Compliance Engine"
        code="TECH-MATRIX"
        subtitle="Hybrid deterministic specification validation. Mandatory material grades, tolerances, and RDSO certifications can never be overridden by AI similarity."
        actions={
          <>
            <Select value={rfqId ?? ""} onChange={(e) => setRfqId(Number(e.target.value))}>
              {rfqs.filter((r) => r.quotations_received > 0).map((r) => (
                <option key={r.id} value={r.id}>{r.rfq_number} ({r.quotations_received} bids)</option>
              ))}
            </Select>
            <Button variant="secondary" onClick={() => rerunMut.mutate()} disabled={rerunMut.isPending}>
              <RefreshCw className="w-3.5 h-3.5" /> Re-evaluate
            </Button>
          </>
        }
      />

      {isLoading || !tech ? (
        <Skeleton className="h-80 w-full" />
      ) : (
        <>
          {/* Vendor Summary Strip */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {tech.vendors.map((v) => (
              <div
                key={v.evaluation_id}
                className={`surface-card p-3.5 border-t-[3px] ${
                  v.overall_status === "COMPLIANT"
                    ? "border-t-[#16805B]"
                    : v.overall_status === "NON_COMPLIANT"
                    ? "border-t-[#C33535]"
                    : "border-t-[#D97706]"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <span className="text-[13px] font-semibold leading-snug">{v.vendor_name}</span>
                  <StatusBadge status={v.overall_status} />
                </div>
                <div className="mt-2 flex items-baseline justify-between">
                  <span className="font-mono-tech text-xl font-semibold">{v.compliance_score}%</span>
                  <span className="text-[11px] font-mono-tech text-[#64748B]">{v.passed_checks}/{v.total_checks} checks</span>
                </div>
                {v.rejection_reason && (
                  <p className="text-[11px] text-[#C33535] mt-1.5 line-clamp-2">{v.rejection_reason}</p>
                )}
              </div>
            ))}
          </div>

          {/* Sticky Comparison Matrix */}
          <Card className="p-0 overflow-hidden">
            <div className="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between">
              <div className="flex items-center gap-2 text-sm font-semibold">
                <CheckSquare className="w-4 h-4 text-[#0B2545]" />
                {tech.rfq_number} — {tech.title}
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-[12px] border-collapse">
                <thead className="bg-[#0B2545] text-white sticky top-0 z-10">
                  <tr>
                    <th className="text-left px-3.5 py-2.5 sticky left-0 bg-[#0B2545] z-20 min-w-[180px]">Specification</th>
                    <th className="text-left px-3 py-2.5 min-w-[140px] border-l border-white/10">Required Value</th>
                    {tech.vendors.map((v) => (
                      <th key={v.vendor_id} className="text-left px-3 py-2.5 min-w-[200px] border-l border-white/10">
                        <div className="truncate">{v.vendor_name}</div>
                        <div className="text-[10px] font-mono-tech text-slate-300 font-normal">{v.quotation_number}</div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {tech.matrix.map((row) => (
                    <tr key={row.spec_key} className="hover:bg-[var(--card-subtle)]">
                      <td className="px-3.5 py-2.5 font-semibold sticky left-0 bg-[var(--card)] z-10 border-r border-[var(--border)]">
                        {row.label}
                      </td>
                      <td className="px-3 py-2.5 font-mono-tech text-[#0B2545] dark:text-sky-300 font-medium bg-[var(--card-subtle)] border-r border-[var(--border)]">
                        {row.required}
                      </td>
                      {tech.vendors.map((v) => {
                        const off = row.offers[String(v.vendor_id)];
                        if (!off) return <td key={v.vendor_id} className="px-3 py-2.5 text-[#64748B]">—</td>;
                        return (
                          <td
                            key={v.vendor_id}
                            className={`px-3 py-2.5 border-r border-[var(--border)] align-top ${
                              off.status === "NON_COMPLIANT" ? "bg-red-50/40 dark:bg-red-950/20" : off.status === "MISSING_EVIDENCE" ? "bg-amber-50/40 dark:bg-amber-950/20" : ""
                            }`}
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-mono-tech font-medium">{off.offered}</span>
                              <StatusBadge status={off.status} />
                            </div>
                            <div className="text-[11px] text-[#64748B] mt-1">{off.deviation}</div>
                            <div className="text-[10.5px] text-[#476582] mt-0.5 italic">{off.evidence}</div>
                            {off.status !== "COMPLIANT" && (
                              <button
                                type="button"
                                onClick={() => setExcModal({ evaluation_id: v.evaluation_id, spec_key: row.spec_key, vendor_name: v.vendor_name })}
                                className="mt-1.5 text-[10.5px] font-medium text-[#185A9D] hover:underline flex items-center gap-1 cursor-pointer"
                              >
                                <ShieldAlert className="w-3 h-3" /> Resolve Exception
                              </button>
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}

      {/* Exception Resolution Modal */}
      {excModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="surface-card w-full max-w-md p-5 space-y-3">
            <h3 className="font-heading text-base font-semibold">Resolve Technical Exception</h3>
            <p className="text-xs text-[#64748B]">
              Vendor: <strong>{excModal.vendor_name}</strong> • Parameter: <span className="font-mono-tech">{excModal.spec_key}</span>
            </p>
            <div>
              <label className="text-xs font-medium block mb-1">Decision</label>
              <Select value={resolution} onChange={(e) => setResolution(e.target.value)} className="w-full">
                <option value="ACCEPTED_DEVIATION">Accepted Engineering Deviation</option>
                <option value="WAIVED_WITH_CONDITION">Waived With Inspection Condition</option>
                <option value="UPHELD_REJECTION">Upheld Rejection</option>
              </Select>
            </div>
            <div>
              <label className="text-xs font-medium block mb-1">Documented Justification (required)</label>
              <Input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="State engineering basis & drawing ref..." />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" size="sm" onClick={() => setExcModal(null)}>Cancel</Button>
              <Button variant="primary" size="sm" disabled={reason.length < 5 || resolveMut.isPending} onClick={() => resolveMut.mutate()}>
                Record Exception
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
