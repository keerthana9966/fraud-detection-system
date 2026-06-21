// src/components/Sidebar.tsx
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard, AlertTriangle, Search, Users, BarChart3,
  MessageSquare, ShieldCheck, LogOut,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", icon: LayoutDashboard, label: "Live Dashboard" },
  { to: "/alerts", icon: AlertTriangle, label: "Fraud Alerts" },
  { to: "/investigate", icon: Search, label: "Investigation" },
  { to: "/analytics", icon: BarChart3, label: "Analytics" },
  { to: "/profiles", icon: Users, label: "User Profiles" },
  { to: "/assistant", icon: MessageSquare, label: "AI Assistant" },
];

export default function Sidebar() {
  const handleLogout = () => {
    localStorage.removeItem("access_token");
    window.location.href = "/login";
  };

  return (
    <aside className="w-60 shrink-0 h-screen sticky top-0 glass-card border-r flex flex-col">
      <div className="px-5 py-6 flex items-center gap-2 border-b border-surface-border">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
          <ShieldCheck size={18} className="text-white" />
        </div>
        <div>
          <div className="font-bold text-sm leading-tight">FraudShield</div>
          <div className="text-[10px] text-gray-400">AI Detection Engine</div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? "bg-indigo-500/15 text-indigo-300 border border-indigo-500/30"
                  : "text-gray-400 hover:text-white hover:bg-white/5"
              }`
            }
          >
            <Icon size={17} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-surface-border">
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium text-gray-400 hover:text-red-400 hover:bg-red-500/10 transition-colors"
        >
          <LogOut size={17} />
          Sign Out
        </button>
      </div>
    </aside>
  );
}
