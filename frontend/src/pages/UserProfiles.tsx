// src/pages/UserProfiles.tsx
import { useState } from "react";
import { Search, User, MapPin, Activity, AlertTriangle } from "lucide-react";
import { getUserRiskProfile } from "../services/api";
import { UserRiskProfile } from "../types";

export default function UserProfiles() {
  const [query, setQuery] = useState("");
  const [profile, setProfile] = useState<UserRiskProfile | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await getUserRiskProfile(query.trim());
      setProfile(data);
    } catch {
      setError("Customer not found");
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">User Risk Profiles</h1>
        <p className="text-gray-500 text-sm mt-1">
          Behavioral analytics and spending patterns per customer
        </p>
      </div>

      <div className="glass-card rounded-2xl p-4 flex gap-3">
        <div className="flex-1 relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            placeholder="Enter customer ID..."
            className="w-full bg-white/[0.03] border border-surface-border rounded-xl pl-10 pr-4 py-2.5 text-sm outline-none focus:border-indigo-500/50 transition-colors"
          />
        </div>
        <button
          onClick={handleSearch}
          disabled={loading}
          className="px-5 py-2.5 rounded-xl bg-indigo-500 hover:bg-indigo-600 text-sm font-semibold transition-colors disabled:opacity-50"
        >
          {loading ? "Searching..." : "Search"}
        </button>
      </div>

      {error && (
        <div className="glass-card rounded-2xl p-4 text-red-400 text-sm">{error}</div>
      )}

      {profile && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="glass-card rounded-2xl p-5 lg:col-span-1 space-y-4">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-full bg-indigo-500/15 flex items-center justify-center">
                <User size={20} className="text-indigo-300" />
              </div>
              <div>
                <p className="font-semibold">{profile.customer_id}</p>
                {profile.is_flagged && (
                  <span className="text-xs text-red-400 flex items-center gap-1">
                    <AlertTriangle size={11} /> Flagged account
                  </span>
                )}
              </div>
            </div>
            <div className="space-y-2.5 text-sm pt-2 border-t border-surface-border">
              <Row label="Risk Score" value={`${(profile.risk_score * 100).toFixed(0)}/100`} />
              <Row label="Total Transactions" value={profile.total_transactions.toString()} />
              <Row label="Fraud Incidents" value={profile.fraud_count.toString()} />
              <Row
                label="Last Transaction"
                value={profile.last_transaction_at ? new Date(profile.last_transaction_at).toLocaleString() : "—"}
              />
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5 space-y-4">
            <h3 className="font-semibold flex items-center gap-2">
              <Activity size={16} className="text-indigo-400" />
              Spending Profile
            </h3>
            <div className="space-y-2.5 text-sm">
              <Row label="Avg Transaction" value={`$${profile.avg_amount.toFixed(2)}`} />
              <Row label="Max Transaction" value={`$${profile.max_amount.toFixed(2)}`} />
              <Row label="Velocity (1h)" value={profile.velocity_1h.toString()} />
              <Row label="Velocity (24h)" value={profile.velocity_24h.toString()} />
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5 space-y-4">
            <h3 className="font-semibold flex items-center gap-2">
              <MapPin size={16} className="text-indigo-400" />
              Typical Locations
            </h3>
            <div className="flex flex-wrap gap-2">
              {profile.typical_countries.length > 0 ? (
                profile.typical_countries.map((c, i) => (
                  <span key={i} className="text-xs px-2.5 py-1 rounded-full bg-white/5 text-gray-300">
                    {c}
                  </span>
                ))
              ) : (
                <p className="text-sm text-gray-500">No location history yet</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between">
      <span className="text-gray-500">{label}</span>
      <span className="font-mono text-xs">{value}</span>
    </div>
  );
}
