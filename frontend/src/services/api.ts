// src/services/api.ts
import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token on every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Redirect to login on 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

// ── Auth ──────────────────────────────────────────────────────
export const login = async (email: string, password: string) => {
  const { data } = await api.post("/auth/login", { email, password });
  return data;
};

export const getMe = async () => {
  const { data } = await api.get("/auth/me");
  return data;
};

// ── Transactions ──────────────────────────────────────────────
export const getTransactions = async (params?: {
  limit?: number;
  offset?: number;
  risk_level?: string;
  status?: string;
}) => {
  const { data } = await api.get("/transactions", { params });
  return data;
};

export const getTransaction = async (id: string) => {
  const { data } = await api.get(`/transactions/${id}`);
  return data;
};

export const submitTransaction = async (payload: object) => {
  const { data } = await api.post("/transactions", payload);
  return data;
};

// ── Predictions ───────────────────────────────────────────────
export const predict = async (payload: object) => {
  const { data } = await api.post("/predict", payload);
  return data;
};

// ── Alerts ───────────────────────────────────────────────────
export const getAlerts = async (params?: {
  status?: string;
  severity?: string;
  limit?: number;
}) => {
  const { data } = await api.get("/alerts", { params });
  return data;
};

export const updateAlert = async (
  id: string,
  update: { status: string; resolution_notes?: string }
) => {
  const { data } = await api.patch(`/alerts/${id}`, update);
  return data;
};

// ── Analytics ─────────────────────────────────────────────────
export const getAnalytics = async () => {
  const { data } = await api.get("/analytics");
  return data;
};

export const getTimeseries = async () => {
  const { data } = await api.get("/analytics/timeseries");
  return data;
};

export const getRiskDistribution = async () => {
  const { data } = await api.get("/analytics/risk-distribution");
  return data;
};

// ── Users ─────────────────────────────────────────────────────
export const getUserRiskProfile = async (customerId: string) => {
  const { data } = await api.get(`/users/${customerId}/risk-profile`);
  return data;
};

export default api;
