"use client";

import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Download, FileSpreadsheet } from "lucide-react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/format";
import type { RFQItem } from "@/lib/types";
import { Button, Card, PageHeader, Select, Skeleton, StatusBadge } from "@/components/ui/primitives";

interface CommVendor {
  quotation_id: number;
  quotation_number: string;
  vendor_id: number;
  vendor_name: string;
  vendor_code: string;
  technical_status: string;
  rejection_reason: string;
  currency_original: string;
  exchange_rate_used: number;
  exchange_rate_source: string;
  normalized_quantity: number;
  normalized_unit: string;
  basic_formatted: string;
  discount_formatted: string;
  net_formatted: string;
  tax_formatted: string;
  freight_formatted: string;
  insurance_formatted: string;
  packing_cost: number;
  additional_charges: number;
  total_formatted: string;
  total_compact: string;
  unit_formatted: string;
  diff_from_l1_formatted: string;
  diff_pct: number | null;
  delivery_lead_time_days: number | null;
  payment_terms: string;
  warranty: string;
  issues: string[];
  rank: number | null;
  final_score: number;
  is_recommended: boolean;
}

interface CommResponse {
  rfq_id: number;
  rfq_number: string;
  title: string;
  lowest_eligible_formatted: string;
  vendors: CommVendor[];
}

export default function CommercialComparisonPage() {
  const [rfqId, setRfqId] = useState<number | null>(null);
  const { data: rfqs = [] } = useQuery<RFQItem[]>({
    queryKey: ["rfqs"],
    queryFn: async () => (await api.get("/api/rfqs")).data,
  });

  useEffect(() => {
    if (!rfqId && rfqs.length > 0) {
      const r = rfqs.find((x) => x.quotations_received > 0) || rfqs[0];
      setRfqId(r.id);
    }
  }, [rfqs, rfqId]);

  const { data: comm, isLoading } = useQuery<CommResponse>({
    queryKey: ["comm-statement", rfqId],
    queryFn: async () => (await api.get(`/api/evaluations/rfq/${rfqId}/commercial`)).data,
    enabled: Boolean(rfqId),
  });

  const rows: { label: string; key: keyof CommVendor | "pack_add"; highlight?: boolean }[] = [
    { label: "Technical Status", key: "technical_status" },
    { label: "Original Currency", key: "currency_original" },
    { label: "Basic Material Cost", key: "basic_formatted" },
    { label: "Less: Discount", key: "discount_formatted" },
    { label: "Net Material Cost", key: "net_formatted" },
    { label: "GST / Applicable Tax", key: "tax_formatted" },
    { label: "Freight Charges", key: "freight_formatted" },
    { label: "Transit Insurance", key: "insurance_formatted" },
    { label: "Packing & Additional", key: "pack_add" },
    { label: "Total Landed Cost (INR)", key: "total_formatted", highlight: true },
    { label: "Landed Cost / Unit", key: "unit_formatted" },
    { label: "Delta vs Lowest Eligible (L1)", key: "diff_from_l1_formatted" },
    { label: "Delivery Lead Time", key: "delivery_lead_time_days" },
    { label: "Payment Terms", key: "payment_terms" },
    { label: "Warranty", key: "warranty" },
  ];

  return (
    <div className="space-y-4">
      <PageHeader
        title="Commercial Comparative Statement"
        code="DECIMAL-COST"
        subtitle="Python Decimal landed-cost engine normalizing FX rates, unit conversions, taxes, and freight with anti-double-counting safeguards."
        actions={
          <>
            <Select value={rfqId ?? ""} onChange={(e) => setRfqId(Number(e.target.value))}>
              {rfqs.filter((r) => r.quotations_received > 0).map((r) => (
                <option key={r.id} value={r.id}>{r.rfq_number} — {r.category}</option>
              ))}
            </Select>
            {rfqId && (
              <>
                <a href={`/api/evaluations/rfq/${rfqId}/commercial/export/xlsx`} target="_blank" rel="noreferrer">
                  <Button variant="secondary" size="sm"><FileSpreadsheet className="w-3.5 h-3.5" /> Excel</Button>
                </a>
                <a href={`/api/evaluations/rfq/${rfqId}/commercial/export/pdf`} target="_blank" rel="noreferrer">
                  <Button variant="primary" size="sm"><Download className="w-3.5 h-3.5" /> PDF</Button>
                </a>
              </>
            )}
          </>
        }
      />

      {isLoading || !comm ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <>
          <div className="surface-card p-3.5 flex flex-wrap items-center justify-between gap-2 text-[12.5px]">
            <div>
              <span className="font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">{comm.rfq_number}</span>{" "}
              <span className="text-[#476582] dark:text-slate-300">— {comm.title}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-xs text-[#64748B]">Lowest Eligible Landed Cost (L1):</span>
              <span className="font-mono-tech font-semibold text-[#16805B] text-sm">{comm.lowest_eligible_formatted}</span>
            </div>
          </div>

          <Card className="p-0 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-[12.5px] border-collapse">
                <thead className="sticky top-0 z-10">
                  <tr>
                    <th className="text-left px-4 py-3 bg-[#0B2545] text-white sticky left-0 z-20 min-w-[210px] border-r border-white/10">
                      Cost Component
                    </th>
                    {comm.vendors.map((v) => (
                      <th
                        key={v.quotation_id}
                        className={`text-right px-4 py-3 min-w-[210px] border-r border-[#DCE3EB] ${
                          v.is_recommended
                            ? "bg-emerald-50 dark:bg-emerald-950/40 text-[#0B2545] dark:text-emerald-200 border-t-[3px] border-t-[#16805B]"
                            : v.technical_status === "NON_COMPLIANT"
                            ? "bg-red-50/70 dark:bg-red-950/30 text-[#C33535] border-t-[3px] border-t-[#C33535]"
                            : "bg-[#F3F6F9] dark:bg-[#0D2038] text-[#14263B] dark:text-slate-100"
                        }`}
                      >
                        <div className="flex items-center justify-end gap-1.5">
                          {v.is_recommended && <CheckCircle2 className="w-3.5 h-3.5 text-[#16805B]" />}
                          <span className="font-semibold">{v.vendor_name}</span>
                        </div>
                        <div className="text-[10.5px] font-mono-tech font-normal text-[#64748B] mt-0.5">
                          {v.quotation_number} • {v.rank ? `Rank #${v.rank} (${v.final_score.toFixed(1)})` : "EXCLUDED"}
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {rows.map((r) => (
                    <tr key={r.label} className={r.highlight ? "bg-[#F8FAFC] dark:bg-[#102846] font-semibold" : "hover:bg-[var(--card-subtle)]"}>
                      <td className="px-4 py-2.5 sticky left-0 bg-[var(--card)] z-10 border-r border-[var(--border)] font-medium">
                        {r.label}
                      </td>
                      {comm.vendors.map((v) => {
                        let content: React.ReactNode = "—";
                        if (r.key === "technical_status") {
                          content = <StatusBadge status={v.technical_status} />;
                        } else if (r.key === "currency_original") {
                          content = (
                            <span className="font-mono-tech text-xs">
                              {v.currency_original} {v.currency_original !== "INR" ? `(₹${v.exchange_rate_used.toFixed(2)})` : ""}
                            </span>
                          );
                        } else if (r.key === "pack_add") {
                          content = <span className="font-mono-tech">{formatINR(v.packing_cost + v.additional_charges)}</span>;
                        } else if (r.key === "delivery_lead_time_days") {
                          content = <span className="font-mono-tech">{v.delivery_lead_time_days ? `${v.delivery_lead_time_days} days` : "—"}</span>;
                        } else {
                          const raw = v[r.key];
                          content = (
                            <span className={r.highlight ? "font-mono-tech text-[14px] text-[#0B2545] dark:text-white" : "font-mono-tech"}>
                              {raw !== null && raw !== undefined ? String(raw) : "—"}
                            </span>
                          );
                        }
                        return (
                          <td
                            key={v.quotation_id}
                            className={`px-4 py-2.5 text-right border-r border-[var(--border)] tabular-nums ${
                              v.is_recommended ? "bg-emerald-50/20 dark:bg-emerald-950/10" : ""
                            }`}
                          >
                            {content}
                            {r.highlight && v.diff_pct !== null && v.diff_pct > 0 && (
                              <div className="text-[10px] text-[#64748B] font-normal">+{v.diff_pct}% vs L1</div>
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                  {/* Issues / Validation Notes Row */}
                  <tr>
                    <td className="px-4 py-2.5 sticky left-0 bg-[var(--card)] z-10 border-r border-[var(--border)] font-medium text-[#64748B]">
                      Calculation Warnings
                    </td>
                    {comm.vendors.map((v) => (
                      <td key={v.quotation_id} className="px-4 py-2.5 text-right border-r border-[var(--border)] align-top">
                        {v.issues.length === 0 ? (
                          <span className="text-[11px] text-[#16805B]">Complete & verified</span>
                        ) : (
                          <div className="space-y-1 text-[10.5px] text-[#B45309] dark:text-amber-300 text-left">
                            {v.issues.map((iss, i) => (
                              <div key={i} className="flex items-start gap-1">
                                <AlertCircle className="w-3 h-3 shrink-0 mt-0.5" /> <span>{iss}</span>
                              </div>
                            ))}
                          </div>
                        )}
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
