// src/components/StatCard.tsx
import { LucideIcon, TrendingUp, TrendingDown } from "lucide-react";
import clsx from "clsx";

interface StatCardProps {
  label: string;
  value: string | number;
  icon: LucideIcon;
  trend?: number;
  accent?: "default" | "fraud" | "suspicious" | "safe";
  subtitle?: string;
}

const ACCENT_STYLES = {
  default: "from-indigo-500/15 to-indigo-500/5 text-indigo-300",
  fraud: "from-red-500/15 to-red-500/5 text-red-300",
  suspicious: "from-amber-500/15 to-amber-500/5 text-amber-300",
  safe: "from-emerald-500/15 to-emerald-500/5 text-emerald-300",
};

export default function StatCard({
  label, value, icon: Icon, trend, accent = "default", subtitle,
}: StatCardProps) {
  return (
    <div className="glass-card rounded-2xl p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-gray-400 uppercase tracking-wide">
          {label}
        </span>
        <div
          className={clsx(
            "w-9 h-9 rounded-xl flex items-center justify-center bg-gradient-to-br",
            ACCENT_STYLES[accent]
          )}
        >
          <Icon size={16} />
        </div>
      </div>
      <div className="flex items-end justify-between">
        <span className="text-2xl font-bold font-mono">{value}</span>
        {trend !== undefined && (
          <span
            className={clsx(
              "flex items-center gap-1 text-xs font-semibold",
              trend >= 0 ? "text-emerald-400" : "text-red-400"
            )}
          >
            {trend >= 0 ? <TrendingUp size={13} /> : <TrendingDown size={13} />}
            {Math.abs(trend)}%
          </span>
        )}
      </div>
      {subtitle && <span className="text-xs text-gray-500">{subtitle}</span>}
    </div>
  );
}
