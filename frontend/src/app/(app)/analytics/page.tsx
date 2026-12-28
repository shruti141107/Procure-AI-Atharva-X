"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { formatINRCompact } from "@/lib/format";
import type { DashboardSummary } from "@/lib/types";
import { Card, PageHeader, Skeleton } from "@/components/ui/primitives";

export default function AnalyticsPage() {
  const { data, isLoading } = useQuery<DashboardSummary>({
    queryKey: ["dashboard-analytics"],
    queryFn: async () => (await api.get("/api/dashboard/summary")).data,
  });

  if (isLoading || !data) {
    return <Skeleton className="h-96 w-full" />;
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="Procurement Analytics"
        code="BI-FY2627"
        subtitle="Category expenditure, quotation turnaround velocity, delivery reliability, and procurement risk heatmap."
      />

      <div className="grid lg:grid-cols-2 gap-4">
        <Card>
          <h3 className="font-heading text-[14.5px] font-semibold mb-1">Material Category Expenditure</h3>
          <p className="text-xs text-[#64748B] mb-3">Total RFQ estimated value by railway component family</p>
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.category_spend} layout="vertical" margin={{ left: 20, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis type="number" tickFormatter={(v) => formatINRCompact(v).replace("₹", "")} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="category" width={125} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => formatINRCompact(v)} />
                <Bar dataKey="value" name="Spend Value" fill="#0B2545" radius={[0, 3, 3, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h3 className="font-heading text-[14.5px] font-semibold mb-1">Average Quotation Turnaround Time</h3>
          <p className="text-xs text-[#64748B] mb-3">Hours from RFQ publication to supplier bid receipt</p>
          <div className="h-[280px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.charts.turnaround_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} unit="h" />
                <Tooltip />
                <Line type="monotone" dataKey="hours" name="Avg Hours" stroke="#E87522" strokeWidth={2.5} dot={{ r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <Card>
        <h3 className="font-heading text-[14.5px] font-semibold mb-1">Procurement Risk Heatmap (Category × Severity)</h3>
        <p className="text-xs text-[#64748B] mb-3">Count of monitored risk flags segmented by rolling stock category</p>
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px] border-collapse">
            <thead>
              <tr className="bg-[var(--card-subtle)] border-b border-[var(--border)]">
                <th className="text-left px-3 py-2 font-semibold">Material Category</th>
                <th className="text-center px-3 py-2 font-semibold text-[#16805B]">LOW</th>
                <th className="text-center px-3 py-2 font-semibold text-[#D97706]">MEDIUM</th>
                <th className="text-center px-3 py-2 font-semibold text-[#E87522]">HIGH</th>
                <th className="text-center px-3 py-2 font-semibold text-[#C33535]">CRITICAL</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {data.charts.risk_heatmap.map((row) => (
                <tr key={row.category}>
                  <td className="px-3 py-2.5 font-medium">{row.category}</td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="inline-block w-14 py-1 rounded font-mono-tech font-semibold text-xs" style={{ background: `rgba(22,128,91,${0.12 + row.LOW * 0.18})`, color: "#16805B" }}>{row.LOW}</span>
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="inline-block w-14 py-1 rounded font-mono-tech font-semibold text-xs" style={{ background: `rgba(217,119,6,${0.12 + row.MEDIUM * 0.18})`, color: "#B45309" }}>{row.MEDIUM}</span>
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="inline-block w-14 py-1 rounded font-mono-tech font-semibold text-xs" style={{ background: `rgba(232,117,34,${0.12 + row.HIGH * 0.18})`, color: "#C2410C" }}>{row.HIGH}</span>
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="inline-block w-14 py-1 rounded font-mono-tech font-semibold text-xs" style={{ background: row.CRITICAL > 0 ? "rgba(195,53,53,0.28)" : "rgba(148,163,184,0.12)", color: row.CRITICAL > 0 ? "#C33535" : "#64748B" }}>{row.CRITICAL}</span>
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
