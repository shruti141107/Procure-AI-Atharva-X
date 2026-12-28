"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Plus, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { Material, RFQItem } from "@/lib/types";
import { CategoryRailwayIcon } from "@/components/brand/CategoryIcons";
import { Button, Card, Input, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

export default function RFQsPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [open, setOpen] = useState(false);
  const [materialId, setMaterialId] = useState("");
  const [deadline, setDeadline] = useState("2027-01-25");

  const { data: rfqs = [] } = useQuery<RFQItem[]>({
    queryKey: ["rfqs", statusFilter],
    queryFn: async () => (await api.get(`/api/rfqs${statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : ""}`)).data,
  });
  const { data: materials = [] } = useQuery<Material[]>({
    queryKey: ["materials-all"],
    queryFn: async () => (await api.get("/api/materials")).data,
  });

  const draftMut = useMutation({
    mutationFn: async () => {
      const draft = (await api.post(`/api/rfqs/generate-draft${materialId ? `?material_id=${materialId}` : ""}`)).data;
      return (await api.post("/api/rfqs", {
        title: draft.title,
        material_id: materialId ? Number(materialId) : null,
        category: draft.category,
        deadline,
        delivery_location: draft.delivery_location,
        payment_terms: draft.payment_terms,
        warranty_terms: draft.warranty_terms,
        freight_terms: draft.freight_terms,
        inspection_requirements: draft.inspection_requirements,
        required_certificates: draft.required_certificates,
        submission_instructions: draft.submission_instructions,
        technical_specifications: draft.technical_specifications,
        lines: draft.lines,
      })).data;
    },
    onSuccess: (r) => {
      toast.success(`RFQ draft ${r.rfq_number} created — missing clauses highlighted.`);
      setOpen(false);
      qc.invalidateQueries({ queryKey: ["rfqs"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="RFQ Management"
        code="RFQ-HUB"
        subtitle="Generate AI-assisted RFQ drafts without inventing unverified terms, invite qualified suppliers, and track tender lifecycles."
        actions={
          <>
            <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All Statuses</option>
              {["Draft", "Pending Review", "Approved", "Published", "Quotation Received", "Under Evaluation", "Recommendation Ready", "Closed"].map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </Select>
            <Button variant="accent" onClick={() => setOpen(true)}>
              <Plus className="w-4 h-4" /> AI RFQ Draft
            </Button>
          </>
        }
      />

      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">RFQ Number</th>
                <th className="text-left px-3 py-2.5">Title & Category</th>
                <th className="text-center px-3 py-2.5">Ver</th>
                <th className="text-center px-3 py-2.5">Invited / Bids</th>
                <th className="text-right px-3 py-2.5">Est. Value</th>
                <th className="text-left px-3 py-2.5">Status</th>
                <th className="text-left px-3 py-2.5">Deadline</th>
                <th className="text-right px-4 py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {rfqs.map((r) => (
                <tr key={r.id} className="hover:bg-[var(--card-subtle)]">
                  <td className="px-4 py-2.5 font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">
                    <Link href={`/rfqs/${r.id}`} className="hover:underline">{r.rfq_number}</Link>
                  </td>
                  <td className="px-3 py-2.5">
                    <div className="font-medium line-clamp-1">{r.title}</div>
                    <div className="text-[11px] text-[#64748B] flex items-center gap-1 mt-0.5">
                      <CategoryRailwayIcon category={r.category} className="w-3 h-3" /> {r.category} • {r.plant_name}
                    </div>
                  </td>
                  <td className="px-3 py-2.5 text-center font-mono-tech text-xs">v{r.version}</td>
                  <td className="px-3 py-2.5 text-center font-mono-tech">{r.vendors_invited} / <strong className="text-[#16805B]">{r.quotations_received}</strong></td>
                  <td className="px-3 py-2.5 text-right font-mono-tech font-semibold">{r.estimated_value_formatted}</td>
                  <td className="px-3 py-2.5"><StatusBadge status={r.status} /></td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs text-[#64748B]">{r.deadline}</td>
                  <td className="px-4 py-2.5 text-right whitespace-nowrap space-x-1.5">
                    <a href={`/api/rfqs/${r.id}/pdf`} target="_blank" rel="noreferrer">
                      <Button variant="secondary" size="sm"><Download className="w-3.5 h-3.5" /></Button>
                    </a>
                    <Link href={`/rfqs/${r.id}`}>
                      <Button variant="primary" size="sm">Open</Button>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {open && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="surface-card w-full max-w-md p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-base font-semibold flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-[#E87522]" /> Generate AI RFQ Draft
              </h3>
              <button type="button" onClick={() => setOpen(false)} className="cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <p className="text-xs text-[#64748B]">
              Populates verified technical attributes & required certs from Material Master. Missing commercial terms remain visibly flagged — never fabricated.
            </p>
            <div className="space-y-3 text-xs">
              <div>
                <label className="font-medium block mb-1">Material</label>
                <Select value={materialId} onChange={(e) => setMaterialId(e.target.value)} className="w-full">
                  <option value="">Select material...</option>
                  {materials.map((m) => <option key={m.id} value={m.id}>{m.material_code} — {m.name}</option>)}
                </Select>
              </div>
              <div>
                <label className="font-medium block mb-1">Submission Deadline</label>
                <Input type="date" value={deadline} onChange={(e) => setDeadline(e.target.value)} />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" size="sm" onClick={() => setOpen(false)}>Cancel</Button>
              <Button variant="accent" size="sm" onClick={() => draftMut.mutate()} disabled={!materialId || draftMut.isPending}>
                Create Draft
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
