"use client";

import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, CheckCircle2, RotateCcw, Save, Send, Sliders, XCircle } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import type { RFQItem, RankingRow } from "@/lib/types";
import { Button, Card, PageHeader, Select, Skeleton, StatusBadge } from "@/components/ui/primitives";

interface RankingResp {
  rfq_id: number;
  rfq_number: string;
  title: string;
  weights: {
    cost_weight: number;
    delivery_weight: number;
    quality_weight: number;
    reliability_weight: number;
    policy_name: string;
  };
  rankings: RankingRow[];
}

export default function VendorRankingPage() {
  const qc = useQueryClient();
  const [rfqId, setRfqId] = useState<number | null>(null);
  const [weights, setWeights] = useState({ cost: 40, delivery: 25, quality: 20, reliability: 15 });
  const [simRows, setSimRows] = useState<RankingRow[] | null>(null);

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

  const { data, isLoading } = useQuery<RankingResp>({
    queryKey: ["rankings", rfqId],
    queryFn: async () => (await api.get(`/api/evaluations/rfq/${rfqId}/rankings`)).data,
    enabled: Boolean(rfqId),
  });

  useEffect(() => {
    if (data?.weights) {
      setWeights({
        cost: data.weights.cost_weight,
        delivery: data.weights.delivery_weight,
        quality: data.weights.quality_weight,
        reliability: data.weights.reliability_weight,
      });
      setSimRows(null);
    }
  }, [data]);

  const totalW = weights.cost + weights.delivery + weights.quality + weights.reliability;

  const simMut = useMutation({
    mutationFn: async (w: typeof weights) =>
      (await api.post(`/api/evaluations/rfq/${rfqId}/rankings/simulate`, {
        cost_weight: w.cost,
        delivery_weight: w.delivery,
        quality_weight: w.quality,
        reliability_weight: w.reliability,
        name: "What-If Simulation",
      })).data,
    onSuccess: (res) => setSimRows(res.rankings),
    onError: (e) => toast.error(getApiError(e)),
  });

  const saveCfgMut = useMutation({
    mutationFn: async () =>
      (await api.post(`/api/evaluations/rfq/${rfqId}/rankings/save-config`, {
        cost_weight: weights.cost,
        delivery_weight: weights.delivery,
        quality_weight: weights.quality,
        reliability_weight: weights.reliability,
        name: "Updated Manager Policy",
      })).data,
    onSuccess: () => {
      toast.success("Scoring policy saved & official rankings updated.");
      qc.invalidateQueries({ queryKey: ["rankings", rfqId] });
      setSimRows(null);
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const submitRecMut = useMutation({
    mutationFn: async () => (await api.post(`/api/evaluations/rfq/${rfqId}/submit-recommendation`)).data,
    onSuccess: () => {
      toast.success("Award recommendation routed to Approval Center.");
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  const displayRows = simRows || data?.rankings || [];
  const eligibleRows = displayRows.filter((r) => r.eligible);
  const topVendor = eligibleRows[0];

  function updateWeight(key: keyof typeof weights, val: number) {
    const next = { ...weights, [key]: val };
    setWeights(next);
    if (Math.abs(next.cost + next.delivery + next.quality + next.reliability - 100) < 0.01 && rfqId) {
      simMut.mutate(next);
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="Explainable Vendor Ranking & What-If Analysis"
        code="DECISION-AI"
        subtitle="Deterministic weighted scoring normalized strictly across technically eligible quotations. Zero LLM math."
        actions={
          <>
            <Select value={rfqId ?? ""} onChange={(e) => setRfqId(Number(e.target.value))}>
              {rfqs.filter((r) => r.quotations_received > 0).map((r) => (
                <option key={r.id} value={r.id}>{r.rfq_number} — {r.category}</option>
              ))}
            </Select>
            <Button variant="accent" onClick={() => submitRecMut.mutate()} disabled={!topVendor || submitRecMut.isPending}>
              <Send className="w-3.5 h-3.5" /> Submit for Approval
            </Button>
          </>
        }
      />

      {isLoading || !data ? (
        <Skeleton className="h-96 w-full" />
      ) : (
        <div className="grid lg:grid-cols-12 gap-4 items-start">
          {/* LEFT: Leaderboard + Explanation */}
          <div className="lg:col-span-8 space-y-4">
            {topVendor && (
              <div className="surface-card p-4 border-l-4 border-l-[#16805B] bg-emerald-50/35 dark:bg-emerald-950/20">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-[#16805B] flex items-center gap-1.5">
                      <Award className="w-4 h-4" /> Recommended Vendor (#1 Eligible) {simRows && "• What-If Preview"}
                    </div>
                    <h2 className="font-heading text-xl font-semibold text-[#0B2545] dark:text-white mt-0.5">
                      {topVendor.vendor_name}
                    </h2>
                    <p className="text-[12.5px] text-[#476582] dark:text-slate-300 mt-1">{topVendor.explanation}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <div className="font-mono-tech text-3xl font-bold text-[#16805B] leading-none">
                      {topVendor.final_score.toFixed(1)}
                    </div>
                    <div className="text-[10.5px] font-mono-tech text-[#64748B] mt-1">OUT OF 100</div>
                  </div>
                </div>
              </div>
            )}

            <div className="space-y-2.5">
              {displayRows.map((row) => (
                <div
                  key={row.quotation_id}
                  className={`surface-card p-4 ${
                    row.rank === 1
                      ? "border-[#16805B]"
                      : !row.eligible
                      ? "border-red-200 bg-red-50/30 dark:bg-red-950/15 opacity-90"
                      : ""
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <div
                        className={`w-9 h-9 rounded-[6px] flex items-center justify-center font-mono-tech font-bold text-sm shrink-0 ${
                          row.rank === 1
                            ? "bg-[#16805B] text-white"
                            : row.eligible
                            ? "bg-[#0B2545] text-white"
                            : "bg-[#C33535] text-white"
                        }`}
                      >
                        {row.rank ? `#${row.rank}` : "—"}
                      </div>
                      <div>
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="font-heading font-semibold text-[15px]">{row.vendor_name}</span>
                          <StatusBadge status={row.technical_status} />
                          <StatusBadge status={row.risk_rating} />
                          {row.score_delta !== undefined && row.score_delta !== 0 && (
                            <span className={`text-[11px] font-mono-tech font-semibold ${row.score_delta > 0 ? "text-[#16805B]" : "text-[#C33535]"}`}>
                              {row.score_delta > 0 ? "+" : ""}{row.score_delta.toFixed(2)} pts
                            </span>
                          )}
                        </div>
                        <div className="text-[11.5px] text-[#64748B] font-mono-tech mt-0.5">
                          {row.quotation_number} • Landed: {row.total_landed_cost_formatted} • Lead: {row.delivery_lead_time_days ?? "—"}d
                        </div>
                      </div>
                    </div>

                    <div className="text-right shrink-0">
                      {row.eligible ? (
                        <div className="font-mono-tech text-2xl font-bold text-[#0B2545] dark:text-white leading-none">
                          {row.final_score.toFixed(2)}
                        </div>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#C33535]">
                          <XCircle className="w-3.5 h-3.5" /> Excluded
                        </span>
                      )}
                    </div>
                  </div>

                  {row.eligible ? (
                    <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-[11.5px]">
                      {[
                        { label: "Cost", val: row.cost_score, color: "bg-[#0B2545]" },
                        { label: "Delivery", val: row.delivery_score, color: "bg-[#E87522]" },
                        { label: "Quality", val: row.quality_score, color: "bg-[#16805B]" },
                        { label: "Reliability", val: row.reliability_score, color: "bg-[#185A9D]" },
                      ].map((m) => (
                        <div key={m.label}>
                          <div className="flex justify-between mb-1">
                            <span className="text-[#64748B]">{m.label}</span>
                            <span className="font-mono-tech font-semibold">{m.val.toFixed(1)}</span>
                          </div>
                          <div className="h-1.5 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                            <div className={`h-full ${m.color}`} style={{ width: `${Math.min(100, m.val)}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="mt-2 text-xs text-[#C33535] font-medium">{row.ineligible_reason}</div>
                  )}
                </div>
              ))}
            </div>

            {eligibleRows.length > 0 && (
              <Card>
                <h3 className="font-heading text-sm font-semibold mb-2">Eligible Vendor Score Comparison</h3>
                <div className="h-[220px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={eligibleRows}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                      <XAxis dataKey="vendor_code" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="cost_score" name="Cost" fill="#0B2545" />
                      <Bar dataKey="delivery_score" name="Delivery" fill="#E87522" />
                      <Bar dataKey="quality_score" name="Quality" fill="#16805B" />
                      <Bar dataKey="final_score" name="Final Score" fill="#185A9D" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            )}
          </div>

          {/* RIGHT: Interactive What-If Weight Sliders */}
          <Card className="lg:col-span-4 space-y-4 sticky top-[88px]">
            <div className="flex items-center justify-between">
              <h3 className="font-heading text-[15px] font-semibold flex items-center gap-2">
                <Sliders className="w-4 h-4 text-[#E87522]" /> What-If Weight Simulator
              </h3>
              <button
                type="button"
                onClick={() => {
                  const def = { cost: 40, delivery: 25, quality: 20, reliability: 15 };
                  setWeights(def);
                  setSimRows(null);
                }}
                className="text-[11px] text-[#185A9D] hover:underline flex items-center gap-1 cursor-pointer"
              >
                <RotateCcw className="w-3 h-3" /> Reset
              </button>
            </div>

            <div className="space-y-3.5 text-[12.5px]">
              {(
                [
                  { k: "cost", label: "Landed Cost Weight", color: "accent-[#0B2545]" },
                  { k: "delivery", label: "Delivery Lead Time Weight", color: "accent-[#E87522]" },
                  { k: "quality", label: "Quality Performance Weight", color: "accent-[#16805B]" },
                  { k: "reliability", label: "Supplier Reliability Weight", color: "accent-[#185A9D]" },
                ] as const
              ).map((s) => (
                <div key={s.k}>
                  <div className="flex justify-between mb-1">
                    <span className="font-medium">{s.label}</span>
                    <span className="font-mono-tech font-semibold">{weights[s.k]}%</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={80}
                    step={5}
                    value={weights[s.k]}
                    onChange={(e) => updateWeight(s.k, Number(e.target.value))}
                    className={`w-full cursor-pointer ${s.color}`}
                  />
                </div>
              ))}
            </div>

            <div
              className={`px-3 py-2 rounded-[6px] border text-xs font-mono-tech flex items-center justify-between ${
                Math.abs(totalW - 100) < 0.01
                  ? "border-emerald-200 bg-emerald-50 text-[#16805B]"
                  : "border-red-200 bg-red-50 text-[#C33535]"
              }`}
            >
              <span>Total Weight</span>
              <span className="font-bold flex items-center gap-1">
                {Math.abs(totalW - 100) < 0.01 && <CheckCircle2 className="w-3.5 h-3.5" />}
                {totalW}% {Math.abs(totalW - 100) >= 0.01 && "(Must = 100%)"}
              </span>
            </div>

            <Button
              variant="primary"
              className="w-full"
              disabled={Math.abs(totalW - 100) >= 0.01 || saveCfgMut.isPending}
              onClick={() => saveCfgMut.mutate()}
            >
              <Save className="w-3.5 h-3.5" /> Save Approved Policy
            </Button>

            <div className="pt-3 border-t border-[var(--border)] text-[11px] text-[#64748B] space-y-1">
              <div className="font-semibold text-[#14263B] dark:text-slate-200">Mathematical Basis:</div>
              <div className="font-mono-tech text-[10.5px]">Cost = (L1 Eligible / Vendor) × 100</div>
              <div className="font-mono-tech text-[10.5px]">Delivery = (Min Lead / Vendor) × 100</div>
              <div>Non-compliant vendors never affect L1 or lead-time baselines.</div>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
