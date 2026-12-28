"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, PageHeader, StatusBadge } from "@/components/ui/primitives";

interface CertRow {
  id: number;
  vendor_id: number;
  vendor_name: string;
  vendor_code: string;
  cert_name: string;
  cert_number: string;
  issuing_body: string;
  issue_date: string;
  expiry_date: string;
  status: string;
}

export default function CertificationsPage() {
  const { data: certs = [] } = useQuery<CertRow[]>({
    queryKey: ["certifications-all"],
    queryFn: async () => (await api.get("/api/vendors/certifications/all")).data,
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Vendor Certifications Register" code="RDSO-ISO" subtitle="Track RDSO, ISO 9001, IRIS, BIS, and AWS compliance certificates and expiry alerts." />
      <Card className="p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead className="bg-[var(--card-subtle)] border-b border-[var(--border)] text-[#476582]">
              <tr>
                <th className="text-left px-4 py-2.5">Supplier</th>
                <th className="text-left px-3 py-2.5">Certification</th>
                <th className="text-left px-3 py-2.5">Certificate #</th>
                <th className="text-left px-3 py-2.5">Issuing Body</th>
                <th className="text-left px-3 py-2.5">Expiry Date</th>
                <th className="text-left px-4 py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border)]">
              {certs.map((c) => (
                <tr key={c.id} className={c.status === "EXPIRED" ? "bg-red-50/40 dark:bg-red-950/20" : "hover:bg-[var(--card-subtle)]"}>
                  <td className="px-4 py-2.5 font-medium">
                    <Link href={`/vendors/${c.vendor_id}`} className="hover:underline text-[#0B2545] dark:text-sky-300">{c.vendor_name}</Link>
                  </td>
                  <td className="px-3 py-2.5 font-medium">{c.cert_name}</td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs">{c.cert_number}</td>
                  <td className="px-3 py-2.5 text-xs text-[#64748B]">{c.issuing_body}</td>
                  <td className="px-3 py-2.5 font-mono-tech text-xs">{c.expiry_date}</td>
                  <td className="px-4 py-2.5"><StatusBadge status={c.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
