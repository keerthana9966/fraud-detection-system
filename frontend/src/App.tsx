// src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import Dashboard from "./pages/Dashboard";
import Alerts from "./pages/Alerts";
import Investigation from "./pages/Investigation";
import Analytics from "./pages/Analytics";
import UserProfiles from "./pages/UserProfiles";
import Assistant from "./pages/Assistant";
import Login from "./pages/Login";

function ProtectedLayout({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem("access_token");
  if (!token) return <Navigate to="/login" replace />;

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 p-6 max-w-[1600px]">{children}</main>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <ProtectedLayout>
              <Dashboard />
            </ProtectedLayout>
          }
        />
        <Route
          path="/alerts"
          element={
            <ProtectedLayout>
              <Alerts />
            </ProtectedLayout>
          }
        />
        <Route
          path="/investigate"
          element={
            <ProtectedLayout>
              <Investigation />
            </ProtectedLayout>
          }
        />
        <Route
          path="/analytics"
          element={
            <ProtectedLayout>
              <Analytics />
            </ProtectedLayout>
          }
        />
        <Route
          path="/profiles"
          element={
            <ProtectedLayout>
              <UserProfiles />
            </ProtectedLayout>
          }
        />
        <Route
          path="/assistant"
          element={
            <ProtectedLayout>
              <Assistant />
            </ProtectedLayout>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}
