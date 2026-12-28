"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, PageHeader } from "@/components/ui/primitives";

interface SettingsResp {
  ai_provider: string;
  database_dialect: string;
  storage_backend: string;
  settings: { key: string; value: Record<string, unknown>; description: string }[];
  exchange_rates: { id: number; currency_from: string; currency_to: string; rate: number; source: string; effective_date: string }[];
}

export default function SystemSettingsPage() {
  const { data } = useQuery<SettingsResp>({
    queryKey: ["system-settings"],
    queryFn: async () => (await api.get("/api/admin/settings")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="System Settings & FX Configuration" code="SYS-CFG" subtitle="Active infrastructure backends, AI guardrails, default scoring policy, and RBI exchange reference rates." />
      <div className="grid sm:grid-cols-3 gap-4">
        <Card><div className="text-[11px] uppercase text-[#64748B] font-semibold">Database Engine</div><div className="font-mono-tech text-sm font-semibold mt-1">{data?.database_dialect}</div></Card>
        <Card><div className="text-[11px] uppercase text-[#64748B] font-semibold">AI Provider Mode</div><div className="font-mono-tech text-sm font-semibold mt-1">{data?.ai_provider?.toUpperCase()}</div></Card>
        <Card><div className="text-[11px] uppercase text-[#64748B] font-semibold">Document Storage</div><div className="font-mono-tech text-sm font-semibold mt-1">{data?.storage_backend?.toUpperCase()}</div></Card>
      </div>

      <Card className="p-0 overflow-hidden">
        <div className="px-4 py-3 border-b border-[var(--border)] font-heading text-sm font-semibold">Configured Foreign Exchange Rates</div>
        <table className="w-full text-[12.5px]">
          <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
            <tr><th className="text-left px-4 py-2">Pair</th><th className="text-right px-3 py-2">Rate</th><th className="text-left px-3 py-2">Source</th><th className="text-left px-4 py-2">Effective Date</th></tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {(data?.exchange_rates || []).map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-2.5 font-mono-tech font-semibold">{r.currency_from} / {r.currency_to}</td>
                <td className="px-3 py-2.5 text-right font-mono-tech font-bold">₹{r.rate.toFixed(4)}</td>
                <td className="px-3 py-2.5 text-xs">{r.source}</td>
                <td className="px-4 py-2.5 font-mono-tech text-xs">{r.effective_date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <div className="grid md:grid-cols-3 gap-4">
        {(data?.settings || []).map((s) => (
          <Card key={s.key} className="space-y-1.5">
            <div className="font-mono-tech text-xs font-semibold text-[#185A9D]">{s.key}</div>
            <p className="text-[11.5px] text-[#64748B]">{s.description}</p>
            <pre className="p-2 rounded bg-[var(--card-subtle)] border border-[var(--border)] text-[10.5px] font-mono-tech overflow-x-auto">
              {JSON.stringify(s.value, null, 2)}
            </pre>
          </Card>
        ))}
      </div>
    </div>
  );
}
