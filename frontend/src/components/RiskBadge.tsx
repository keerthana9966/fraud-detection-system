// src/components/RiskBadge.tsx
import { ShieldCheck, ShieldAlert, ShieldX } from "lucide-react";
import { RiskLevel } from "../types";
import clsx from "clsx";

const CONFIG: Record<RiskLevel, { icon: any; label: string; className: string }> = {
  safe: { icon: ShieldCheck, label: "Safe", className: "risk-badge-safe" },
  suspicious: { icon: ShieldAlert, label: "Suspicious", className: "risk-badge-suspicious" },
  fraud: { icon: ShieldX, label: "Fraud", className: "risk-badge-fraud" },
};

export default function RiskBadge({ level, score }: { level: RiskLevel; score?: number }) {
  const { icon: Icon, label, className } = CONFIG[level] ?? CONFIG.safe;
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold",
        className
      )}
    >
      <Icon size={13} />
      {label}
      {score !== undefined && <span className="opacity-70 font-mono">{score.toFixed(0)}</span>}
    </span>
  );
}
