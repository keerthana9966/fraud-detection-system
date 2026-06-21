// src/pages/Dashboard.tsx
import { useEffect, useState } from "react";
import { DollarSign, ShieldAlert, Activity, Ban } from "lucide-react";
import StatCard from "../components/StatCard";
import LiveFeed from "../components/dashboard/LiveFeed";
import AlertsPanel from "../components/alerts/AlertsPanel";
import { TransactionVolumeChart, RiskDistributionChart } from "../components/charts/RiskCharts";
import { getAnalytics, getTimeseries, getRiskDistribution } from "../services/api";
import { AnalyticsSummary, TimeSeriesPoint } from "../types";

export default function Dashboard() {
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [timeseries, setTimeseries] = useState<TimeSeriesPoint[]>([]);
  const [distribution, setDistribution] = useState<Record<string, number>>({});

  useEffect(() => {
    const load = () => {
      getAnalytics().then(setAnalytics).catch(() => {});
      getTimeseries().then(setTimeseries).catch(() => {});
      getRiskDistribution().then(setDistribution).catch(() => {});
    };
    load();
    const interval = setInterval(load, 20000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Fraud Detection Overview</h1>
        <p className="text-gray-500 text-sm mt-1">
          Real-time monitoring across all financial transactions
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Transactions"
          value={analytics?.total_transactions?.toLocaleString() ?? "—"}
          icon={Activity}
          accent="default"
        />
        <StatCard
          label="Fraud Detected"
          value={analytics?.fraud_count?.toLocaleString() ?? "—"}
          icon={ShieldAlert}
          accent="fraud"
          subtitle={analytics ? `${analytics.fraud_rate}% fraud rate` : undefined}
        />
        <StatCard
          label="Blocked Amount"
          value={analytics ? `$${analytics.blocked_amount.toLocaleString()}` : "—"}
          icon={Ban}
          accent="suspicious"
        />
        <StatCard
          label="Avg Risk Score"
          value={analytics ? analytics.avg_risk_score.toFixed(1) : "—"}
          icon={DollarSign}
          accent="safe"
          subtitle={analytics ? `${analytics.alerts_open} open alerts` : undefined}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <TransactionVolumeChart data={timeseries} />
        </div>
        <RiskDistributionChart data={distribution} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <LiveFeed />
        <AlertsPanel compact />
      </div>
    </div>
  );
}
