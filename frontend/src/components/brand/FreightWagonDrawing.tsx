import React from "react";

interface Props {
  className?: string;
  theme?: "light" | "dark";
}

/**
 * Detailed monochrome BOXNHL-inspired freight wagon engineering blueprint drawing
 * with railway track geometry and subtle signal-orange technical callout annotations.
 */
export function FreightWagonDrawing({ className = "", theme = "light" }: Props) {
  const stroke = theme === "dark" ? "#CBD5E1" : "#103B66";
  const faint = theme === "dark" ? "rgba(148,163,184,0.35)" : "rgba(16,59,102,0.22)";
  const labelColor = theme === "dark" ? "#94A3B8" : "#476582";
  const orange = "#E87522";

  return (
    <svg
      viewBox="0 0 540 132"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="BOXNHL Freight Wagon Technical Elevation"
    >
      {/* Engineering dimension baseline (top) */}
      <line x1="56" y1="14" x2="484" y2="14" stroke={faint} strokeWidth="1" />
      <line x1="56" y1="9" x2="56" y2="20" stroke={faint} strokeWidth="1" />
      <line x1="484" y1="9" x2="484" y2="20" stroke={faint} strokeWidth="1" />
      <text x="270" y="11" textAnchor="middle" fill={orange} fontSize="8" fontFamily="IBM Plex Mono, monospace" letterSpacing="0.06em">
        10,713 MM OVERALL LENGTH OVER CBC
      </text>

      {/* Main freight wagon ribbed steel body */}
      <rect x="64" y="28" width="412" height="58" stroke={stroke} strokeWidth="1.6" fill={faint} fillOpacity="0.16" />
      {/* Top coping bar */}
      <line x1="60" y1="28" x2="480" y2="28" stroke={stroke} strokeWidth="2.4" />
      {/* Bottom solebar / centre sill line */}
      <rect x="58" y="86" width="424" height="6" stroke={stroke} strokeWidth="1.3" fill={stroke} fillOpacity="0.08" />

      {/* Vertical structural stanchions / ribs */}
      {Array.from({ length: 13 }).map((_, i) => {
        const x = 84 + i * 31;
        return (
          <g key={i}>
            <line x1={x} y1="28" x2={x} y2="86" stroke={stroke} strokeWidth={i === 6 ? "1.6" : "1"} strokeOpacity="0.8" />
            <line x1={x + 2} y1="28" x2={x + 2} y2="86" stroke={faint} strokeWidth="0.8" />
          </g>
        );
      })}
      {/* Mid horizontal stiffener belt */}
      <line x1="64" y1="57" x2="476" y2="57" stroke={stroke} strokeWidth="1.1" strokeOpacity="0.7" />

      {/* Centre Buffer Couplers (CBC) left & right */}
      <path d="M58 84H42V92H58M42 82H34V94H42" stroke={orange} strokeWidth="1.4" />
      <path d="M482 84H498V92H482M498 82H506V94H498" stroke={orange} strokeWidth="1.4" />

      {/* Air brake cylinder & reservoir under frame */}
      <rect x="218" y="93" width="56" height="10" rx="2" stroke={stroke} strokeWidth="1.1" />
      <rect x="282" y="94" width="38" height="8" rx="1.5" stroke={orange} strokeWidth="1.1" />
      <line x1="168" y1="96" x2="218" y2="96" stroke={faint} strokeWidth="1" />
      <line x1="320" y1="96" x2="372" y2="96" stroke={faint} strokeWidth="1" />

      {/* Left CASNUB 22HS Bogie Assembly */}
      <g>
        <path d="M100 92H184L178 106H106L100 92Z" stroke={stroke} strokeWidth="1.3" fill={stroke} fillOpacity="0.06" />
        {/* Helical coil springs */}
        <rect x="136" y="94" width="12" height="11" stroke={orange} strokeWidth="1" strokeDasharray="2 1.5" />
        {/* Wheelsets */}
        <circle cx="116" cy="108" r="10.5" stroke={stroke} strokeWidth="1.6" />
        <circle cx="116" cy="108" r="6" stroke={faint} strokeWidth="1" />
        <circle cx="116" cy="108" r="2.2" fill={stroke} />
        <circle cx="168" cy="108" r="10.5" stroke={stroke} strokeWidth="1.6" />
        <circle cx="168" cy="108" r="6" stroke={faint} strokeWidth="1" />
        <circle cx="168" cy="108" r="2.2" fill={stroke} />
      </g>

      {/* Right CASNUB 22HS Bogie Assembly */}
      <g>
        <path d="M356 92H440L434 106H362L356 92Z" stroke={stroke} strokeWidth="1.3" fill={stroke} fillOpacity="0.06" />
        <rect x="392" y="94" width="12" height="11" stroke={orange} strokeWidth="1" strokeDasharray="2 1.5" />
        <circle cx="372" cy="108" r="10.5" stroke={stroke} strokeWidth="1.6" />
        <circle cx="372" cy="108" r="6" stroke={faint} strokeWidth="1" />
        <circle cx="372" cy="108" r="2.2" fill={stroke} />
        <circle cx="424" cy="108" r="10.5" stroke={stroke} strokeWidth="1.6" />
        <circle cx="424" cy="108" r="6" stroke={faint} strokeWidth="1" />
        <circle cx="424" cy="108" r="2.2" fill={stroke} />
      </g>

      {/* Railway track rail head & sleepers */}
      <line x1="10" y1="119" x2="530" y2="119" stroke={stroke} strokeWidth="2" />
      <line x1="10" y1="122" x2="530" y2="122" stroke={faint} strokeWidth="1" />
      {Array.from({ length: 26 }).map((_, i) => (
        <line key={i} x1={18 + i * 20} y1="122" x2={15 + i * 20} y2="128" stroke={faint} strokeWidth="2.5" />
      ))}

      {/* Technical callout annotations */}
      <circle cx="38" cy="88" r="2" fill={orange} />
      <line x1="38" y1="88" x2="22" y2="62" stroke={orange} strokeWidth="0.9" strokeDasharray="2 2" />
      <text x="6" y="56" fill={orange} fontSize="7" fontFamily="IBM Plex Mono, monospace">
        CBC-HT
      </text>

      <text x="270" y="130" textAnchor="middle" fill={labelColor} fontSize="7" fontFamily="IBM Plex Mono, monospace" letterSpacing="0.08em">
        REF: BOXNHL • CASNUB 22HS • 22.9T AXLE LOAD • BG 1676 MM
      </text>
    </svg>
  );
}
