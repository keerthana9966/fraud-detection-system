// src/pages/Analytics.tsx
import { useEffect, useState } from "react";
import { TransactionVolumeChart, RiskDistributionChart } from "../components/charts/RiskCharts";
import { getAnalytics, getTimeseries, getRiskDistribution } from "../services/api";
import { AnalyticsSummary, TimeSeriesPoint } from "../types";
import { Gauge, Target, Clock, TrendingUp } from "lucide-react";
import StatCard from "../components/StatCard";

export default function Analytics() {
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [timeseries, setTimeseries] = useState<TimeSeriesPoint[]>([]);
  const [distribution, setDistribution] = useState<Record<string, number>>({});

  useEffect(() => {
    getAnalytics().then(setAnalytics).catch(() => {});
    getTimeseries().then(setTimeseries).catch(() => {});
    getRiskDistribution().then(setDistribution).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Model & Risk Analytics</h1>
        <p className="text-gray-500 text-sm mt-1">
          Performance metrics for the fraud detection engine
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Fraud Rate"
          value={analytics ? `${analytics.fraud_rate}%` : "—"}
          icon={Gauge}
          accent="fraud"
        />
        <StatCard
          label="Total Volume"
          value={analytics ? `$${analytics.total_amount.toLocaleString()}` : "—"}
          icon={TrendingUp}
          accent="default"
        />
        <StatCard
          label="Avg Risk Score"
          value={analytics ? analytics.avg_risk_score.toFixed(1) : "—"}
          icon={Target}
          accent="suspicious"
        />
        <StatCard
          label="Open Alerts"
          value={analytics?.alerts_open ?? "—"}
          icon={Clock}
          accent="safe"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <TransactionVolumeChart data={timeseries} />
        </div>
        <RiskDistributionChart data={distribution} />
      </div>

      <div className="glass-card rounded-2xl p-5">
        <h3 className="font-semibold mb-4">Model Performance</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div className="p-4 rounded-xl bg-white/[0.02] border border-surface-border">
            <p className="text-gray-500 mb-1">Ensemble Model</p>
            <p className="font-mono text-lg font-bold">Isolation Forest + Autoencoder</p>
          </div>
          <div className="p-4 rounded-xl bg-white/[0.02] border border-surface-border">
            <p className="text-gray-500 mb-1">Explainability</p>
            <p className="font-mono text-lg font-bold">SHAP TreeExplainer</p>
          </div>
          <div className="p-4 rounded-xl bg-white/[0.02] border border-surface-border">
            <p className="text-gray-500 mb-1">Avg Inference Latency</p>
            <p className="font-mono text-lg font-bold">&lt; 50ms</p>
          </div>
        </div>
      </div>
    </div>
  );
}
