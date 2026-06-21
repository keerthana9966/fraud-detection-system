// src/components/alerts/AlertsPanel.tsx
import { useEffect, useState } from "react";
import { AlertTriangle, Clock, CheckCircle2, XCircle } from "lucide-react";
import { FraudAlert } from "../../types";
import { getAlerts, updateAlert } from "../../services/api";
import { formatDistanceToNow } from "date-fns";
import RiskBadge from "../RiskBadge";

const STATUS_CONFIG: Record<string, { icon: any; color: string }> = {
  open: { icon: AlertTriangle, color: "text-red-400" },
  investigating: { icon: Clock, color: "text-amber-400" },
  resolved: { icon: CheckCircle2, color: "text-emerald-400" },
  false_positive: { icon: XCircle, color: "text-gray-400" },
};

export default function AlertsPanel({ compact = false }: { compact?: boolean }) {
  const [alerts, setAlerts] = useState<FraudAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("open");

  const load = async () => {
    setLoading(true);
    try {
      const data = await getAlerts({ status: filter === "all" ? undefined : filter, limit: compact ? 8 : 50 });
      setAlerts(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const interval = setInterval(load, 15000);
    return () => clearInterval(interval);
  }, [filter]);

  const handleStatusChange = async (id: string, status: string) => {
    await updateAlert(id, { status });
    load();
  };

  return (
    <div className="glass-card rounded-2xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold flex items-center gap-2">
          <AlertTriangle size={16} className="text-red-400" />
          Fraud Alerts
        </h3>
        {!compact && (
          <div className="flex gap-1">
            {["open", "investigating", "resolved", "all"].map((s) => (
              <button
                key={s}
                onClick={() => setFilter(s)}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium capitalize transition-colors ${
                  filter === s
                    ? "bg-indigo-500/20 text-indigo-300"
                    : "text-gray-500 hover:text-gray-300"
                }`}
              >
                {s.replace("_", " ")}
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-2 max-h-[480px] overflow-y-auto pr-1">
        {!loading && alerts.length === 0 && (
          <p className="text-sm text-gray-500 text-center py-8">No alerts found</p>
        )}
        {alerts.map((alert) => {
          const StatusIcon = STATUS_CONFIG[alert.status]?.icon ?? AlertTriangle;
          return (
            <div
              key={alert.id}
              className="p-3 rounded-xl bg-white/[0.02] border border-surface-border space-y-2"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-start gap-2">
                  <StatusIcon size={15} className={`mt-0.5 ${STATUS_CONFIG[alert.status]?.color}`} />
                  <div>
                    <p className="text-sm font-medium leading-tight">{alert.title}</p>
                    <p className="text-xs text-gray-500 mt-0.5">
                      {formatDistanceToNow(new Date(alert.created_at), { addSuffix: true })}
                    </p>
                  </div>
                </div>
                <RiskBadge level={alert.severity} />
              </div>

              {alert.reasons?.length > 0 && (
                <div className="flex flex-wrap gap-1 pl-6">
                  {alert.reasons.slice(0, 3).map((r, i) => (
                    <span
                      key={i}
                      className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 text-gray-400"
                    >
                      {r.factor}
                    </span>
                  ))}
                </div>
              )}

              {!compact && alert.status === "open" && (
                <div className="flex gap-2 pl-6 pt-1">
                  <button
                    onClick={() => handleStatusChange(alert.id, "investigating")}
                    className="text-xs px-2.5 py-1 rounded-lg bg-amber-500/10 text-amber-300 hover:bg-amber-500/20 transition-colors"
                  >
                    Investigate
                  </button>
                  <button
                    onClick={() => handleStatusChange(alert.id, "false_positive")}
                    className="text-xs px-2.5 py-1 rounded-lg bg-white/5 text-gray-400 hover:bg-white/10 transition-colors"
                  >
                    Mark False Positive
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
