"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { api } from "@/lib/api";
import type { RFQItem } from "@/lib/types";
import { Button, Card, PageHeader } from "@/components/ui/primitives";

export default function ReportsPage() {
  const { data: rfqs = [] } = useQuery<RFQItem[]>({
    queryKey: ["rfqs"],
    queryFn: async () => (await api.get("/api/rfqs")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Reports & Export Center"
        code="RPT-GEN"
        subtitle="Download executive procurement summaries, RFQ tender packages, and comparative statements generated via ReportLab, XlsxWriter, and CSV."
      />
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <Card className="space-y-2">
          <div className="font-heading text-[15px] font-semibold">Executive RFQ Register (CSV)</div>
          <p className="text-xs text-[#64748B]">Full pipeline snapshot of RFQs, deadlines, invited suppliers, and estimated values.</p>
          <a href="/api/dashboard/export-csv" target="_blank" rel="noreferrer">
            <Button variant="primary" size="sm"><Download className="w-3.5 h-3.5" /> Download CSV</Button>
          </a>
        </Card>
        <Card className="space-y-2">
          <div className="font-heading text-[15px] font-semibold">Standard BOM Template (XLSX)</div>
          <p className="text-xs text-[#64748B]">Formatted Excel template for uploading railway wagon Bills of Materials.</p>
          <a href="/api/bom/template" target="_blank" rel="noreferrer">
            <Button variant="secondary" size="sm"><FileSpreadsheet className="w-3.5 h-3.5" /> Download Template</Button>
          </a>
        </Card>
      </div>

      <Card className="p-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-[var(--border)] font-heading text-sm font-semibold">Per-RFQ Tender & Comparative Statements</div>
        <div className="divide-y divide-[var(--border)]">
          {rfqs.map((r) => (
            <div key={r.id} className="px-4 py-3 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div>
                <span className="font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">{r.rfq_number}</span>
                <span className="ml-2 font-medium">{r.title}</span>
              </div>
              <div className="flex gap-2">
                <a href={`/api/rfqs/${r.id}/pdf`} target="_blank" rel="noreferrer">
                  <Button variant="secondary" size="sm"><FileText className="w-3.5 h-3.5" /> RFQ PDF</Button>
                </a>
                {r.quotations_received > 0 && (
                  <>
                    <a href={`/api/evaluations/rfq/${r.id}/commercial/export/pdf`} target="_blank" rel="noreferrer">
                      <Button variant="primary" size="sm"><Download className="w-3.5 h-3.5" /> CS PDF</Button>
                    </a>
                    <a href={`/api/evaluations/rfq/${r.id}/commercial/export/xlsx`} target="_blank" rel="noreferrer">
                      <Button variant="success" size="sm"><FileSpreadsheet className="w-3.5 h-3.5" /> CS XLSX</Button>
                    </a>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
