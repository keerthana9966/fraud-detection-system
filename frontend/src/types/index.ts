// src/types/index.ts

export type RiskLevel = "safe" | "suspicious" | "fraud";
export type TransactionStatus = "pending" | "completed" | "blocked" | "flagged";
export type AlertStatus = "open" | "investigating" | "resolved" | "false_positive";

export interface Transaction {
  id: string;
  external_id: string;
  amount: number;
  currency: string;
  status: TransactionStatus;
  risk_level: RiskLevel;
  risk_score: number;
  country?: string;
  created_at: string;
}

export interface TransactionDetail extends Transaction {
  ip_address?: string;
  city?: string;
  processed_at?: string;
  prediction?: {
    risk_factors: RiskFactor[];
    shap_values: Record<string, number>;
    confidence: number;
    model_version: string;
    inference_time_ms: number;
  };
  customer?: {
    id: string;
    external_id: string;
    email?: string;
    is_flagged: boolean;
    risk_score: number;
  };
  merchant?: {
    id: string;
    name: string;
    category: string;
    risk_score: number;
  };
}

export interface RiskFactor {
  factor: string;
  weight: number;
  direction?: "increases_risk" | "decreases_risk";
  value?: number;
}

export interface FraudAlert {
  id: string;
  transaction_id: string;
  alert_type: string;
  severity: RiskLevel;
  status: AlertStatus;
  title: string;
  description?: string;
  reasons: RiskFactor[];
  created_at: string;
  updated_at: string;
}

export interface AnalyticsSummary {
  total_transactions: number;
  fraud_count: number;
  suspicious_count: number;
  safe_count: number;
  fraud_rate: number;
  total_amount: number;
  blocked_amount: number;
  avg_risk_score: number;
  alerts_open: number;
  model_accuracy?: number;
}

export interface TimeSeriesPoint {
  timestamp: string;
  count: number;
  fraud_count: number;
  avg_risk_score: number;
}

export interface UserRiskProfile {
  customer_id: string;
  risk_score: number;
  is_flagged: boolean;
  total_transactions: number;
  fraud_count: number;
  avg_amount: number;
  max_amount: number;
  velocity_1h: number;
  velocity_24h: number;
  typical_countries: string[];
  last_transaction_at?: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: "analyst" | "admin" | "viewer";
}

export interface WSMessage {
  type: "transaction" | "alert" | "ping";
  data?: any;
}
