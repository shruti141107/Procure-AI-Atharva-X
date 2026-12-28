"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api, getApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface AuditResp {
  logs: { id: number; user_email: string; user_role: string; action: string; entity_type: string; entity_id: string; details: Record<string, unknown>; ip_address: string; created_at: string }[];
  login_events: { id: number; email: string; success: boolean; reason: string; ip_address: string; created_at: string }[];
}

export default function AuditLogsPage() {
  const { data, error } = useQuery<AuditResp>({
    queryKey: ["audit-logs"],
    queryFn: async () => (await api.get("/api/admin/audit-logs")).data,
    retry: false,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Immutable Audit Logs & Sign-In History" code="AUD-LOG" subtitle="Chronological trail of procurement actions, extraction edits, technical exceptions, approvals, and authentication events." />
      {error ? (
        <Card className="text-sm text-[#C33535]">{getApiError(error, "Auditor or Super Admin role required.")}</Card>
      ) : (
        <>
          <Card className="p-0 overflow-hidden">
            <div className="px-4 py-3 border-b border-[var(--border)] font-heading text-sm font-semibold">Operational Audit Trail</div>
            <div className="overflow-x-auto">
              <table className="w-full text-[12px]">
                <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
                  <tr>
                    <th className="text-left px-4 py-2">Timestamp</th>
                    <th className="text-left px-3 py-2">Actor</th>
                    <th className="text-left px-3 py-2">Action</th>
                    <th className="text-left px-3 py-2">Entity</th>
                    <th className="text-left px-4 py-2">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)]">
                  {(data?.logs || []).map((l) => (
                    <tr key={l.id}>
                      <td className="px-4 py-2 font-mono-tech text-[11px] whitespace-nowrap">{formatDateTime(l.created_at)}</td>
                      <td className="px-3 py-2">{l.user_email} <span className="text-[10.5px] text-[#64748B]">({l.user_role})</span></td>
                      <td className="px-3 py-2 font-mono-tech font-semibold text-[#0B2545] dark:text-sky-300">{l.action}</td>
                      <td className="px-3 py-2 font-mono-tech text-xs">{l.entity_type}#{l.entity_id}</td>
                      <td className="px-4 py-2 font-mono-tech text-[10.5px] text-[#64748B] truncate max-w-[300px]">{JSON.stringify(l.details)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card className="p-0 overflow-hidden">
            <div className="px-4 py-3 border-b border-[var(--border)] font-heading text-sm font-semibold">Authentication Activity</div>
            <div className="divide-y divide-[var(--border)] text-xs">
              {(data?.login_events || []).map((e) => (
                <div key={e.id} className="px-4 py-2 flex items-center justify-between">
                  <div>
                    <span className="font-mono-tech font-semibold">{e.email}</span>
                    <span className="ml-2 text-[#64748B]">{e.reason} • {e.ip_address}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono-tech text-[11px] text-[#64748B]">{formatDateTime(e.created_at)}</span>
                    <StatusBadge status={e.success ? "SUCCESS" : "ERROR"} />
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
