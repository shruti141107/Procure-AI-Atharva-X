"use client";

import React from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check } from "lucide-react";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { Button, Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface NotifItem {
  id: number;
  title: string;
  message: string;
  severity: string;
  link: string;
  is_read: boolean;
  created_at: string;
}

export default function NotificationsPage() {
  const qc = useQueryClient();
  const { data: notes = [] } = useQuery<NotifItem[]>({
    queryKey: ["notifications"],
    queryFn: async () => (await api.get("/api/notifications")).data,
  });
  const readMut = useMutation({
    mutationFn: async (id: number) => api.post(`/api/notifications/${id}/read`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Notifications & System Alerts" code="ALERTS" subtitle="Real-time procurement compliance, approval, extraction, and certification alerts." />
      <div className="space-y-2.5">
        {notes.map((n) => (
          <Card key={n.id} className={`flex flex-wrap items-start justify-between gap-3 ${n.is_read ? "opacity-70" : "border-l-4 border-l-[#E87522]"}`}>
            <div className="flex gap-3">
              <Bell className="w-4 h-4 text-[#E87522] mt-0.5 shrink-0" />
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-[13.5px]">{n.title}</span>
                  <StatusBadge status={n.severity} />
                </div>
                <p className="text-xs text-[#476582] dark:text-slate-300 mt-0.5">{n.message}</p>
                <span className="text-[10.5px] font-mono-tech text-[#64748B]">{formatDateTime(n.created_at)}</span>
              </div>
            </div>
            <div className="flex gap-2">
              <Link href={n.link}><Button variant="secondary" size="sm">Open</Button></Link>
              {!n.is_read && <Button variant="ghost" size="sm" onClick={() => readMut.mutate(n.id)}><Check className="w-3.5 h-3.5" /> Read</Button>}
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
