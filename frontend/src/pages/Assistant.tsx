// src/pages/Assistant.tsx
import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, Sparkles } from "lucide-react";
import { getTransaction, getAlerts, getAnalytics } from "../services/api";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

const SUGGESTED_PROMPTS = [
  "Explain why transaction TXN-12345 was flagged",
  "Summarize today's suspicious activity",
  "Generate a fraud investigation report for the last 24 hours",
  "What are the top fraud patterns this week?",
];

export default function Assistant() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      content:
        "Hi! I'm your AI Fraud Investigation Assistant. I can explain why transactions were flagged, summarize suspicious activity, and generate investigation reports. How can I help?",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async (text?: string) => {
    const message = text ?? input;
    if (!message.trim()) return;

    setMessages((prev) => [...prev, { role: "user", content: message }]);
    setInput("");
    setLoading(true);

    try {
      const response = await processQuery(message);
      setMessages((prev) => [...prev, { role: "assistant", content: response }]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "I ran into an error processing that request. Please try again." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // Lightweight rule-based query router that pulls real data from the API.
  // In production, replace with a call to your LLM-backed assistant endpoint.
  const processQuery = async (query: string): Promise<string> => {
    const lower = query.toLowerCase();

    // Transaction explanation
    const txnMatch = query.match(/[A-Za-z0-9-]{6,}/g);
    if (lower.includes("why") && lower.includes("flagged") && txnMatch) {
      const candidateId = txnMatch[txnMatch.length - 1];
      try {
        const txn = await getTransaction(candidateId);
        const factors = txn.prediction?.risk_factors ?? [];
        if (factors.length === 0) {
          return `Transaction ${txn.external_id} has a risk score of ${txn.risk_score.toFixed(1)}/100 (${txn.risk_level}), but no major individual risk factors stood out — the score reflects a combination of minor signals.`;
        }
        const factorList = factors
          .slice(0, 4)
          .map((f: any) => `• ${f.factor.replaceAll("_", " ")} (impact: ${(f.weight * 100).toFixed(0)}%)`)
          .join("\n");
        return `Transaction ${txn.external_id} was classified as **${txn.risk_level}** with a risk score of ${txn.risk_score.toFixed(1)}/100.\n\nTop contributing factors:\n${factorList}\n\nModel confidence: ${((txn.prediction?.confidence ?? 0) * 100).toFixed(0)}%`;
      } catch {
        return `I couldn't find a transaction matching "${candidateId}". Double-check the transaction ID and try again.`;
      }
    }

    // Summarize suspicious activity
    if (lower.includes("summarize") || lower.includes("summary")) {
      const alerts = await getAlerts({ status: "open", limit: 20 });
      const analytics = await getAnalytics();
      if (alerts.length === 0) {
        return `Good news — there are currently no open fraud alerts. Overall fraud rate stands at ${analytics.fraud_rate}% across ${analytics.total_transactions} transactions.`;
      }
      const bySeverity = alerts.reduce((acc: any, a: any) => {
        acc[a.severity] = (acc[a.severity] || 0) + 1;
        return acc;
      }, {});
      return `**Suspicious Activity Summary**\n\n${alerts.length} open alerts:\n${Object.entries(bySeverity)
        .map(([sev, count]) => `• ${count} ${sev}`)
        .join("\n")}\n\nOverall fraud rate: ${analytics.fraud_rate}%\nTotal flagged amount: $${analytics.blocked_amount.toLocaleString()}\n\nMost recent alert: "${alerts[0].title}"`;
    }

    // Generate investigation report
    if (lower.includes("report") || lower.includes("generate")) {
      const analytics = await getAnalytics();
      const alerts = await getAlerts({ limit: 10 });
      return `**Fraud Investigation Report**\nGenerated: ${new Date().toLocaleString()}\n\n**Summary Statistics**\n• Total transactions: ${analytics.total_transactions}\n• Fraud detected: ${analytics.fraud_count} (${analytics.fraud_rate}%)\n• Suspicious: ${analytics.suspicious_count}\n• Blocked amount: $${analytics.blocked_amount.toLocaleString()}\n• Open alerts: ${analytics.alerts_open}\n\n**Recent Alerts**\n${alerts
        .slice(0, 5)
        .map((a: any) => `• [${a.severity.toUpperCase()}] ${a.title}`)
        .join("\n")}\n\n**Recommendation**\n${
        analytics.fraud_rate > 5
          ? "Fraud rate is elevated — consider tightening risk thresholds and reviewing high-risk merchants."
          : "Fraud rate is within normal range. Continue standard monitoring."
      }`;
    }

    // Fraud patterns
    if (lower.includes("pattern")) {
      const alerts = await getAlerts({ limit: 50 });
      const reasonCounts: Record<string, number> = {};
      alerts.forEach((a: any) => {
        (a.reasons ?? []).forEach((r: any) => {
          reasonCounts[r.factor] = (reasonCounts[r.factor] || 0) + 1;
        });
      });
      const top = Object.entries(reasonCounts)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5);
      if (top.length === 0) {
        return "Not enough alert data yet to identify recurring fraud patterns.";
      }
      return `**Top Fraud Patterns**\n\n${top
        .map(([factor, count], i) => `${i + 1}. ${factor.replaceAll("_", " ")} — seen in ${count} alerts`)
        .join("\n")}`;
    }

    return `I can help explain flagged transactions, summarize suspicious activity, generate investigation reports, or surface fraud patterns. Try asking something like:\n\n• "Explain why transaction <ID> was flagged"\n• "Summarize today's suspicious activity"\n• "Generate a fraud investigation report"`;
  };

  return (
    <div className="flex flex-col h-[calc(100vh-3rem)]">
      <div className="mb-4">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Sparkles size={22} className="text-indigo-400" />
          AI Fraud Investigation Assistant
        </h1>
        <p className="text-gray-500 text-sm mt-1">
          Ask about flagged transactions, suspicious patterns, or request reports
        </p>
      </div>

      <div className="glass-card rounded-2xl flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((msg, i) => (
            <div key={i} className={`flex gap-3 ${msg.role === "user" ? "flex-row-reverse" : ""}`}>
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
                  msg.role === "user" ? "bg-indigo-500/20 text-indigo-300" : "bg-white/10 text-gray-300"
                }`}
              >
                {msg.role === "user" ? <User size={15} /> : <Bot size={15} />}
              </div>
              <div
                className={`max-w-[75%] rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap leading-relaxed ${
                  msg.role === "user"
                    ? "bg-indigo-500/15 text-indigo-100 rounded-tr-sm"
                    : "bg-white/[0.04] text-gray-200 rounded-tl-sm"
                }`}
              >
                {msg.content}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center">
                <Bot size={15} className="text-gray-300" />
              </div>
              <div className="bg-white/[0.04] rounded-2xl rounded-tl-sm px-4 py-2.5 text-sm text-gray-400">
                Analyzing...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {messages.length === 1 && (
          <div className="px-5 pb-3 flex flex-wrap gap-2">
            {SUGGESTED_PROMPTS.map((p, i) => (
              <button
                key={i}
                onClick={() => handleSend(p)}
                className="text-xs px-3 py-1.5 rounded-full bg-white/5 hover:bg-white/10 text-gray-400 hover:text-gray-200 transition-colors"
              >
                {p}
              </button>
            ))}
          </div>
        )}

        <div className="p-4 border-t border-surface-border flex gap-3">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask about a transaction, alert, or fraud trend..."
            className="flex-1 bg-white/[0.03] border border-surface-border rounded-xl px-4 py-2.5 text-sm outline-none focus:border-indigo-500/50 transition-colors"
          />
          <button
            onClick={() => handleSend()}
            disabled={loading}
            className="px-4 py-2.5 rounded-xl bg-indigo-500 hover:bg-indigo-600 transition-colors disabled:opacity-50"
          >
            <Send size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}
