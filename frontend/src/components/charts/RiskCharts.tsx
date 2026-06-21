// src/components/charts/RiskCharts.tsx
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from "recharts";
import { TimeSeriesPoint } from "../../types";
import { format } from "date-fns";

const COLORS = { safe: "#10b981", suspicious: "#f59e0b", fraud: "#ef4444" };

export function TransactionVolumeChart({ data }: { data: TimeSeriesPoint[] }) {
  const chartData = data.map((d) => ({
    ...d,
    label: format(new Date(d.timestamp), "HH:mm"),
  }));

  return (
    <div className="glass-card rounded-2xl p-5">
      <h3 className="font-semibold mb-4">Transaction Volume (24h)</h3>
      <ResponsiveContainer width="100%" height={260}>
        <AreaChart data={chartData}>
          <defs>
            <linearGradient id="volGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="fraudGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#ef4444" stopOpacity={0.5} />
              <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#262b38" vertical={false} />
          <XAxis dataKey="label" stroke="#6b7280" fontSize={11} tickLine={false} />
          <YAxis stroke="#6b7280" fontSize={11} tickLine={false} axisLine={false} />
          <Tooltip
            contentStyle={{
              background: "#171a23",
              border: "1px solid #262b38",
              borderRadius: 8,
              fontSize: 12,
            }}
          />
          <Area type="monotone" dataKey="count" stroke="#6366f1" fill="url(#volGrad)" strokeWidth={2} name="Total" />
          <Area type="monotone" dataKey="fraud_count" stroke="#ef4444" fill="url(#fraudGrad)" strokeWidth={2} name="Fraud" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function RiskDistributionChart({ data }: { data: Record<string, number> }) {
  const chartData = [
    { name: "Safe", value: data.safe || 0, color: COLORS.safe },
    { name: "Suspicious", value: data.suspicious || 0, color: COLORS.suspicious },
    { name: "Fraud", value: data.fraud || 0, color: COLORS.fraud },
  ];

  return (
    <div className="glass-card rounded-2xl p-5">
      <h3 className="font-semibold mb-4">Risk Distribution</h3>
      <ResponsiveContainer width="100%" height={260}>
        <PieChart>
          <Pie
            data={chartData}
            dataKey="value"
            nameKey="name"
            innerRadius={60}
            outerRadius={90}
            paddingAngle={3}
          >
            {chartData.map((entry, i) => (
              <Cell key={i} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              background: "#171a23",
              border: "1px solid #262b38",
              borderRadius: 8,
              fontSize: 12,
            }}
          />
          <Legend
            iconType="circle"
            formatter={(value) => <span style={{ color: "#9ca3af", fontSize: 12 }}>{value}</span>}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
