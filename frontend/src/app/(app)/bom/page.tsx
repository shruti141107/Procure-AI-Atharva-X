"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Download, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import { Button, Card, Input, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface BOMPreview {
  id: number;
  filename: string;
  project_number: string;
  total_rows: number;
  valid_rows: number;
  duplicate_rows: number;
  error_rows: number;
  status: string;
  rows: {
    row_number: number;
    material_code: string;
    material_name: string;
    category: string;
    material_grade: string;
    quantity: number;
    unit: string;
    estimated_unit_cost: number;
    status: string;
    issues: string[];
  }[];
}

export default function BOMPage() {
  const qc = useQueryClient();
  const [project, setProject] = useState("WGN-BOXNHL-2027");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<BOMPreview | null>(null);

  const { data: history = [] } = useQuery<BOMPreview[]>({
    queryKey: ["bom-uploads"],
    queryFn: async () => (await api.get("/api/bom/uploads")).data,
  });

  const previewMut = useMutation({
    mutationFn: async () => {
      if (!file) throw new Error("Choose an Excel or CSV BOM file.");
      const fd = new FormData();
      fd.append("file", file);
      return (await api.post(`/api/bom/preview?project_number=${encodeURIComponent(project)}`, fd, { headers: { "Content-Type": "multipart/form-data" } })).data;
    },
    onSuccess: (res) => {
      setPreview(res);
      toast.success(`Parsed ${res.total_rows} row(s): ${res.valid_rows} valid, ${res.duplicate_rows} duplicates, ${res.error_rows} errors.`);
      qc.invalidateQueries({ queryKey: ["bom-uploads"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const commitMut = useMutation({
    mutationFn: async (id: number) => (await api.post(`/api/bom/${id}/commit`)).data,
    onSuccess: (res) => {
      toast.success(`Imported to Requisition ${res.req_number}`);
      setPreview(null);
      qc.invalidateQueries({ queryKey: ["bom-uploads"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="BOM Management & Import"
        code="BOM-XLSX"
        subtitle="Upload wagon Bill of Materials (Excel/CSV) with automatic validation, duplicate material detection, and one-click requisition import."
        actions={
          <a href="/api/bom/template" target="_blank" rel="noreferrer">
            <Button variant="secondary" size="sm"><Download className="w-3.5 h-3.5" /> Download Template</Button>
          </a>
        }
      />

      <Card className="border-l-4 border-l-[#0B2545]">
        <div className="flex flex-col md:flex-row md:items-end gap-3">
          <div className="flex-1">
            <label className="block text-[11px] font-semibold uppercase text-[#64748B] mb-1">Wagon Project Number</label>
            <Input value={project} onChange={(e) => setProject(e.target.value)} />
          </div>
          <div className="flex-1">
            <label className="block text-[11px] font-semibold uppercase text-[#64748B] mb-1">BOM File (.xlsx, .csv)</label>
            <input type="file" accept=".xlsx,.xls,.csv" onChange={(e) => setFile(e.target.files?.[0] || null)} className="block w-full text-xs border border-[var(--border)] rounded-[6px] h-9 px-2 py-1.5 bg-[var(--card)]" />
          </div>
          <Button variant="accent" onClick={() => previewMut.mutate()} disabled={!file || previewMut.isPending}>
            <Upload className="w-4 h-4" /> Validate & Preview
          </Button>
        </div>
      </Card>

      {preview && (
        <Card className="p-0 overflow-hidden">
          <div className="px-4 py-3 border-b border-[var(--border)] flex flex-wrap items-center justify-between gap-2 bg-[var(--card-subtle)]">
            <div className="text-sm font-semibold">
              Preview: {preview.filename} <span className="font-mono-tech text-xs text-[#64748B] ml-2">({preview.valid_rows} valid / {preview.duplicate_rows} dup / {preview.error_rows} err)</span>
            </div>
            <Button variant="success" size="sm" onClick={() => commitMut.mutate(preview.id)} disabled={preview.valid_rows === 0}>
              <CheckCircle2 className="w-3.5 h-3.5" /> Import Valid Rows to Requisition
            </Button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-[12px]">
              <thead className="border-b border-[var(--border)] text-[#476582]">
                <tr>
                  <th className="px-3 py-2 text-left">Row</th>
                  <th className="px-3 py-2 text-left">Code</th>
                  <th className="px-3 py-2 text-left">Material</th>
                  <th className="px-3 py-2 text-left">Grade</th>
                  <th className="px-3 py-2 text-right">Qty</th>
                  <th className="px-3 py-2 text-left">Status</th>
                  <th className="px-3 py-2 text-left">Validation Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {preview.rows.map((r) => (
                  <tr key={r.row_number}>
                    <td className="px-3 py-2 font-mono-tech">{r.row_number}</td>
                    <td className="px-3 py-2 font-mono-tech font-semibold">{r.material_code}</td>
                    <td className="px-3 py-2">{r.material_name}</td>
                    <td className="px-3 py-2 font-mono-tech text-xs">{r.material_grade}</td>
                    <td className="px-3 py-2 text-right font-mono-tech">{r.quantity} {r.unit}</td>
                    <td className="px-3 py-2"><StatusBadge status={r.status} /></td>
                    <td className="px-3 py-2 text-xs text-[#C33535]">{r.issues.join("; ") || "OK"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <Card className="p-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-[var(--border)] font-heading text-sm font-semibold">Recent BOM Import History</div>
        <div className="p-4 text-xs text-[#64748B]">
          {history.length === 0 ? "No BOM spreadsheets uploaded yet. Download the template above to test live validation." : (
            <div className="divide-y divide-[var(--border)]">
              {history.map((h) => (
                <div key={h.id} className="py-2 flex items-center justify-between">
                  <div>
                    <span className="font-semibold text-[#14263B] dark:text-slate-100">{h.filename}</span>
                    <span className="ml-2 font-mono-tech text-[#64748B]">{h.project_number}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="font-mono-tech">{h.valid_rows}/{h.total_rows} valid</span>
                    <StatusBadge status={h.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
