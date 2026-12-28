import React from "react";

interface IconProps {
  className?: string;
}

export function BogieIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M3 9h18l-1.5 5h-15L3 9z" />
      <circle cx="7" cy="16" r="3" />
      <circle cx="17" cy="16" r="3" />
      <rect x="10.5" y="10.5" width="3" height="3.5" strokeDasharray="1.5 1" />
    </svg>
  );
}

export function SteelPlateIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <polygon points="12 4 21 8.5 12 13 3 8.5 12 4" />
      <polyline points="3 12.5 12 17 21 12.5" />
      <polyline points="3 16.5 12 21 21 16.5" />
    </svg>
  );
}

export function WheelsetIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <ellipse cx="6" cy="12" rx="2.5" ry="6.5" />
      <ellipse cx="18" cy="12" rx="2.5" ry="6.5" />
      <line x1="8.5" y1="12" x2="15.5" y2="12" />
      <line x1="2" y1="12" x2="3.5" y2="12" />
      <line x1="20.5" y1="12" x2="22" y2="12" />
    </svg>
  );
}

export function CouplerIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <rect x="2" y="9" width="7" height="6" rx="1" />
      <path d="M9 10h3l2 2-2 2H9" />
      <rect x="15" y="9" width="7" height="6" rx="1" />
      <line x1="12" y1="12" x2="15" y2="12" />
    </svg>
  );
}

export function BrakeSystemIcon({ className = "w-5 h-5" }: IconProps) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <circle cx="12" cy="12" r="7" />
      <circle cx="12" cy="12" r="2.5" />
      <path d="M6.5 6.5L4 4" />
      <path d="M17.5 17.5L20 20" />
      <path d="M17 7a7 7 0 0 1 0 10" strokeWidth="2.2" />
    </svg>
  );
}

export function CategoryRailwayIcon({ category, className = "w-4 h-4" }: { category: string; className?: string }) {
  const c = category.toLowerCase();
  if (c.includes("bogie")) return <BogieIcon className={className} />;
  if (c.includes("wheel") || c.includes("axle") || c.includes("bearing")) return <WheelsetIcon className={className} />;
  if (c.includes("coupler")) return <CouplerIcon className={className} />;
  if (c.includes("brake")) return <BrakeSystemIcon className={className} />;
  return <SteelPlateIcon className={className} />;
}
