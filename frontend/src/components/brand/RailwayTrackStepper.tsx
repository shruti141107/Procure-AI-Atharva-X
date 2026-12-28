import React from "react";
import { Check } from "lucide-react";
import { cn } from "@/lib/cn";

export const PROCUREMENT_STAGES = [
  { id: 1, label: "Material Requisition", short: "Requisition" },
  { id: 2, label: "RFQ Generation", short: "RFQ Draft" },
  { id: 3, label: "Quotation Collection", short: "Quotations" },
  { id: 4, label: "Technical Evaluation", short: "Tech Check" },
  { id: 5, label: "Commercial Evaluation", short: "Landed Cost" },
  { id: 6, label: "Vendor Ranking", short: "Ranking" },
  { id: 7, label: "Human Approval", short: "Approval" },
];

interface StepperProps {
  currentStage: number; // 1..7
  compact?: boolean;
  className?: string;
}

/**
 * Horizontal railway-track-inspired procurement lifecycle indicator.
 * Completed: Signal Green (#16805B)
 * Current: Signal Orange (#E87522)
 * Pending: Steel Grey
 */
export function RailwayTrackStepper({ currentStage, compact = false, className }: StepperProps) {
  return (
    <div className={cn("w-full overflow-x-auto", className)}>
      <div className={cn("flex items-start justify-between relative", compact ? "min-w-[520px] py-1" : "min-w-[680px] py-2")}>
        {/* Continuous dual railway track line */}
        <div className="absolute left-6 right-6 top-[19px] h-[5px] flex flex-col justify-between pointer-events-none">
          <div className="h-[1.5px] bg-[#CBD5E1] dark:bg-[#274468] w-full" />
          <div className="h-[1.5px] bg-[#CBD5E1] dark:bg-[#274468] w-full" />
        </div>
        {/* Green completed rail overlay */}
        <div
          className="absolute left-6 top-[19px] h-[5px] flex flex-col justify-between pointer-events-none transition-all duration-300"
          style={{ width: `calc(${Math.max(0, Math.min(currentStage - 1, 6)) / 6} * (100% - 48px))` }}
        >
          <div className="h-[1.5px] bg-[#16805B] w-full" />
          <div className="h-[1.5px] bg-[#16805B] w-full" />
        </div>

        {PROCUREMENT_STAGES.map((stage) => {
          const isCompleted = stage.id < currentStage;
          const isCurrent = stage.id === currentStage;
          return (
            <div key={stage.id} className="relative z-10 flex flex-col items-center flex-1 text-center px-1">
              <div
                className={cn(
                  "flex items-center justify-center rounded-full border-2 text-[11px] font-mono-tech font-semibold transition-all duration-200",
                  compact ? "w-7 h-7" : "w-8 h-8",
                  isCompleted && "bg-[#16805B] border-[#16805B] text-white",
                  isCurrent && "bg-[#E87522] border-[#E87522] text-white ring-4 ring-[#E87522]/20",
                  !isCompleted && !isCurrent && "bg-white dark:bg-[#0D2038] border-[#94A3B8] dark:border-[#395B82] text-[#64748B]"
                )}
              >
                {isCompleted ? <Check className="w-3.5 h-3.5 stroke-[2.6]" /> : stage.id}
              </div>
              <span
                className={cn(
                  "mt-2 font-medium leading-tight",
                  compact ? "text-[10px]" : "text-[11px]",
                  isCurrent ? "text-[#E87522] font-semibold" : isCompleted ? "text-[#16805B] dark:text-emerald-400" : "text-[#64748B]"
                )}
              >
                {compact ? stage.short : stage.label}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
