"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { api, getApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface UserRow {
  id: number;
  email: string;
  full_name: string;
  role: string;
  role_label: string;
  department: string;
  designation: string;
  plant_name: string;
  is_active: boolean;
  last_login_at: string | null;
}

export default function AdminUsersPage() {
  const { data: users = [], error } = useQuery<UserRow[]>({
    queryKey: ["admin-users"],
    queryFn: async () => (await api.get("/api/admin/users")).data,
    retry: false,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="User Management" code="IAM-USR" subtitle="Enterprise directory of ProcureAI employees and external vendor portal users." />
      {error ? (
        <Card className="text-sm text-[#C33535]">{getApiError(error, "Super Admin role required to manage users.")}</Card>
      ) : (
        <Card className="p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-[12.5px]">
              <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
                <tr>
                  <th className="text-left px-4 py-2.5">Name</th>
                  <th className="text-left px-3 py-2.5">Email</th>
                  <th className="text-left px-3 py-2.5">Role</th>
                  <th className="text-left px-3 py-2.5">Department / Plant</th>
                  <th className="text-left px-3 py-2.5">Last Login</th>
                  <th className="text-left px-4 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)]">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-[var(--card-subtle)]">
                    <td className="px-4 py-2.5 font-semibold">{u.full_name}</td>
                    <td className="px-3 py-2.5 font-mono-tech text-xs">{u.email}</td>
                    <td className="px-3 py-2.5"><span className="engineering-label">{u.role_label}</span></td>
                    <td className="px-3 py-2.5 text-xs">{u.department} • {u.plant_name}</td>
                    <td className="px-3 py-2.5 font-mono-tech text-xs text-[#64748B]">{formatDateTime(u.last_login_at)}</td>
                    <td className="px-4 py-2.5"><StatusBadge status={u.is_active ? "ACTIVE" : "SUSPENDED"} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
