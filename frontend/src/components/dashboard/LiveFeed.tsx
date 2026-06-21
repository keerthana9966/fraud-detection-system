// src/components/dashboard/LiveFeed.tsx
import { useEffect, useState } from "react";
import { Radio, ArrowUpRight } from "lucide-react";
import RiskBadge from "../RiskBadge";
import { Transaction } from "../../types";
import { getTransactions } from "../../services/api";
import { formatDistanceToNow } from "date-fns";
import { useTransactionFeed } from "../../hooks/useWebSocket";

export default function LiveFeed() {
  const [initial, setInitial] = useState<Transaction[]>([]);
  const { transactions: liveTxns, connected } = useTransactionFeed(30);

  useEffect(() => {
    getTransactions({ limit: 15 }).then(setInitial).catch(() => {});
  }, []);

  // Merge live + initial, dedupe by id, most recent first
  const merged = [...liveTxns, ...initial]
    .filter((t, i, arr) => arr.findIndex((x) => x.id === t.id) === i)
    .slice(0, 20);

  return (
    <div className="glass-card rounded-2xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold flex items-center gap-2">
          <Radio size={16} className="text-indigo-400" />
          Live Transaction Feed
        </h3>
        <span
          className={`flex items-center gap-1.5 text-xs font-medium ${
            connected ? "text-emerald-400" : "text-gray-500"
          }`}
        >
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              connected ? "bg-emerald-400 animate-pulse" : "bg-gray-500"
            }`}
          />
          {connected ? "Live" : "Connecting..."}
        </span>
      </div>

      <div className="space-y-2 max-h-[480px] overflow-y-auto pr-1">
        {merged.length === 0 && (
          <p className="text-sm text-gray-500 text-center py-8">
            Waiting for transactions...
          </p>
        )}
        {merged.map((txn) => (
          <div
            key={txn.id}
            className="flex items-center justify-between p-3 rounded-xl bg-white/[0.02] border border-surface-border hover:border-indigo-500/30 transition-colors animate-slide-in"
          >
            <div className="flex items-center gap-3">
              <div className="flex flex-col">
                <span className="text-sm font-semibold font-mono">
                  ${typeof txn.amount === "number" ? txn.amount.toFixed(2) : txn.amount}
                </span>
                <span className="text-xs text-gray-500">
                  {txn.external_id?.slice(0, 16) || txn.id?.slice(0, 8)}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-xs text-gray-500">
                {txn.created_at
                  ? formatDistanceToNow(new Date(txn.created_at), { addSuffix: true })
                  : "just now"}
              </span>
              <RiskBadge level={txn.risk_level} score={txn.risk_score} />
              <ArrowUpRight size={14} className="text-gray-600" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
