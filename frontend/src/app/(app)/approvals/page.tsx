"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, XCircle } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { Button, Card, Input, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface ApprItem {
  id: number;
  rfq_number: string;
  approval_type: string;
  title: string;
  summary: string;
  value_formatted: string;
  status: string;
  requested_by: string;
  decided_by: string;
  decision_reason: string;
  requested_at: string;
}

export default function ApprovalsPage() {
  const qc = useQueryClient();
  const [reasons, setReasons] = useState<Record<number, string>>({});

  const { data: approvals = [] } = useQuery<ApprItem[]>({
    queryKey: ["approvals"],
    queryFn: async () => (await api.get("/api/approvals")).data,
  });

  const decideMut = useMutation({
    mutationFn: async ({ id, decision, reason }: { id: number; decision: "APPROVED" | "REJECTED"; reason: string }) =>
      (await api.post(`/api/approvals/${id}/decide`, { decision, reason })).data,
    onSuccess: (res) => {
      toast.success(res.message);
      qc.invalidateQueries({ queryKey: ["approvals"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Approval Center"
        code="WF-APPR"
        subtitle="Human-in-the-loop governance for RFQ publishing and final award recommendations. Every decision records a mandatory documented reason."
      />
      <div className="space-y-3">
        {approvals.map((a) => (
          <Card key={a.id} className="p-4 space-y-2.5">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="engineering-label">{a.approval_type}</span>
                  <span className="font-mono-tech text-xs text-[#185A9D]">{a.rfq_number}</span>
                  <StatusBadge status={a.status} />
                </div>
                <h3 className="font-heading text-[15.5px] font-semibold mt-1">{a.title}</h3>
              </div>
              <div className="text-right">
                <div className="font-mono-tech text-lg font-bold text-[#0B2545] dark:text-white">{a.value_formatted}</div>
                <div className="text-[11px] text-[#64748B]">Requested by {a.requested_by}</div>
              </div>
            </div>
            <p className="text-[12.5px] text-[#476582] dark:text-slate-300">{a.summary}</p>
            {a.status === "PENDING" ? (
              <div className="pt-2 border-t border-[var(--border)] flex flex-col sm:flex-row gap-2">
                <Input
                  placeholder="Enter mandatory approval / rejection justification..."
                  value={reasons[a.id] || ""}
                  onChange={(e) => setReasons((r) => ({ ...r, [a.id]: e.target.value }))}
                />
                <div className="flex gap-2 shrink-0">
                  <Button
                    variant="success"
                    size="sm"
                    disabled={(reasons[a.id] || "").length < 5 || decideMut.isPending}
                    onClick={() => decideMut.mutate({ id: a.id, decision: "APPROVED", reason: reasons[a.id] })}
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                  </Button>
                  <Button
                    variant="danger"
                    size="sm"
                    disabled={(reasons[a.id] || "").length < 5 || decideMut.isPending}
                    onClick={() => decideMut.mutate({ id: a.id, decision: "REJECTED", reason: reasons[a.id] })}
                  >
                    <XCircle className="w-3.5 h-3.5" /> Reject
                  </Button>
                </div>
              </div>
            ) : (
              <div className="pt-2 border-t border-[var(--border)] text-xs text-[#64748B]">
                Decided by <strong>{a.decided_by}</strong> ({formatDateTime(a.requested_at)}) — Reason: <em>&ldquo;{a.decision_reason}&rdquo;</em>
              </div>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
