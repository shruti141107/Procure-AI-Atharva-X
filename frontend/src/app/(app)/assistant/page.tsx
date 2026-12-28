"use client";

import React, { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bot, Database, Send, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import { Button, Card, Input, PageHeader } from "@/components/ui/primitives";

interface Msg {
  role: "user" | "assistant";
  content: string;
  citations?: { source_type: string; source_id: string; title: string; relevance: number; excerpt: string }[];
  mode?: string;
}

const PROMPTS = [
  "Which vendor is best for steel plates?",
  "Which vendors have expired certifications?",
  "Why was Hooghly Rail rejected?",
  "Which quotations have missing information?",
  "Show all delayed suppliers",
  "Show pending approvals",
  "Explain the landed cost calculation",
];

export default function AssistantPage() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: "assistant",
      content:
        "Welcome to the ProcureAI Decision Assistant. I retrieve grounded evidence across live RFQs, quotations, technical compliance checks, vendor certifications, and risk indicators.",
    },
  ]);

  const queryMut = useMutation({
    mutationFn: async (question: string) => (await api.post("/api/assistant/query", { question })).data,
    onSuccess: (res) => {
      setMessages((m) => [
        ...m,
        { role: "assistant", content: res.answer, citations: res.citations, mode: res.retrieval_mode },
      ]);
    },
    onError: (e) => toast.error(getApiError(e)),
  });

  function send(q: string) {
    const trimmed = q.trim();
    if (!trimmed) return;
    setMessages((m) => [...m, { role: "user", content: trimmed }]);
    setInput("");
    queryMut.mutate(trimmed);
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="AI Procurement Assistant"
        code="RAG-PGV"
        subtitle="Contextual retrieval-augmented assistant grounded in verified ProcureAI database records with source citations."
        actions={
          <Button
            variant="secondary"
            size="sm"
            onClick={async () => {
              const res = await api.post("/api/assistant/reindex");
              toast.success(res.data.message);
            }}
          >
            <Database className="w-3.5 h-3.5" /> Reindex Knowledge Base
          </Button>
        }
      />

      <div className="grid lg:grid-cols-12 gap-4 items-start">
        <Card className="lg:col-span-8 flex flex-col h-[580px] p-0 overflow-hidden">
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {messages.map((m, idx) => (
              <div key={idx} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] rounded-[8px] px-4 py-3 text-[13px] leading-relaxed ${
                    m.role === "user"
                      ? "bg-[#0B2545] text-white"
                      : "bg-[#F3F6F9] dark:bg-[#102846] border border-[var(--border)] text-[#14263B] dark:text-slate-100"
                  }`}
                >
                  {m.role === "assistant" && (
                    <div className="flex items-center gap-1.5 text-[10.5px] font-mono-tech text-[#E87522] mb-1 uppercase">
                      <Bot className="w-3.5 h-3.5" /> ProcureAI Assistant {m.mode && `• ${m.mode}`}
                    </div>
                  )}
                  <div className="whitespace-pre-wrap">{m.content}</div>
                  {m.citations && m.citations.length > 0 && (
                    <div className="mt-2.5 pt-2 border-t border-[var(--border)] space-y-1">
                      <div className="text-[10px] uppercase font-semibold text-[#64748B]">Retrieved Evidence Citations</div>
                      <div className="flex flex-wrap gap-1.5">
                        {m.citations.slice(0, 4).map((c, ci) => (
                          <span key={ci} className="engineering-label text-[10px]">
                            {c.title} ({Math.round(c.relevance * 100)}%)
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
            {queryMut.isPending && (
              <div className="text-xs font-mono-tech text-[#64748B] flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-[#E87522] animate-pulse" /> Retrieving grounded evidence...
              </div>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
            className="p-3 border-t border-[var(--border)] bg-[var(--card)] flex gap-2"
          >
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about vendor rankings, expired RDSO certs, landed cost formulas..."
            />
            <Button type="submit" variant="accent" disabled={queryMut.isPending || !input.trim()}>
              <Send className="w-4 h-4" /> Ask
            </Button>
          </form>
        </Card>

        <Card className="lg:col-span-4 space-y-2.5">
          <h3 className="font-heading text-sm font-semibold">Suggested Executive Queries</h3>
          <div className="space-y-1.5">
            {PROMPTS.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => send(p)}
                className="w-full text-left px-3 py-2 rounded-[6px] border border-[var(--border)] text-[12px] hover:border-[#E87522] hover:bg-orange-50/40 dark:hover:bg-[#102846] transition-colors cursor-pointer"
              >
                {p}
              </button>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
