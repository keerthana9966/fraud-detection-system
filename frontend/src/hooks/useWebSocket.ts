// src/hooks/useWebSocket.ts
import { useEffect, useRef, useState, useCallback } from "react";
import { WSMessage, Transaction, FraudAlert } from "../types";

const WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000";

export function useTransactionFeed(maxItems = 50) {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [alerts, setAlerts] = useState<FraudAlert[]>([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout>>();

  const connect = useCallback(() => {
    const ws = new WebSocket(`${WS_URL}/ws/transactions`);
    wsRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => {
      setConnected(false);
      // Auto-reconnect after 3s
      reconnectTimer.current = setTimeout(connect, 3000);
    };
    ws.onerror = () => ws.close();

    ws.onmessage = (event) => {
      try {
        const msg: WSMessage = JSON.parse(event.data);
        if (msg.type === "transaction" && msg.data) {
          setTransactions((prev) => [msg.data, ...prev].slice(0, maxItems));
        } else if (msg.type === "alert" && msg.data) {
          setAlerts((prev) => [msg.data, ...prev].slice(0, maxItems));
        }
      } catch {
        // ignore malformed messages
      }
    };
  }, [maxItems]);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
    };
  }, [connect]);

  return { transactions, alerts, connected };
}
