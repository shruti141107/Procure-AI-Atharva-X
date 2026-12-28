import React from "react";
import { cn } from "@/lib/cn";

export function Button({
  children,
  variant = "primary",
  size = "md",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "accent" | "danger" | "ghost" | "success";
  size?: "sm" | "md" | "lg";
}) {
  const styles = {
    primary: "bg-[#0B2545] text-white hover:bg-[#103B66] border border-[#0B2545]",
    secondary: "bg-white dark:bg-[#0D2038] text-[#14263B] dark:text-slate-100 border border-[#DCE3EB] dark:border-[#1E3A5C] hover:bg-[#F3F6F9] dark:hover:bg-[#102846]",
    accent: "bg-[#E87522] text-white hover:bg-[#D46619] border border-[#E87522]",
    success: "bg-[#16805B] text-white hover:bg-[#126B4C] border border-[#16805B]",
    danger: "bg-[#C33535] text-white hover:bg-[#A92C2C] border border-[#C33535]",
    ghost: "bg-transparent text-[#476582] dark:text-slate-300 hover:bg-[#E8EEF4] dark:hover:bg-[#102846] border border-transparent",
  };
  const sizes = {
    sm: "h-8 px-3 text-xs gap-1.5",
    md: "h-9 px-3.5 text-[13px] gap-2",
    lg: "h-11 px-5 text-sm gap-2",
  };
  return (
    <button
      {...props}
      className={cn(
        "inline-flex items-center justify-center rounded-[6px] font-medium transition-colors duration-150 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer whitespace-nowrap",
        styles[variant],
        sizes[size],
        className
      )}
    >
      {children}
    </button>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const norm = (status || "").toUpperCase();
  let cls = "bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-200 dark:border-slate-600";
  let dot = "bg-slate-500";

  if (["COMPLIANT", "VERIFIED", "APPROVED", "VALID", "LOW", "CLOSED", "RECOMMENDATION READY", "ACTIVE", "SUCCESS", "IMPORTED"].includes(norm)) {
    cls = "bg-emerald-50 text-[#16805B] border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800";
    dot = "bg-[#16805B]";
  } else if (["NON_COMPLIANT", "CRITICAL", "REJECTED", "EXPIRED", "MISSING", "SUSPENDED", "HIGH", "CANCELLED", "ERROR"].includes(norm)) {
    cls = "bg-red-50 text-[#C33535] border-red-200 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800";
    dot = "bg-[#C33535]";
  } else if (["PENDING", "PENDING_REVIEW", "PENDING REVIEW", "PENDING_APPROVAL", "NEEDS_REVIEW", "NEEDS_ATTENTION", "REVIEW_REQUIRED", "MISSING_EVIDENCE", "MEDIUM", "EXPIRING_SOON", "WARNING", "CONDITIONAL", "DUPLICATE"].includes(norm)) {
    cls = "bg-amber-50 text-[#B45309] border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800";
    dot = "bg-[#D97706]";
  } else if (["PUBLISHED", "UNDER EVALUATION", "QUOTATION RECEIVED", "CORRECTED", "INFO", "QUOTED", "INVITED", "SUBMITTED", "RFQ_CREATED"].includes(norm)) {
    cls = "bg-blue-50 text-[#185A9D] border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800";
    dot = "bg-[#185A9D]";
  }

  return (
    <span className={cn("inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[4px] border text-[11px] font-medium whitespace-nowrap", cls)}>
      <span className={cn("w-1.5 h-1.5 rounded-full shrink-0", dot)} />
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function PageHeader({
  title,
  subtitle,
  code,
  actions,
}: {
  title: string;
  subtitle?: string;
  code?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="font-heading text-xl font-semibold text-[#14263B] dark:text-white tracking-tight">
            {title}
          </h1>
          {code && <span className="engineering-label">{code}</span>}
        </div>
        {subtitle && <p className="text-[13px] text-[#64748B] mt-0.5">{subtitle}</p>}
      </div>
      {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse bg-slate-200/80 dark:bg-slate-800 rounded-[6px]", className)} />;
}

export function Card({ children, className }: { children: React.ReactNode; className?: string }) {
  return <div className={cn("surface-card p-4", className)}>{children}</div>;
}

export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={cn(
        "h-9 w-full rounded-[6px] border border-[#DCE3EB] dark:border-[#1E3A5C] bg-white dark:bg-[#0D2038] px-3 text-[13px] text-[#14263B] dark:text-slate-100 placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#185A9D]/30 focus:border-[#185A9D]",
        className
      )}
    />
  );
}

export function Select({ className, children, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      {...props}
      className={cn(
        "h-9 rounded-[6px] border border-[#DCE3EB] dark:border-[#1E3A5C] bg-white dark:bg-[#0D2038] px-3 text-[13px] text-[#14263B] dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-[#185A9D]/30 focus:border-[#185A9D]",
        className
      )}
    >
      {children}
    </select>
  );
}
