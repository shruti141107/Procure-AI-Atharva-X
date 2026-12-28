import React from "react";

interface LogoProps {
  variant?: "light" | "dark";
  size?: "sm" | "md" | "lg";
  collapsed?: boolean;
}

/**
 * Original ProcureAI vector emblem combining:
 * - Parallel railway tracks (rail & sleeper base)
 * - Stylized freight wagon silhouette forming the bowl of a subtle "P"
 * - Precision document checkmark accent in signal orange
 */
export function ProcureAILogo({ variant = "light", size = "md", collapsed = false }: LogoProps) {
  const iconDim = size === "sm" ? 28 : size === "lg" ? 40 : 34;
  const textColor = variant === "light" ? "text-white" : "text-[#0B2545] dark:text-white";
  const subColor = variant === "light" ? "text-slate-300/80" : "text-[#64748B]";

  return (
    <div className="flex items-center gap-2.5 select-none">
      <svg
        width={iconDim}
        height={iconDim}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-label="ProcureAI Emblem"
        className="shrink-0"
      >
        <rect
          x="1"
          y="1"
          width="38"
          height="38"
          rx="7"
          fill={variant === "light" ? "#103B66" : "#0B2545"}
          stroke={variant === "light" ? "#1F5080" : "#103B66"}
          strokeWidth="1.5"
        />
        {/* Subtle vertical P-stem & freight wagon body silhouette */}
        <path
          d="M9 12.5H27.5C28.88 12.5 30 13.62 30 15V21C30 22.38 28.88 23.5 27.5 23.5H13.5V28H9V12.5Z"
          fill="#FFFFFF"
          fillOpacity="0.95"
        />
        {/* Freight wagon structural ribs */}
        <line x1="15.5" y1="14.5" x2="15.5" y2="21.5" stroke="#0B2545" strokeWidth="1.3" />
        <line x1="20" y1="14.5" x2="20" y2="21.5" stroke="#0B2545" strokeWidth="1.3" />
        {/* Document checkmark accent inside wagon nose */}
        <path
          d="M22.2 18.2L24.2 20.1L28.2 15.8"
          stroke="#E87522"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {/* Bogie wheels */}
        <circle cx="16.5" cy="26.2" r="2.1" fill="#0B2545" stroke="#FFFFFF" strokeWidth="1.2" />
        <circle cx="25.5" cy="26.2" r="2.1" fill="#0B2545" stroke="#FFFFFF" strokeWidth="1.2" />
        {/* Railway track rails */}
        <line x1="6.5" y1="30.2" x2="33.5" y2="30.2" stroke="#E87522" strokeWidth="1.8" strokeLinecap="round" />
        <line x1="6.5" y1="33" x2="33.5" y2="33" stroke="#94A3B8" strokeWidth="1" strokeDasharray="3 2.5" />
      </svg>
      {!collapsed && (
        <div className="flex flex-col leading-none">
          <div className={`font-heading font-semibold tracking-tight ${textColor} ${size === "lg" ? "text-xl" : "text-[16px]"}`}>
            Procure<span className="text-[#E87522]">AI</span>
          </div>
          <span className={`text-[9.5px] uppercase tracking-[0.12em] font-medium mt-1 ${subColor}`}>
            Rolling Stock ERP
          </span>
        </div>
      )}
    </div>
  );
}
