"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, FileText, ShieldCheck, Sparkles, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { QuotationItem, RFQItem, Vendor } from "@/lib/types";
import { Button, Card, PageHeader, Select, StatusBadge } from "@/components/ui/primitives";

export default function ExtractionIndexPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const [rfqId, setRfqId] = useState<string>("");
  const [vendorId, setVendorId] = useState<string>("");
  const [file, setFile] = useState<File | null>(null);

  const { data: quotes = [] } = useQuery<QuotationItem[]>({
    queryKey: ["quotations"],
    queryFn: async () => (await api.get("/api/quotations")).data,
  });
  const { data: rfqs = [] } = useQuery<RFQItem[]>({
    queryKey: ["rfqs"],
    queryFn: async () => (await api.get("/api/rfqs")).data,
  });
  const { data: vendors = [] } = useQuery<Vendor[]>({
    queryKey: ["vendors"],
    queryFn: async () => (await api.get("/api/vendors")).data,
  });

  const uploadMut = useMutation({
    mutationFn: async () => {
      if (!file || !rfqId || !vendorId) throw new Error("Select RFQ, vendor, and quotation file.");
      const fd = new FormData();
      fd.append("rfq_id", rfqId);
      fd.append("vendor_id", vendorId);
      fd.append("file", file);
      return (await api.post("/api/quotations/upload", fd, { headers: { "Content-Type": "multipart/form-data" } })).data;
    },
    onSuccess: (created) => {
      toast.success(`Extracted ${created.quotation_number} via ${created.extraction_method}`);
      qc.invalidateQueries({ queryKey: ["quotations"] });
      router.push(`/extraction/${created.id}`);
    },
    onError: (err) => toast.error(getApiError(err, "Upload failed")),
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="AI Document Extraction"
        code="DOC-INTEL"
        subtitle="Upload supplier PDF, XLSX, CSV, or scanned quotations for automated PyMuPDF/OCR parsing, SHA-256 verification, and split-screen human review."
      />

      {/* Upload Pipeline Card */}
      <Card className="border-l-4 border-l-[#E87522]">
        <div className="flex flex-col lg:flex-row lg:items-end gap-3">
          <div className="flex-1 min-w-[200px]">
            <label className="block text-[11px] font-semibold uppercase text-[#64748B] mb-1">Target RFQ</label>
            <Select value={rfqId} onChange={(e) => setRfqId(e.target.value)} className="w-full">
              <option value="">Select RFQ...</option>
              {rfqs.map((r) => (
                <option key={r.id} value={r.id}>{r.rfq_number} — {r.title.slice(0, 48)}</option>
              ))}
            </Select>
          </div>
          <div className="flex-1 min-w-[200px]">
            <label className="block text-[11px] font-semibold uppercase text-[#64748B] mb-1">Supplier</label>
            <Select value={vendorId} onChange={(e) => setVendorId(e.target.value)} className="w-full">
              <option value="">Select vendor...</option>
              {vendors.map((v) => (
                <option key={v.id} value={v.id}>{v.vendor_code} — {v.company_name}</option>
              ))}
            </Select>
          </div>
          <div className="flex-1 min-w-[220px]">
            <label className="block text-[11px] font-semibold uppercase text-[#64748B] mb-1">Quotation Document (PDF/XLSX/CSV/IMG)</label>
            <input
              type="file"
              accept=".pdf,.xlsx,.xls,.csv,.png,.jpg,.jpeg"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-xs border border-[var(--border)] rounded-[6px] h-9 px-2 py-1.5 bg-[var(--card)]"
            />
          </div>
          <Button
            variant="accent"
            onClick={() => uploadMut.mutate()}
            disabled={uploadMut.isPending || !file || !rfqId || !vendorId}
          >
            <Upload className="w-4 h-4" />
            {uploadMut.isPending ? "Extracting..." : "Upload & Extract"}
          </Button>
        </div>
        <div className="mt-2.5 flex flex-wrap items-center gap-4 text-[11px] text-[#64748B]">
          <span className="flex items-center gap-1"><ShieldCheck className="w-3.5 h-3.5 text-[#16805B]" /> SHA-256 integrity hash computed</span>
          <span className="flex items-center gap-1"><Sparkles className="w-3.5 h-3.5 text-[#E87522]" /> Prompt-injection guard active</span>
          <span className="flex items-center gap-1"><AlertTriangle className="w-3.5 h-3.5 text-[#D97706]" /> Missing fields never silently zeroed</span>
        </div>
      </Card>

      {/* Extracted Documents Queue */}
      <Card className="p-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between">
          <h2 className="font-heading text-[14.5px] font-semibold">Quotation Extraction Workspace Queue</h2>
          <span className="font-mono-tech text-xs text-[#64748B]">{quotes.length} documents</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">Quote #</th>
                <th className="text-left px-3 py-2.5">Vendor</th>
                <th className="text-left px-3 py-2.5">RFQ Ref</th>
                <th className="text-left px-3 py-2.5">Method</th>
                <th className="text-center px-3 py-2.5">Confidence</th>
                <th className="text-center px-3 py-2.5">Missing</th>
                <th className="text-left px-3 py-2.5">Status</th>
                <th className="text-right px-4 py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {quotes.map((q) => (
                <tr key={q.id} className="hover:bg-[var(--card-subtle)]">
                  <td className="px-4 py-2.5 font-mono-tech font-semibold">{q.quotation_number}</td>
                  <td className="px-3 py-2.5 font-medium">{q.vendor_name}</td>
                  <td className="px-3 py-2.5 font-mono-tech text-[#185A9D]">{q.rfq_number}</td>
                  <td className="px-3 py-2.5 text-xs text-[#64748B]">{q.extraction_method}</td>
                  <td className="px-3 py-2.5 text-center font-mono-tech font-semibold">
                    {Math.round(q.overall_confidence * 100)}%
                  </td>
                  <td className="px-3 py-2.5 text-center font-mono-tech">
                    {q.missing_fields.length > 0 ? (
                      <span className="text-[#C33535] font-semibold">{q.missing_fields.length}</span>
                    ) : (
                      <span className="text-[#16805B]">0</span>
                    )}
                  </td>
                  <td className="px-3 py-2.5"><StatusBadge status={q.extraction_status} /></td>
                  <td className="px-4 py-2.5 text-right">
                    <Link href={`/extraction/${q.id}`}>
                      <Button variant="primary" size="sm">
                        <FileText className="w-3.5 h-3.5" /> Open Split Review
                      </Button>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
