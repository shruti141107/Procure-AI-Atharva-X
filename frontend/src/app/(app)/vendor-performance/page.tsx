"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import type { Vendor } from "@/lib/types";
import { Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

export default function VendorPerformancePage() {
  const { data: vendors = [] } = useQuery<Vendor[]>({
    queryKey: ["vendors"],
    queryFn: async () => (await api.get("/api/vendors")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Vendor Performance Analytics" code="VND-KPI" subtitle="Comparative quality, on-time delivery, reliability, and rejection benchmarks across the supplier base." />
      <Card>
        <div className="h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={vendors}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
              <XAxis dataKey="vendor_code" tick={{ fontSize: 10.5 }} />
              <YAxis domain={[50, 100]} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="quality_score" name="Quality" fill="#0B2545" />
              <Bar dataKey="on_time_delivery_rate" name="On-Time Delivery %" fill="#16805B" />
              <Bar dataKey="reliability_score" name="Reliability" fill="#E87522" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>
      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">Vendor</th>
                <th className="text-right px-3 py-2.5">Orders</th>
                <th className="text-right px-3 py-2.5">Quality</th>
                <th className="text-right px-3 py-2.5">OTD %</th>
                <th className="text-right px-3 py-2.5">Rejection %</th>
                <th className="text-right px-3 py-2.5">Avg Lead</th>
                <th className="text-left px-4 py-2.5">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {vendors.map((v) => (
                <tr key={v.id} className="hover:bg-[var(--card-subtle)]">
                  <td className="px-4 py-2.5 font-medium">{v.company_name}</td>
                  <td className="px-3 py-2.5 text-right font-mono-tech">{v.historical_orders}</td>
                  <td className="px-3 py-2.5 text-right font-mono-tech font-semibold">{v.quality_score.toFixed(1)}</td>
                  <td className="px-3 py-2.5 text-right font-mono-tech">{v.on_time_delivery_rate.toFixed(1)}%</td>
                  <td className={`px-3 py-2.5 text-right font-mono-tech ${v.rejection_rate > 3 ? "text-[#C33535] font-semibold" : ""}`}>{v.rejection_rate.toFixed(1)}%</td>
                  <td className="px-3 py-2.5 text-right font-mono-tech">{v.avg_lead_time_days}d</td>
                  <td className="px-4 py-2.5"><StatusBadge status={v.risk_rating} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
