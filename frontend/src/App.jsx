import { useState } from "react";
import { BrowserRouter, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import {
  LayoutDashboard, FileText, ListChecks, Network, ShieldAlert, ClipboardList, UserCheck, History,
  MessageSquareText, Settings as SettingsIcon, LogOut, Menu, X, ShieldCheck,
} from "lucide-react";
import { AuthProvider, useAuth } from "./lib/api.jsx";
import { Button, Field, Loading, ToastProvider } from "./components/ui.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Documents from "./pages/Documents.jsx";
import Obligations from "./pages/Obligations.jsx";
import Mapping from "./pages/Mapping.jsx";
import Gaps from "./pages/Gaps.jsx";
import Actions from "./pages/Actions.jsx";
import Review from "./pages/Review.jsx";
import Audit from "./pages/Audit.jsx";
import Assistant from "./pages/Assistant.jsx";
import Settings from "./pages/Settings.jsx";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, el: Dashboard },
  { to: "/updates", label: "Regulatory Updates", icon: FileText, el: Documents },
  { to: "/obligations", label: "Obligation Register", icon: ListChecks, el: Obligations },
  { to: "/mapping", label: "Policy Mapping", icon: Network, el: Mapping },
  { to: "/gaps", label: "Compliance Gaps", icon: ShieldAlert, el: Gaps },
  { to: "/actions", label: "Action Center", icon: ClipboardList, el: Actions },
  { to: "/review", label: "Officer Review", icon: UserCheck, el: Review },
  { to: "/audit", label: "Audit Trail", icon: History, el: Audit },
  { to: "/assistant", label: "Employee Policy Assistant", icon: MessageSquareText, el: Assistant },
  { to: "/settings", label: "Settings", icon: SettingsIcon, el: Settings },
];

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex h-8 w-8 items-center justify-center rounded-md bg-brand-600"><ShieldCheck className="h-5 w-5 text-white" /></div>
      <div className="leading-tight">
        <div className="text-[15px] font-semibold text-white">RegulaGuard</div>
        <div className="text-[11px] text-slate-400">Compliance Copilot</div>
      </div>
    </div>
  );
}

function Sidebar({ open, onClose }) {
  const { user, logout } = useAuth();
  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-navy-950/50 lg:hidden" onClick={onClose} />}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy-900 transition-transform lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-16 items-center justify-between px-5">
          <Logo />
          <button className="text-slate-400 lg:hidden" onClick={onClose} aria-label="Close menu"><X className="h-5 w-5" /></button>
        </div>
        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-2">
          {NAV.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"} onClick={onClose}
              className={({ isActive }) => `flex items-center gap-3 rounded-md px-3 py-2 text-sm ${isActive ? "bg-navy-700 font-medium text-white" : "text-slate-300 hover:bg-navy-800 hover:text-white"}`}>
              <Icon className="h-4 w-4 shrink-0" />{label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-navy-700 p-4">
          <div className="text-sm font-medium text-white">{user?.name}</div>
          <div className="text-xs text-slate-400">{user?.role}</div>
          <button onClick={logout} className="mt-3 flex items-center gap-2 text-xs text-slate-300 hover:text-white"><LogOut className="h-3.5 w-3.5" />Sign out</button>
        </div>
      </aside>
    </>
  );
}

function Shell() {
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  const current = NAV.find((n) => (n.to === "/" ? loc.pathname === "/" : loc.pathname.startsWith(n.to)));
  return (
    <div className="min-h-full">
      <Sidebar open={open} onClose={() => setOpen(false)} />
      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-slate-200 bg-white/95 px-4 backdrop-blur lg:hidden">
          <button onClick={() => setOpen(true)} aria-label="Open menu" className="text-slate-600"><Menu className="h-5 w-5" /></button>
          <span className="text-sm font-semibold">{current?.label || "RegulaGuard"}</span>
        </header>
        <main className="mx-auto max-w-[1400px] px-4 py-6 sm:px-6 lg:px-8">
          <Routes>
            {NAV.map(({ to, el: El }) => <Route key={to} path={to} element={<El />} />)}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}

const DEMO_ACCOUNTS = [
  { email: "officer@regulaguard.demo", role: "Compliance Officer – can approve, edit and reject findings" },
  { email: "analyst@regulaguard.demo", role: "Compliance Analyst – uploads documents and manages tasks" },
  { email: "admin@regulaguard.demo", role: "Administrator – full access" },
];

function Login() {
  const { login } = useAuth();
  const [email, setEmail] = useState("officer@regulaguard.demo");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError(null);
    try { await login(email, password); } catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return (
    <div className="flex min-h-full">
      <div className="hidden w-[44%] flex-col justify-between bg-navy-900 p-12 lg:flex">
        <Logo />
        <div className="max-w-md">
          <p className="text-2xl font-medium leading-snug text-white">From circular to closed control gap, with a reviewer’s signature on every step.</p>
          <p className="mt-4 text-sm leading-relaxed text-slate-400">Rule-based obligation extraction for RBI, SEBI, IRDAI and DPDP requirements, mapped to your policies and controls. No external AI services are used.</p>
        </div>
        <p className="text-xs text-slate-500">Hackathon demo build. Preloaded regulatory text is synthetic.</p>
      </div>
      <div className="flex flex-1 items-center justify-center p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <div className="lg:hidden"><div className="inline-block rounded-md bg-navy-900 p-3"><Logo /></div></div>
          <div>
            <h1 className="text-xl font-semibold text-slate-900">Sign in</h1>
            <p className="mt-1 text-sm text-slate-500">Use a demo account below. The password is shared with you separately.</p>
          </div>
          <Field label="Email">
            <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
          </Field>
          <Field label="Password">
            <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
          </Field>
          {error && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
          <Button type="submit" loading={busy} className="w-full">Sign in</Button>
          <div className="rounded-md border border-slate-200 bg-white p-3">
            <p className="mb-2 text-xs font-medium text-slate-600">Demo accounts</p>
            {DEMO_ACCOUNTS.map((a) => (
              <button type="button" key={a.email} onClick={() => setEmail(a.email)}
                className="block w-full rounded px-2 py-1.5 text-left hover:bg-slate-50">
                <span className="block text-sm text-slate-800">{a.email}</span>
                <span className="block text-xs text-slate-500">{a.role}</span>
              </button>
            ))}
          </div>
        </form>
      </div>
    </div>
  );
}

function Gate() {
  const { user, ready } = useAuth();
  if (!ready) return <Loading label="Starting RegulaGuard" />;
  return user ? <Shell /> : <Login />;
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Gate />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
