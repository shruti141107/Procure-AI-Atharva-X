"use client";

import React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, CheckCircle2, Download, Send } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { RFQItem } from "@/lib/types";
import { RailwayTrackStepper } from "@/components/brand/RailwayTrackStepper";
import { Button, Card, Skeleton, StatusBadge } from "@/components/ui/primitives";

export default function RFQDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();

  const { data: rfq, isLoading } = useQuery<RFQItem>({
    queryKey: ["rfq", id],
    queryFn: async () => (await api.get(`/api/rfqs/${id}`)).data,
  });

  const submitApprMut = useMutation({
    mutationFn: async () => (await api.post(`/api/rfqs/${id}/submit-approval`)).data,
    onSuccess: () => {
      toast.success("Submitted for publishing approval.");
      qc.invalidateQueries({ queryKey: ["rfq", id] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const publishMut = useMutation({
    mutationFn: async () => (await api.post(`/api/rfqs/${id}/publish`)).data,
    onSuccess: () => {
      toast.success("RFQ approved and published.");
      qc.invalidateQueries({ queryKey: ["rfq", id] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  if (isLoading || !rfq) return <Skeleton className="h-96 w-full" />;

  return (
    <div className="space-y-4">
      <div className="surface-card p-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 mb-1.5">
            <Link href="/rfqs"><Button variant="secondary" size="sm"><ArrowLeft className="w-3.5 h-3.5" /> RFQs</Button></Link>
            <span className="font-mono-tech text-sm font-bold text-[#0B2545] dark:text-sky-300">{rfq.rfq_number}</span>
            <StatusBadge status={rfq.status} />
            <span className="engineering-label">v{rfq.version}</span>
          </div>
          <h1 className="font-heading text-xl font-semibold">{rfq.title}</h1>
          <p className="text-xs text-[#64748B] mt-0.5">{rfq.category} • {rfq.plant_name} • Deadline: {rfq.deadline} • Est. Value: {rfq.estimated_value_formatted}</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <a href={`/api/rfqs/${rfq.id}/pdf`} target="_blank" rel="noreferrer">
            <Button variant="secondary" size="sm"><Download className="w-3.5 h-3.5" /> PDF</Button>
          </a>
          {rfq.status === "Draft" && (
            <Button variant="accent" size="sm" onClick={() => submitApprMut.mutate()}><Send className="w-3.5 h-3.5" /> Submit Approval</Button>
          )}
          {rfq.status === "Pending Review" && (
            <Button variant="success" size="sm" onClick={() => publishMut.mutate()}><CheckCircle2 className="w-3.5 h-3.5" /> Approve & Publish</Button>
          )}
        </div>
      </div>

      <Card>
        <RailwayTrackStepper currentStage={rfq.lifecycle_stage} />
      </Card>

      {rfq.missing_fields && rfq.missing_fields.length > 0 && (
        <div className="p-3 rounded-[6px] border border-amber-300 bg-amber-50 dark:bg-amber-950/30 text-[#B45309] text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <strong>Review Required — Missing commercial/technical fields:</strong> {rfq.missing_fields.join(", ")}
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-4">
        <Card className="lg:col-span-7 space-y-4">
          <h3 className="font-heading text-sm font-semibold">Technical Specifications</h3>
          <div className="grid sm:grid-cols-2 gap-2 text-xs">
            {Object.entries(rfq.technical_specifications || {}).map(([k, v]) => (
              <div key={k} className="p-2.5 rounded border border-[var(--border)] bg-[var(--card-subtle)]">
                <div className="text-[10.5px] uppercase text-[#64748B] font-semibold">{k.replace(/_/g, " ")}</div>
                <div className="font-mono-tech font-medium mt-0.5">{String(v)}</div>
              </div>
            ))}
          </div>

          <h3 className="font-heading text-sm font-semibold pt-2 border-t border-[var(--border)]">Commercial & Inspection Terms</h3>
          <div className="grid sm:grid-cols-2 gap-2.5 text-xs">
            {[
              ["Delivery Location", rfq.delivery_location],
              ["Delivery Schedule", rfq.delivery_schedule],
              ["Payment Terms", rfq.payment_terms],
              ["Warranty Terms", rfq.warranty_terms],
              ["Freight Terms", rfq.freight_terms],
              ["Inspection", rfq.inspection_requirements],
            ].map(([lbl, val]) => (
              <div key={lbl}>
                <span className="text-[#64748B] block text-[11px]">{lbl}</span>
                <span className={val ? "font-medium" : "text-[#C33535] font-mono-tech text-[11px]"}>
                  {val || "[REVIEW REQUIRED]"}
                </span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="lg:col-span-5 space-y-3">
          <h3 className="font-heading text-sm font-semibold">Invited Suppliers & Received Bids</h3>
          <div className="divide-y divide-[var(--border)] text-xs">
            {(rfq.invites || []).map((inv) => (
              <div key={inv.id} className="py-2 flex items-center justify-between">
                <div>
                  <div className="font-semibold">{inv.company_name}</div>
                  <div className="font-mono-tech text-[10.5px] text-[#64748B]">{inv.vendor_code}</div>
                </div>
                <div className="flex items-center gap-1.5">
                  <StatusBadge status={inv.risk_rating} />
                  <StatusBadge status={inv.status} />
                </div>
              </div>
            ))}
          </div>

          {(rfq.quotations || []).length > 0 && (
            <div className="pt-3 border-t border-[var(--border)]">
              <h4 className="font-semibold text-xs mb-2">Submitted Quotations</h4>
              <div className="space-y-1.5">
                {rfq.quotations?.map((q) => (
                  <Link key={q.id} href={`/extraction/${q.id}`} className="flex items-center justify-between p-2 rounded border border-[var(--border)] hover:bg-[var(--card-subtle)] text-xs">
                    <div>
                      <span className="font-mono-tech font-semibold">{q.quotation_number}</span>
                      <span className="text-[#64748B] ml-2">{q.vendor_name}</span>
                    </div>
                    <StatusBadge status={q.extraction_status} />
                  </Link>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
