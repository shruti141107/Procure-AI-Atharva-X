"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, Trash2, X } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { Material } from "@/lib/types";
import { CategoryRailwayIcon } from "@/components/brand/CategoryIcons";
import { Button, Card, Input, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

const CATEGORIES = [
  "Bogie Assemblies", "Centre Sill Assemblies", "Railway Couplers", "Brake Beam Assemblies",
  "Steel Plates", "Railway Wheelsets", "Axles", "Bearings", "Brake Systems",
  "Electrical Systems", "Suspension Systems", "Fasteners", "Fabricated Components", "Welding Consumables",
];

export default function MaterialsPage() {
  const qc = useQueryClient();
  const [cat, setCat] = useState("");
  const [search, setSearch] = useState("");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    material_code: "", name: "", category: "Steel Plates", unit: "MT",
    material_grade: "IS 2062 E350", drawing_reference: "", estimated_unit_cost: "68500",
    hsn_code: "7208", default_gst_percent: "18", required_certifications: "ISO 9001:2015, RDSO Approval",
  });

  const { data: materials = [] } = useQuery<Material[]>({
    queryKey: ["materials", cat, search],
    queryFn: async () => {
      const qs = new URLSearchParams();
      if (cat) qs.set("category", cat);
      if (search) qs.set("q", search);
      return (await api.get(`/api/materials?${qs.toString()}`)).data;
    },
  });

  const createMut = useMutation({
    mutationFn: async () =>
      (await api.post("/api/materials", {
        ...form,
        estimated_unit_cost: Number(form.estimated_unit_cost),
        default_gst_percent: Number(form.default_gst_percent),
        required_certifications: form.required_certifications.split(",").map((s) => s.trim()).filter(Boolean),
        technical_attributes: { material_grade: form.material_grade },
      })).data,
    onSuccess: () => {
      toast.success("Material added to Master Register.");
      setOpen(false);
      qc.invalidateQueries({ queryKey: ["materials"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const delMut = useMutation({
    mutationFn: async (id: number) => (await api.delete(`/api/materials/${id}`)).data,
    onSuccess: () => {
      toast.success("Material marked inactive.");
      qc.invalidateQueries({ queryKey: ["materials"] });
    },
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Material Master"
        code="MAT-14"
        subtitle="Standardized railway rolling stock material specifications, grades, drawings, HSN codes, and mandatory certifications."
        actions={
          <Button variant="accent" onClick={() => setOpen(true)}>
            <Plus className="w-4 h-4" /> Add Material
          </Button>
        }
      />

      <Card className="p-3 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-3.5 h-3.5 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2" />
          <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search code, name, or grade..." className="pl-8" />
        </div>
        <Select value={cat} onChange={(e) => setCat(e.target.value)}>
          <option value="">All 14 Categories</option>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </Select>
      </Card>

      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">Code</th>
                <th className="text-left px-3 py-2.5">Material Name</th>
                <th className="text-left px-3 py-2.5">Category</th>
                <th className="text-left px-3 py-2.5">Grade</th>
                <th className="text-left px-3 py-2.5">Drawing Ref</th>
                <th className="text-right px-3 py-2.5">Est. Unit Cost</th>
                <th className="text-center px-3 py-2.5">Unit</th>
                <th className="text-left px-3 py-2.5">Status</th>
                <th className="text-right px-4 py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {materials.map((m) => (
                <tr key={m.id} className="hover:bg-[var(--card-subtle)]">
                  <td className="px-4 py-2.5 font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">{m.material_code}</td>
                  <td className="px-3 py-2.5 font-medium">{m.name}</td>
                  <td className="px-3 py-2.5">
                    <span className="inline-flex items-center gap-1.5 text-xs text-[#476582] dark:text-slate-300">
                      <CategoryRailwayIcon category={m.category} className="w-3.5 h-3.5" />
                      {m.category}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs">{m.material_grade}</td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs text-[#64748B]">{m.drawing_reference || "—"}</td>
                  <td className="px-3 py-2.5 text-right font-mono-tech font-semibold">{m.estimated_unit_cost_formatted}</td>
                  <td className="px-3 py-2.5 text-center font-mono-tech text-xs">{m.unit}</td>
                  <td className="px-3 py-2.5"><StatusBadge status={m.status} /></td>
                  <td className="px-4 py-2.5 text-right">
                    <button type="button" onClick={() => delMut.mutate(m.id)} className="text-[#64748B] hover:text-[#C33535] p-1 cursor-pointer" title="Deactivate">
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {open && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <div className="surface-card w-full max-w-xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-base font-semibold">Add Railway Material</h3>
              <button type="button" onClick={() => setOpen(false)} className="cursor-pointer"><X className="w-4 h-4" /></button>
            </div>
            <div className="grid sm:grid-cols-2 gap-3 text-xs">
              <div><label className="font-medium block mb-1">Material Code</label><Input value={form.material_code} onChange={(e) => setForm({ ...form, material_code: e.target.value })} placeholder="STL-PL-16MM" /></div>
              <div><label className="font-medium block mb-1">Category</label><Select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full">{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</Select></div>
              <div className="sm:col-span-2"><label className="font-medium block mb-1">Material Name</label><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="High Tensile Steel Plate 16mm" /></div>
              <div><label className="font-medium block mb-1">Grade</label><Input value={form.material_grade} onChange={(e) => setForm({ ...form, material_grade: e.target.value })} /></div>
              <div><label className="font-medium block mb-1">Drawing Reference</label><Input value={form.drawing_reference} onChange={(e) => setForm({ ...form, drawing_reference: e.target.value })} placeholder="DRG/WGN/..." /></div>
              <div><label className="font-medium block mb-1">Unit</label><Select value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })} className="w-full"><option value="MT">MT</option><option value="kg">kg</option><option value="nos">nos</option><option value="set">set</option></Select></div>
              <div><label className="font-medium block mb-1">Estimated Unit Cost (INR)</label><Input type="number" value={form.estimated_unit_cost} onChange={(e) => setForm({ ...form, estimated_unit_cost: e.target.value })} /></div>
              <div className="sm:col-span-2"><label className="font-medium block mb-1">Required Certifications (comma separated)</label><Input value={form.required_certifications} onChange={(e) => setForm({ ...form, required_certifications: e.target.value })} /></div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" size="sm" onClick={() => setOpen(false)}>Cancel</Button>
              <Button variant="primary" size="sm" onClick={() => createMut.mutate()} disabled={!form.material_code || !form.name}>Save Material</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
