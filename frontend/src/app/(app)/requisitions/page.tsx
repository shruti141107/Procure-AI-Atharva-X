"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FilePlus2, Plus, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { Material } from "@/lib/types";
import { Button, Card, Input, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

interface ReqItem {
  id: number;
  req_number: string;
  department: string;
  plant_name: string;
  project_number: string;
  required_delivery_date: string;
  priority: string;
  estimated_budget_formatted: string;
  status: string;
  lines: { id: number; material_code: string; material_name: string; quantity: number; unit: string }[];
}

export default function RequisitionsPage() {
  const qc = useQueryClient();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    department: "Wagon Fabrication — Bay 2",
    project_number: "IR-BOXNHL-2027-02",
    required_delivery_date: "2027-02-20",
    priority: "HIGH",
    technical_specs: "",
    material_id: "",
    quantity: "100",
  });

  const { data: reqs = [] } = useQuery<ReqItem[]>({
    queryKey: ["requisitions"],
    queryFn: async () => (await api.get("/api/requisitions")).data,
  });
  const { data: materials = [] } = useQuery<Material[]>({
    queryKey: ["materials-all"],
    queryFn: async () => (await api.get("/api/materials")).data,
  });

  const createMut = useMutation({
    mutationFn: async () => {
      const m = materials.find((x) => String(x.id) === form.material_id);
      if (!m) throw new Error("Select a material.");
      return (await api.post("/api/requisitions", {
        department: form.department,
        project_number: form.project_number,
        required_delivery_date: form.required_delivery_date,
        priority: form.priority,
        technical_specs: form.technical_specs || m.description,
        lines: [{
          material_id: m.id,
          material_code: m.material_code,
          material_name: m.name,
          quantity: Number(form.quantity),
          unit: m.unit,
          estimated_unit_cost: m.estimated_unit_cost,
        }],
      })).data;
    },
    onSuccess: (res) => {
      toast.success(`Requisition ${res.req_number} created.`);
      setOpen(false);
      qc.invalidateQueries({ queryKey: ["requisitions"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const genRfqMut = useMutation({
    mutationFn: async (reqId: number) => {
      const draft = (await api.post(`/api/rfqs/generate-draft?requisition_id=${reqId}`)).data;
      return (await api.post("/api/rfqs", {
        title: draft.title,
        requisition_id: reqId,
        category: draft.category,
        deadline: draft.deadline,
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
    onSuccess: (rfq) => {
      toast.success(`AI Draft ${rfq.rfq_number} generated — missing terms clearly flagged for review.`);
      router.push(`/rfqs/${rfq.id}`);
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Material Requisitions"
        code="MR-IND"
        subtitle="Capture plant material indents linked to wagon projects and convert directly into auditable RFQ drafts."
        actions={<Button variant="accent" onClick={() => setOpen(true)}><Plus className="w-4 h-4" /> New Requisition</Button>}
      />

      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">Req ID</th>
                <th className="text-left px-3 py-2.5">Department / Plant</th>
                <th className="text-left px-3 py-2.5">Project</th>
                <th className="text-left px-3 py-2.5">Line Items</th>
                <th className="text-right px-3 py-2.5">Est. Budget</th>
                <th className="text-left px-3 py-2.5">Priority</th>
                <th className="text-left px-3 py-2.5">Status</th>
                <th className="text-right px-4 py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {reqs.map((r) => (
                <tr key={r.id} className="hover:bg-[var(--card-subtle)]">
                  <td className="px-4 py-2.5 font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">{r.req_number}</td>
                  <td className="px-3 py-2.5">
                    <div className="font-medium">{r.department}</div>
                    <div className="text-[11px] text-[#64748B]">{r.plant_name}</div>
                  </td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs">{r.project_number}</td>
                  <td className="px-3 py-2.5 text-xs">
                    {r.lines.map((ln) => (
                      <div key={ln.id}>{ln.material_code} — {ln.quantity} {ln.unit}</div>
                    ))}
                  </td>
                  <td className="px-3 py-2.5 text-right font-mono-tech font-semibold">{r.estimated_budget_formatted}</td>
                  <td className="px-3 py-2.5"><StatusBadge status={r.priority === "URGENT" ? "CRITICAL" : r.priority} /></td>
                  <td className="px-3 py-2.5"><StatusBadge status={r.status} /></td>
                  <td className="px-4 py-2.5 text-right">
                    <Button variant="primary" size="sm" onClick={() => genRfqMut.mutate(r.id)} disabled={genRfqMut.isPending}>
                      <Sparkles className="w-3.5 h-3.5 text-[#E87522]" /> Generate RFQ
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {open && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="surface-card w-full max-w-lg p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-base font-semibold flex items-center gap-2"><FilePlus2 className="w-4 h-4" /> Create Material Requisition</h3>
              <button type="button" onClick={() => setOpen(false)} className="cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <div className="grid sm:grid-cols-2 gap-3 text-xs">
              <div className="sm:col-span-2">
                <label className="font-medium block mb-1">Material</label>
                <Select value={form.material_id} onChange={(e) => setForm({ ...form, material_id: e.target.value })} className="w-full">
                  <option value="">Select material from master...</option>
                  {materials.map((m) => <option key={m.id} value={m.id}>{m.material_code} — {m.name} ({m.unit})</option>)}
                </Select>
              </div>
              <div><label className="font-medium block mb-1">Quantity</label><Input type="number" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} /></div>
              <div><label className="font-medium block mb-1">Required Date</label><Input type="date" value={form.required_delivery_date} onChange={(e) => setForm({ ...form, required_delivery_date: e.target.value })} /></div>
              <div><label className="font-medium block mb-1">Department</label><Input value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} /></div>
              <div><label className="font-medium block mb-1">Project Number</label><Input value={form.project_number} onChange={(e) => setForm({ ...form, project_number: e.target.value })} /></div>
              <div className="sm:col-span-2"><label className="font-medium block mb-1">Priority</label><Select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} className="w-full"><option value="NORMAL">NORMAL</option><option value="HIGH">HIGH</option><option value="URGENT">URGENT</option></Select></div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" size="sm" onClick={() => setOpen(false)}>Cancel</Button>
              <Button variant="primary" size="sm" onClick={() => createMut.mutate()} disabled={!form.material_id}>Submit Requisition</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
