"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { Card, PageHeader } from "@/components/ui/primitives";

interface RoleRow { role: string; label: string; permissions: string[] }

export default function AdminRolesPage() {
  const { data: roles = [] } = useQuery<RoleRow[]>({
    queryKey: ["admin-roles"],
    queryFn: async () => (await api.get("/api/admin/roles")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Role-Based Access Control Matrix" code="RBAC-7" subtitle="Server-side enforced permissions governing procurement, technical, finance, vendor, and audit personas." />
      <div className="grid md:grid-cols-2 gap-4">
        {roles.map((r) => (
          <Card key={r.role} className="space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 font-heading font-semibold text-[15px]">
                <ShieldCheck className="w-4 h-4 text-[#E87522]" /> {r.label}
              </div>
              <span className="font-mono-tech text-[11px] text-[#64748B]">{r.role}</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {r.permissions.map((p) => (
                <span key={p} className="engineering-label text-[10px]">{p}</span>
              ))}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
