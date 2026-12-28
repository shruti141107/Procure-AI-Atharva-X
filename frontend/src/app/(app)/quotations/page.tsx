"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { FileSearch } from "lucide-react";
import { api } from "@/lib/api";
import type { QuotationItem } from "@/lib/types";
import { Button, Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

export default function QuotationsInboxPage() {
  const { data: quotes = [] } = useQuery<QuotationItem[]>({
    queryKey: ["quotations"],
    queryFn: async () => (await api.get("/api/quotations")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title="Quotation Inbox"
        code="QTE-INBOX"
        subtitle="Centralized register of all supplier bids received across digital PDF, XLSX, and OCR ingestion channels."
        actions={<Link href="/extraction"><Button variant="accent">Upload Quotation</Button></Link>}
      />

      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">Quotation #</th>
                <th className="text-left px-3 py-2.5">Vendor</th>
                <th className="text-left px-3 py-2.5">RFQ Ref</th>
                <th className="text-left px-3 py-2.5">Grade</th>
                <th className="text-right px-3 py-2.5">Basic Est.</th>
                <th className="text-center px-3 py-2.5">Lead Time</th>
                <th className="text-left px-3 py-2.5">Status</th>
                <th className="text-right px-4 py-2.5">Review</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {quotes.map((q) => (
                <tr key={q.id} className="hover:bg-[var(--card-subtle)]">
                  <td className="px-4 py-2.5 font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">{q.quotation_number}</td>
                  <td className="px-3 py-2.5 font-medium">{q.vendor_name}</td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs">{q.rfq_number}</td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs">{q.material_grade || "—"}</td>
                  <td className="px-3 py-2.5 text-right font-mono-tech font-semibold">{q.est_basic_formatted}</td>
                  <td className="px-3 py-2.5 text-center font-mono-tech text-xs">{q.delivery_lead_time_days ? `${q.delivery_lead_time_days}d` : "—"}</td>
                  <td className="px-3 py-2.5"><StatusBadge status={q.extraction_status} /></td>
                  <td className="px-4 py-2.5 text-right">
                    <Link href={`/extraction/${q.id}`}>
                      <Button variant="secondary" size="sm"><FileSearch className="w-3.5 h-3.5" /> Inspect</Button>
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
