// src/pages/Investigation.tsx
import { useState } from "react";
import { Search, Brain, MapPin, CreditCard, User, AlertCircle } from "lucide-react";
import { getTransaction } from "../services/api";
import { TransactionDetail } from "../types";
import RiskBadge from "../components/RiskBadge";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from "recharts";

export default function Investigation() {
  const [query, setQuery] = useState("");
  const [txn, setTxn] = useState<TransactionDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await getTransaction(query.trim());
      setTxn(data);
    } catch {
      setError("Transaction not found");
      setTxn(null);
    } finally {
      setLoading(false);
    }
  };

  const shapData = txn?.prediction?.shap_values
    ? Object.entries(txn.prediction.shap_values)
        .map(([factor, value]) => ({ factor, value: Number(value) }))
        .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
        .slice(0, 8)
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Transaction Investigation</h1>
        <p className="text-gray-500 text-sm mt-1">
          Deep-dive into individual transactions with explainable AI
        </p>
      </div>

      <div className="glass-card rounded-2xl p-4 flex gap-3">
        <div className="flex-1 relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            placeholder="Enter transaction ID or external ID..."
            className="w-full bg-white/[0.03] border border-surface-border rounded-xl pl-10 pr-4 py-2.5 text-sm outline-none focus:border-indigo-500/50 transition-colors"
          />
        </div>
        <button
          onClick={handleSearch}
          disabled={loading}
          className="px-5 py-2.5 rounded-xl bg-indigo-500 hover:bg-indigo-600 text-sm font-semibold transition-colors disabled:opacity-50"
        >
          {loading ? "Searching..." : "Investigate"}
        </button>
      </div>

      {error && (
        <div className="glass-card rounded-2xl p-4 flex items-center gap-2 text-red-400 text-sm">
          <AlertCircle size={16} />
          {error}
        </div>
      )}

      {txn && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Transaction summary */}
          <div className="glass-card rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold flex items-center gap-2">
                <CreditCard size={16} className="text-indigo-400" />
                Transaction
              </h3>
              <RiskBadge level={txn.risk_level} score={txn.risk_score} />
            </div>
            <div className="space-y-2.5 text-sm">
              <Row label="ID" value={txn.external_id} mono />
              <Row label="Amount" value={`$${txn.amount.toFixed(2)} ${txn.currency}`} mono />
              <Row label="Status" value={txn.status} />
              <Row label="Location" value={`${txn.city ?? "—"}, ${txn.country ?? "—"}`} />
              <Row label="Created" value={new Date(txn.created_at).toLocaleString()} />
              {txn.prediction && (
                <Row label="Inference Time" value={`${txn.prediction.inference_time_ms.toFixed(1)}ms`} mono />
              )}
            </div>
          </div>

          {/* Customer & merchant */}
          <div className="glass-card rounded-2xl p-5 space-y-4">
            <h3 className="font-semibold flex items-center gap-2">
              <User size={16} className="text-indigo-400" />
              Customer & Merchant
            </h3>
            {txn.customer && (
              <div className="space-y-2.5 text-sm">
                <Row label="Customer ID" value={txn.customer.external_id} mono />
                <Row label="Email" value={txn.customer.email ?? "—"} />
                <Row label="Customer Risk" value={`${(txn.customer.risk_score * 100).toFixed(0)}/100`} />
                <Row label="Flagged" value={txn.customer.is_flagged ? "Yes ⚠️" : "No"} />
              </div>
            )}
            {txn.merchant && (
              <div className="pt-3 border-t border-surface-border space-y-2.5 text-sm">
                <Row label="Merchant" value={txn.merchant.name} />
                <Row label="Category" value={txn.merchant.category} />
                <Row label="Merchant Risk" value={`${(txn.merchant.risk_score * 100).toFixed(0)}/100`} />
              </div>
            )}
          </div>

          {/* Risk factors */}
          <div className="glass-card rounded-2xl p-5 space-y-3">
            <h3 className="font-semibold flex items-center gap-2">
              <Brain size={16} className="text-indigo-400" />
              Top Risk Factors
            </h3>
            <div className="space-y-2">
              {txn.prediction?.risk_factors?.map((f, i) => (
                <div key={i} className="flex items-center justify-between text-sm p-2 rounded-lg bg-white/[0.02]">
                  <span className="text-gray-300">{f.factor.replaceAll("_", " ")}</span>
                  <span className="font-mono text-xs text-gray-500">{(f.weight * 100).toFixed(0)}%</span>
                </div>
              ))}
              {(!txn.prediction?.risk_factors || txn.prediction.risk_factors.length === 0) && (
                <p className="text-sm text-gray-500">No significant risk factors detected</p>
              )}
            </div>
          </div>

          {/* SHAP explainability chart */}
          {shapData.length > 0 && (
            <div className="glass-card rounded-2xl p-5 lg:col-span-3">
              <h3 className="font-semibold mb-4 flex items-center gap-2">
                <Brain size={16} className="text-indigo-400" />
                SHAP Feature Contribution (Explainable AI)
              </h3>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={shapData} layout="vertical" margin={{ left: 40 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#262b38" horizontal={false} />
                  <XAxis type="number" stroke="#6b7280" fontSize={11} />
                  <YAxis
                    type="category"
                    dataKey="factor"
                    stroke="#6b7280"
                    fontSize={11}
                    width={160}
                    tickFormatter={(v) => v.replaceAll("_", " ")}
                  />
                  <Tooltip
                    contentStyle={{ background: "#171a23", border: "1px solid #262b38", borderRadius: 8, fontSize: 12 }}
                  />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                    {shapData.map((d, i) => (
                      <Cell key={i} fill={d.value > 0 ? "#ef4444" : "#10b981"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <p className="text-xs text-gray-500 mt-2">
                Red bars increase fraud risk, green bars decrease it. Magnitude reflects impact on the model's decision.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function Row({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-gray-500">{label}</span>
      <span className={mono ? "font-mono text-xs" : ""}>{value}</span>
    </div>
  );
}
