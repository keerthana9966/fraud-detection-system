// src/pages/Alerts.tsx
import AlertsPanel from "../components/alerts/AlertsPanel";

export default function Alerts() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Fraud Alerts</h1>
        <p className="text-gray-500 text-sm mt-1">
          Review and triage flagged transactions
        </p>
      </div>
      <AlertsPanel />
    </div>
  );
}
