import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock,
  Globe,
  Layers,
  LogOut,
  Pause,
  Play,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Terminal,
  Trash2,
  Zap,
} from "lucide-react";
import { api, clearToken, getToken, setToken } from "./api";
import WorkflowModal from "./components/WorkflowModal";
import RunDrawer from "./components/RunDrawer";

function SuccessRing({ rate }) {
  const radius = 26;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.min(rate, 100) / 100) * circumference;

  return (
    <div className="relative flex items-center justify-center w-16 h-16">
      <svg className="w-16 h-16 -rotate-90">
        <circle
          cx="32"
          cy="32"
          r={radius}
          stroke="rgba(148,163,184,0.16)"
          strokeWidth="5"
          fill="none"
        />
        <circle
          cx="32"
          cy="32"
          r={radius}
          stroke="#10b981"
          strokeWidth="5"
          strokeLinecap="round"
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-all duration-700"
        />
      </svg>
      <span className="absolute text-xs font-bold text-white">
        {Math.round(rate)}%
      </span>
    </div>
  );
}

function StepChip({ step }) {
  const meta = {
    log: { icon: Terminal, cls: "bg-emerald-500/10 text-emerald-300 border-emerald-500/20" },
    delay: { icon: Clock, cls: "bg-amber-500/10 text-amber-300 border-amber-500/20" },
    http_request: { icon: Globe, cls: "bg-sky-500/10 text-sky-300 border-sky-500/20" },
  }[step.type] || {
    icon: Zap,
    cls: "bg-indigo-500/10 text-indigo-300 border-indigo-500/20",
  };
  const Icon = meta.icon;

  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md border text-[11px] font-medium ${meta.cls}`}
    >
      <Icon size={11} />
      {step.name || step.type}
    </span>
  );
}

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "register") {
        await api.register({ email, full_name: fullName, password });
      }
      const { data } = await api.login({ email, password });
      setToken(data.access_token);
      onAuthenticated();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-grid-surface flex items-center justify-center p-6">
      <div className="glass-panel w-full max-w-md rounded-2xl p-8 shadow-2xl border border-indigo-500/20">
        <div className="flex items-center gap-3 mb-2">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 shadow-lg shadow-indigo-500/30 text-white">
            <Zap size={22} />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white">
              FlowForge
            </h1>
            <p className="text-xs text-slate-400">
              Distributed Workflow Automation Engine
            </p>
          </div>
        </div>

        <p className="text-sm text-slate-400 mt-4 mb-6">
          {mode === "login"
            ? "Sign in to your control plane to monitor pipelines, cron jobs, and worker logs."
            : "Create your multi-tenant workspace to start orchestrating workflows."}
        </p>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">
                Full Name
              </label>
              <input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Aarav Sharma"
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#070a12] border border-slate-800 text-sm text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Email Address
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@flowforge.dev"
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#070a12] border border-slate-800 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">
              Password
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-3.5 py-2.5 rounded-xl bg-[#070a12] border border-slate-800 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <button
            disabled={loading}
            className="w-full py-2.5 rounded-xl font-semibold text-sm bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white shadow-lg shadow-indigo-500/25 transition disabled:opacity-50"
          >
            {loading
              ? "Authenticating..."
              : mode === "login"
                ? "Enter Command Center"
                : "Create Workspace"}
          </button>
        </form>

        <div className="mt-6 text-center text-xs text-slate-400">
          {mode === "login" ? "New to FlowForge?" : "Already have an account?"}
          <button
            type="button"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
            }}
            className="ml-1.5 font-semibold text-indigo-400 hover:text-indigo-300"
          >
            {mode === "login" ? "Create account" : "Sign in"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [authed, setAuthed] = useState(Boolean(getToken()));
  const [analytics, setAnalytics] = useState(null);
  const [workflows, setWorkflows] = useState([]);
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);
  const [quota, setQuota] = useState(null);
  const [showBuilder, setShowBuilder] = useState(false);
  const [activeDrawerWf, setActiveDrawerWf] = useState(null);

  function showToast(type, message) {
    setToast({ type, message });
    setTimeout(() => setToast(null), 4200);
  }

  async function loadDashboard() {
    setLoading(true);
    try {
      const [analyticsRes, workflowsRes] = await Promise.all([
        api.getAnalytics(),
        api.getWorkflows(),
      ]);
      setAnalytics(analyticsRes.data);
      setWorkflows(workflowsRes.data);
      if (activeDrawerWf) {
        const fresh = workflowsRes.data.find((w) => w.id === activeDrawerWf.id);
        if (fresh) setActiveDrawerWf(fresh);
      }
    } catch (err) {
      if (err.status === 401) {
        clearToken();
        setAuthed(false);
      } else {
        showToast("error", err.message);
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (authed) loadDashboard();
  }, [authed]);

  const filteredWorkflows = useMemo(() => {
    return workflows.filter((wf) => {
      const matchesStatus =
        filter === "all"
          ? true
          : filter === "scheduled"
            ? Boolean(wf.schedule_cron)
            : wf.status === filter;
      const matchesSearch = wf.name
        .toLowerCase()
        .includes(search.trim().toLowerCase());
      return matchesStatus && matchesSearch;
    });
  }, [workflows, filter, search]);

  async function handleCreateWorkflow(payload, activateNow) {
    const { data: created } = await api.createWorkflow(payload);
    if (activateNow) {
      await api.updateWorkflow(created.id, { status: "active" });
    }
    showToast("success", `Workflow "${created.name}" deployed!`);
    loadDashboard();
  }

  async function handleRun(wf) {
    try {
      const { data, headers } = await api.runWorkflow(wf.id);
      const remaining = headers.get("x-ratelimit-remaining");
      const limit = headers.get("x-ratelimit-limit");
      if (remaining !== null) setQuota({ remaining, limit });
      showToast(
        "success",
        `Dispatched run #${data.id.slice(0, 8)} for "${wf.name}"`
      );
      setTimeout(loadDashboard, 1200);
    } catch (err) {
      showToast("error", err.message);
    }
  }

  async function handleToggleStatus(wf) {
    const nextStatus = wf.status === "active" ? "paused" : "active";
    try {
      await api.updateWorkflow(wf.id, { status: nextStatus });
      showToast("success", `"${wf.name}" is now ${nextStatus}`);
      loadDashboard();
    } catch (err) {
      showToast("error", err.message);
    }
  }

  async function handleDelete(wf) {
    if (!window.confirm(`Delete workflow "${wf.name}" permanently?`)) return;
    try {
      await api.deleteWorkflow(wf.id);
      if (activeDrawerWf?.id === wf.id) setActiveDrawerWf(null);
      showToast("success", `Deleted "${wf.name}"`);
      loadDashboard();
    } catch (err) {
      showToast("error", err.message);
    }
  }

  function handleLogout() {
    clearToken();
    setAuthed(false);
    setAnalytics(null);
    setWorkflows([]);
  }

  if (!authed) {
    return <AuthScreen onAuthenticated={() => setAuthed(true)} />;
  }

  return (
    <div className="min-h-screen bg-grid-surface flex flex-col lg:flex-row">
      {/* Sidebar */}
      <aside className="lg:w-64 border-b lg:border-b-0 lg:border-r border-slate-800/80 bg-[#080b14]/90 backdrop-blur-xl p-5 flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-2.5 mb-8">
            <div className="p-2 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 text-white shadow-lg shadow-indigo-500/30">
              <Zap size={18} />
            </div>
            <div>
              <div className="font-bold text-white tracking-tight leading-none">
                FlowForge
              </div>
              <span className="text-[11px] text-slate-400">Engine v1.0</span>
            </div>
          </div>

          <nav className="space-y-1.5">
            {[
              { id: "all", label: "All Pipelines", count: workflows.length },
              {
                id: "active",
                label: "Active",
                count: workflows.filter((w) => w.status === "active").length,
              },
              {
                id: "scheduled",
                label: "Cron Scheduled",
                count: workflows.filter((w) => Boolean(w.schedule_cron)).length,
              },
              {
                id: "paused",
                label: "Paused / Draft",
                count: workflows.filter((w) => w.status !== "active").length,
              },
            ].map((item) => (
              <button
                key={item.id}
                onClick={() => setFilter(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm transition ${
                  filter === item.id
                    ? "bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 font-medium"
                    : "text-slate-400 hover:text-white hover:bg-slate-800/50 border border-transparent"
                }`}
              >
                <span className="flex items-center gap-2">
                  <Layers size={15} /> {item.label}
                </span>
                <span className="text-xs font-mono opacity-80">{item.count}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="mt-8 space-y-3">
          {quota && (
            <div className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs">
              <div className="flex items-center justify-between text-indigo-300 font-medium mb-1">
                <span className="flex items-center gap-1">
                  <ShieldCheck size={13} /> Redis Quota
                </span>
                <span className="font-mono">
                  {quota.remaining}/{quota.limit}
                </span>
              </div>
              <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-indigo-500 transition-all"
                  style={{ width: `${(quota.remaining / quota.limit) * 100}%` }}
                />
              </div>
            </div>
          )}

          <div className="p-3 rounded-xl bg-[#0d1220] border border-slate-800/80 flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs text-emerald-400">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
              API Connected
            </div>
            <button
              onClick={handleLogout}
              title="Logout"
              className="p-1.5 rounded-lg text-slate-400 hover:text-red-300 hover:bg-red-500/10 transition"
            >
              <LogOut size={15} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-6 lg:p-8 max-w-6xl w-full mx-auto">
        {/* Top Bar */}
        <header className="flex flex-wrap items-center justify-between gap-4 mb-7">
          <div>
            <h1 className="text-2xl font-bold text-white tracking-tight">
              Control Plane
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              FastAPI · Celery Workers · PostgreSQL 17 · Redis Rate Limiter
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={loadDashboard}
              disabled={loading}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium glass-panel text-slate-300 hover:text-white transition"
            >
              <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
              Sync
            </button>
            <button
              onClick={() => setShowBuilder(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white shadow-lg shadow-indigo-500/25 transition"
            >
              <Plus size={15} /> New Workflow
            </button>
          </div>
        </header>

        {/* Floating Toast */}
        {toast && (
          <div
            className={`mb-6 px-4 py-3 rounded-xl text-sm flex items-center justify-between border ${
              toast.type === "error"
                ? "bg-red-500/10 border-red-500/35 text-red-300"
                : "bg-emerald-500/10 border-emerald-500/35 text-emerald-300"
            }`}
          >
            <span>{toast.message}</span>
            <button onClick={() => setToast(null)} className="opacity-70 hover:opacity-100">
              ✕
            </button>
          </div>
        )}

        {/* KPI Cards */}
        {analytics && (
          <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 mb-8">
            <div className="glass-panel rounded-2xl p-5">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-3">
                <span>Total Pipelines</span>
                <Layers size={15} className="text-indigo-400" />
              </div>
              <div className="text-3xl font-bold text-white">
                {analytics.total_workflows}
              </div>
              <div className="text-xs text-slate-400 mt-2">
                <span className="text-emerald-400 font-medium">
                  {analytics.active_workflows} active
                </span>{" "}
                · {analytics.scheduled_workflows} cron
              </div>
            </div>

            <div className="glass-panel rounded-2xl p-5">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-3">
                <span>Total Executions</span>
                <Activity size={15} className="text-sky-400" />
              </div>
              <div className="text-3xl font-bold text-white">
                {analytics.total_runs}
              </div>
              <div className="text-xs text-slate-400 mt-2">
                <span className="text-emerald-400">{analytics.completed_runs} passed</span>{" "}
                · <span className="text-red-400">{analytics.failed_runs} failed</span>
              </div>
            </div>

            <div className="glass-panel rounded-2xl p-5 flex items-center justify-between">
              <div>
                <div className="text-xs text-slate-400 mb-2 flex items-center gap-1.5">
                  <CheckCircle2 size={14} className="text-emerald-400" /> Success Rate
                </div>
                <div className="text-2xl font-bold text-white">
                  {analytics.success_rate}%
                </div>
                <div className="text-xs text-slate-400 mt-1">
                  {analytics.in_progress_runs} in queue
                </div>
              </div>
              <SuccessRing rate={analytics.success_rate} />
            </div>

            <div className="glass-panel rounded-2xl p-5">
              <div className="flex items-center justify-between text-xs text-slate-400 mb-3">
                <span>Avg Latency</span>
                <Clock size={15} className="text-amber-400" />
              </div>
              <div className="text-3xl font-bold text-white">
                {analytics.avg_duration_seconds !== null
                  ? `${analytics.avg_duration_seconds}s`
                  : "—"}
              </div>
              <div className="text-xs text-slate-400 mt-2">
                SQL-aggregated duration
              </div>
            </div>
          </section>
        )}

        {/* Search Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
          <div className="relative flex-1 min-w-[220px] max-w-sm">
            <Search
              size={15}
              className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-500"
            />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter pipelines by name..."
              className="w-full pl-10 pr-4 py-2 rounded-xl bg-[#0c111e] border border-slate-800 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-indigo-500"
            />
          </div>
          <span className="text-xs font-mono text-slate-400">
            Showing {filteredWorkflows.length} of {workflows.length} pipelines
          </span>
        </div>

        {/* Visual Pipeline Cards */}
        {filteredWorkflows.length === 0 ? (
          <div className="glass-panel rounded-2xl p-12 text-center">
            <p className="text-slate-400 text-sm mb-4">
              No pipelines match this view.
            </p>
            <button
              onClick={() => setShowBuilder(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white"
            >
              <Plus size={14} /> Build Your First Workflow
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {filteredWorkflows.map((wf) => (
              <div
                key={wf.id}
                className="glass-panel glass-card-hover rounded-2xl p-5 flex flex-col justify-between gap-4"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="font-semibold text-white text-base leading-snug">
                        {wf.name}
                      </h3>
                      <p className="text-xs text-slate-400 mt-0.5">
                        {wf.description || `ID: ${wf.id.slice(0, 12)}...`}
                      </p>
                    </div>

                    <span
                      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold capitalize border ${
                        wf.status === "active"
                          ? "bg-emerald-500/10 text-emerald-300 border-emerald-500/30"
                          : wf.status === "paused"
                            ? "bg-amber-500/10 text-amber-300 border-amber-500/30"
                            : "bg-slate-500/10 text-slate-300 border-slate-500/30"
                      }`}
                    >
                      {wf.status === "active" && (
                        <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      )}
                      {wf.status}
                    </span>
                  </div>

                  {/* Visual Step Chain */}
                  <div className="flex flex-wrap items-center gap-1.5 mt-4">
                    {(wf.steps || []).length === 0 ? (
                      <span className="text-xs text-slate-500 italic">
                        No steps configured
                      </span>
                    ) : (
                      wf.steps.map((step, i) => (
                        <div key={i} className="flex items-center gap-1.5">
                          <StepChip step={step} />
                          {i < wf.steps.length - 1 && (
                            <ArrowRight size={12} className="text-slate-600" />
                          )}
                        </div>
                      ))
                    )}
                  </div>

                  {/* Metadata Strip */}
                  <div className="flex flex-wrap items-center gap-3 mt-4 pt-3 border-t border-slate-800/80 text-[11px] font-mono text-slate-400">
                    <span>
                      Cron:{" "}
                      <strong className="text-indigo-300">
                        {wf.schedule_cron || "manual/webhook"}
                      </strong>
                    </span>
                    <span>·</span>
                    <span>Retries: {wf.max_retries}</span>
                    {wf.next_run_at && (
                      <>
                        <span>·</span>
                        <span className="text-emerald-300">
                          Next: {new Date(wf.next_run_at).toLocaleTimeString()}
                        </span>
                      </>
                    )}
                  </div>
                </div>

                {/* Card Actions */}
                <div className="flex items-center justify-between gap-2 pt-1">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleRun(wf)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white transition"
                    >
                      <Play size={13} /> Run
                    </button>
                    <button
                      onClick={() => setActiveDrawerWf(wf)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800/80 hover:bg-slate-700/80 text-slate-200 transition"
                    >
                      <Terminal size={13} /> Logs & Webhook
                    </button>
                  </div>

                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => handleToggleStatus(wf)}
                      title={wf.status === "active" ? "Pause" : "Activate"}
                      className="p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                    >
                      {wf.status === "active" ? (
                        <Pause size={14} />
                      ) : (
                        <Zap size={14} />
                      )}
                    </button>
                    <button
                      onClick={() => handleDelete(wf)}
                      title="Delete"
                      className="p-2 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>

      {/* Modals & Drawers */}
      {showBuilder && (
        <WorkflowModal
          onClose={() => setShowBuilder(false)}
          onCreate={handleCreateWorkflow}
        />
      )}

      {activeDrawerWf && (
        <RunDrawer
          workflow={activeDrawerWf}
          onClose={() => setActiveDrawerWf(null)}
          onRunNow={handleRun}
          onWorkflowUpdated={(updated) => {
            setActiveDrawerWf(updated);
            setWorkflows((prev) =>
              prev.map((w) => (w.id === updated.id ? updated : w))
            );
          }}
          onNotify={showToast}
        />
      )}
    </div>
  );
}