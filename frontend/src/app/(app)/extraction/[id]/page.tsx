"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, CheckCircle2, FileWarning, History, Save, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type { ExtractionFieldItem, QuotationItem } from "@/lib/types";
import { Button, Input, Skeleton, StatusBadge } from "@/components/ui/primitives";

const STATUS_STYLE: Record<string, string> = {
  VERIFIED: "border-l-4 border-l-[#16805B] bg-emerald-50/30 dark:bg-emerald-950/20",
  NEEDS_REVIEW: "border-l-4 border-l-[#D97706] bg-amber-50/30 dark:bg-amber-950/20",
  MISSING: "border-l-4 border-l-[#C33535] bg-red-50/35 dark:bg-red-950/25",
  CORRECTED: "border-l-4 border-l-[#185A9D] bg-blue-50/35 dark:bg-blue-950/20",
};

export default function ExtractionReviewPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [activeField, setActiveField] = useState<ExtractionFieldItem | null>(null);

  const { data: q, isLoading } = useQuery<QuotationItem>({
    queryKey: ["quotation", id],
    queryFn: async () => (await api.get(`/api/quotations/${id}`)).data,
  });

  const saveFieldMut = useMutation({
    mutationFn: async ({ field_key, corrected_value }: { field_key: string; corrected_value: string }) =>
      (await api.patch(`/api/quotations/${id}/fields`, { field_key, corrected_value, reason: "Verified in split-screen document review" })).data,
    onSuccess: () => {
      toast.success("Field correction saved to audit trail.");
      qc.invalidateQueries({ queryKey: ["quotation", id] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const verifyMut = useMutation({
    mutationFn: async () => (await api.post(`/api/quotations/${id}/verify`, { notes: "All fields reviewed" })).data,
    onSuccess: () => {
      toast.success("Quotation marked VERIFIED and ready for evaluation.");
      qc.invalidateQueries({ queryKey: ["quotation", id] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  if (isLoading || !q) return <Skeleton className="h-[600px] w-full" />;

  return (
    <div className="space-y-3">
      {/* Compact Header */}
      <div className="surface-card p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <Link href="/extraction">
            <Button variant="secondary" size="sm"><ArrowLeft className="w-3.5 h-3.5" /> Back</Button>
          </Link>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono-tech text-sm font-semibold text-[#0B2545] dark:text-sky-300">{q.quotation_number}</span>
              <StatusBadge status={q.extraction_status} />
              <span className="engineering-label">{q.rfq_number}</span>
              <span className="text-xs font-medium text-[#64748B] truncate">{q.vendor_name}</span>
            </div>
            <div className="text-[11px] font-mono-tech text-[#64748B] mt-0.5 flex items-center gap-2">
              <ShieldCheck className="w-3 h-3 text-[#16805B]" />
              <span>SHA-256: {q.sha256_hash.slice(0, 20)}...</span>
              <span>•</span>
              <span>{q.extraction_method}</span>
              <span>•</span>
              <span>Confidence: {Math.round(q.overall_confidence * 100)}%</span>
            </div>
          </div>
        </div>
        <Button variant="success" size="sm" onClick={() => verifyMut.mutate()} disabled={verifyMut.isPending}>
          <CheckCircle2 className="w-3.5 h-3.5" /> Save Verification
        </Button>
      </div>

      {q.prompt_injection_flagged && (
        <div className="p-3 rounded-[6px] border border-[#C33535] bg-red-50 dark:bg-red-950/40 text-[#C33535] text-xs flex items-center gap-2 font-medium">
          <FileWarning className="w-4 h-4 shrink-0" />
          SECURITY GUARDRAIL: Suspicious directive-like text detected inside this untrusted supplier document. It was isolated and ignored by the evaluation engine.
        </div>
      )}

      {/* SPLIT-SCREEN: 55% Document Viewer / 45% Structured Fields */}
      <div className="grid lg:grid-cols-12 gap-4 items-start">
        {/* LEFT 55% (7 cols) — Original Document Viewer */}
        <div className="lg:col-span-7 surface-card overflow-hidden flex flex-col">
          <div className="px-3.5 py-2 border-b border-[var(--border)] bg-[var(--card-subtle)] flex items-center justify-between text-xs">
            <span className="font-semibold text-[#14263B] dark:text-slate-100 truncate">
              Original Document: {q.original_filename || `${q.quotation_number}.pdf`}
            </span>
            <span className="font-mono-tech text-[11px] text-[#64748B]">Page {activeField?.source_page || 1} of {q.page_count}</span>
          </div>
          {activeField?.source_snippet && (
            <div className="px-3.5 py-2 bg-amber-50 dark:bg-amber-950/40 border-b border-amber-200 dark:border-amber-800 text-[11.5px] text-[#92400E] dark:text-amber-200">
              <strong>Highlighted Source Evidence ({activeField.label}):</strong>{" "}
              <span className="font-mono-tech">&ldquo;{activeField.source_snippet}&rdquo;</span>
            </div>
          )}
          <div className="h-[680px] bg-slate-100 dark:bg-slate-900">
            {q.has_file && q.file_mime === "application/pdf" ? (
              <iframe
                src={`/api/quotations/${q.id}/document`}
                className="w-full h-full border-0"
                title={`PDF preview for ${q.quotation_number}`}
              />
            ) : (
              <div className="p-6 text-xs font-mono-tech whitespace-pre-wrap text-[#476582] overflow-auto h-full">
                {q.raw_text_preview || "Document preview unavailable."}
              </div>
            )}
          </div>
        </div>

        {/* RIGHT 45% (5 cols) — Editable Extracted Fields */}
        <div className="lg:col-span-5 space-y-3 max-h-[750px] overflow-y-auto pr-0.5">
          <div className="surface-card p-3 flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <span className="font-semibold text-[#14263B] dark:text-slate-100">Extracted Field Verification</span>
            <div className="flex items-center gap-2">
              <span className="text-[#16805B]">● Verified</span>
              <span className="text-[#D97706]">● Review</span>
              <span className="text-[#C33535]">● Missing</span>
              <span className="text-[#185A9D]">● Corrected</span>
            </div>
          </div>

          {(q.fields || []).map((f) => {
            const val = drafts[f.field_key] !== undefined ? drafts[f.field_key] : f.current_value;
            const changed = drafts[f.field_key] !== undefined && drafts[f.field_key] !== f.current_value;
            return (
              <div
                key={f.id}
                onClick={() => setActiveField(f)}
                className={`surface-card p-3 cursor-pointer transition-colors ${STATUS_STYLE[f.status] || ""} ${
                  activeField?.id === f.id ? "ring-2 ring-[#E87522]/40" : ""
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1.5">
                  <span className="text-[11.5px] font-semibold text-[#14263B] dark:text-slate-100">{f.label}</span>
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono-tech text-[10px] text-[#64748B]">p.{f.source_page} • {Math.round(f.confidence * 100)}%</span>
                    <StatusBadge status={f.status} />
                  </div>
                </div>
                <div className="flex gap-2">
                  <Input
                    value={val}
                    onChange={(e) => setDrafts((d) => ({ ...d, [f.field_key]: e.target.value }))}
                    placeholder="Missing — enter verified value"
                    className="h-8 text-[12px] font-mono-tech"
                  />
                  {changed && (
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        saveFieldMut.mutate({ field_key: f.field_key, corrected_value: val });
                      }}
                    >
                      <Save className="w-3.5 h-3.5" />
                    </Button>
                  )}
                </div>
                {f.validation_message && (
                  <div className="mt-1 text-[10.5px] flex items-center gap-1 text-[#C33535] dark:text-red-300">
                    <AlertTriangle className="w-3 h-3 shrink-0" /> {f.validation_message}
                  </div>
                )}
              </div>
            );
          })}

          {q.corrections && q.corrections.length > 0 && (
            <div className="surface-card p-3">
              <div className="text-[11.5px] font-semibold flex items-center gap-1.5 mb-2">
                <History className="w-3.5 h-3.5 text-[#185A9D]" /> Correction Audit Trail
              </div>
              <div className="space-y-1.5 text-[11px]">
                {q.corrections.map((c) => (
                  <div key={c.id} className="border-t border-[var(--border)] pt-1.5 text-[#476582]">
                    <span className="font-mono-tech font-semibold text-[#14263B]">{c.field_key}</span>:{" "}
                    <span className="line-through text-red-600">{c.original_value || "(empty)"}</span> →{" "}
                    <span className="text-[#16805B] font-semibold">{c.corrected_value}</span>
                    <div className="text-[10px] text-[#64748B]">{c.reviewer_name} • {formatDateTime(c.created_at)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
