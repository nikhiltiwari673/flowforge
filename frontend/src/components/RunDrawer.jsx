import { useEffect, useState } from "react";
import {
  Check,
  Copy,
  Eye,
  EyeOff,
  KeyRound,
  Play,
  RefreshCw,
  RotateCcw,
  Terminal,
  Webhook,
  X,
} from "lucide-react";
import { API_ROOT, api } from "../api";

const STATUS_STYLE = {
  completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  failed: "bg-red-500/15 text-red-300 border-red-500/30",
  running: "bg-sky-500/15 text-sky-300 border-sky-500/30",
  retrying: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  pending: "bg-slate-500/15 text-slate-300 border-slate-500/30",
};

export default function RunDrawer({
  workflow,
  onClose,
  onRunNow,
  onWorkflowUpdated,
  onNotify,
}) {
  const [tab, setTab] = useState("runs");
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showSecret, setShowSecret] = useState(false);
  const [copiedKey, setCopiedKey] = useState("");
  const [rotating, setRotating] = useState(false);

  async function fetchRuns() {
    try {
      const { data } = await api.getRuns(workflow.id);
      setRuns(data);
    } catch (err) {
      onNotify("error", err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchRuns();
    const timer = setInterval(fetchRuns, 3000);
    return () => clearInterval(timer);
  }, [workflow.id]);

  async function handleRetry(runId) {
    try {
      await api.retryRun(workflow.id, runId);
      onNotify("success", `Replayed failed run ${runId.slice(0, 8)}`);
      fetchRuns();
    } catch (err) {
      onNotify("error", err.message);
    }
  }

  async function handleRotateSecret() {
    setRotating(true);
    try {
      const { data } = await api.rotateWebhook(workflow.id);
      onWorkflowUpdated(data);
      onNotify("success", "Webhook secret rotated successfully");
    } catch (err) {
      onNotify("error", err.message);
    } finally {
      setRotating(false);
    }
  }

  function copyText(key, value) {
    navigator.clipboard.writeText(value);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(""), 1800);
  }

  const webhookUrl = `${API_ROOT}/api/v1/webhooks/${workflow.id}`;
  const curlCommand = `curl -X POST "${webhookUrl}" \\\n  -H "Content-Type: application/json" \\\n  -H "X-Webhook-Secret: ${workflow.webhook_token || "<SECRET>"}" \\\n  -d '{"source":"dashboard","event":"test"}'`;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/70 backdrop-blur-sm">
      <div className="glass-panel w-full max-w-2xl h-full flex flex-col border-l border-slate-800 shadow-2xl">
        {/* Drawer Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-[#0b0f1b]/95">
          <div>
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              {workflow.name}
              <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-slate-800 text-slate-300">
                {workflow.status}
              </span>
            </h3>
            <p className="text-xs font-mono text-slate-400 mt-0.5">
              ID: {workflow.id}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={async () => {
                await onRunNow(workflow);
                setTimeout(fetchRuns, 600);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white transition"
            >
              <Play size={13} /> Run Now
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Sub Tabs */}
        <div className="flex items-center justify-between px-6 border-b border-slate-800 bg-[#090d17]">
          <div className="flex gap-5">
            <button
              onClick={() => setTab("runs")}
              className={`py-3 text-xs font-semibold flex items-center gap-1.5 border-b-2 transition ${
                tab === "runs"
                  ? "border-indigo-500 text-white"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <Terminal size={14} /> Execution Logs ({runs.length})
            </button>
            <button
              onClick={() => setTab("webhook")}
              className={`py-3 text-xs font-semibold flex items-center gap-1.5 border-b-2 transition ${
                tab === "webhook"
                  ? "border-indigo-500 text-white"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <Webhook size={14} /> Webhook & cURL
            </button>
          </div>

          {tab === "runs" && (
            <button
              onClick={fetchRuns}
              className="text-[11px] text-slate-400 hover:text-indigo-300 flex items-center gap-1"
            >
              <RefreshCw size={12} /> Auto-polling 3s
            </button>
          )}
        </div>

        {/* Drawer Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {tab === "runs" ? (
            loading ? (
              <div className="text-center py-12 text-sm text-slate-400">
                Loading execution history...
              </div>
            ) : runs.length === 0 ? (
              <div className="text-center py-14 rounded-2xl border border-dashed border-slate-800 text-slate-400 text-sm">
                No runs recorded yet. Hit <strong>Run Now</strong> to watch live worker execution.
              </div>
            ) : (
              runs.map((run) => (
                <div
                  key={run.id}
                  className="rounded-xl bg-[#070a12] border border-slate-800/90 overflow-hidden"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 bg-[#0c111e] border-b border-slate-800/80">
                    <div className="flex items-center gap-2.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-semibold border capitalize ${
                          STATUS_STYLE[run.status] || STATUS_STYLE.pending
                        }`}
                      >
                        {run.status}
                      </span>
                      <span className="font-mono text-xs text-slate-300">
                        #{run.id.slice(0, 8)}
                      </span>
                      <span className="text-[11px] text-slate-500">
                        Attempt {run.attempt}
                      </span>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-[11px] text-slate-500">
                        {new Date(run.created_at).toLocaleString()}
                      </span>
                      {run.status === "failed" && (
                        <button
                          onClick={() => handleRetry(run.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-medium bg-amber-500/15 text-amber-300 border border-amber-500/30 hover:bg-amber-500/25 transition"
                        >
                          <RotateCcw size={12} /> Replay
                        </button>
                      )}
                    </div>
                  </div>

                  {run.trigger_payload && (
                    <div className="px-4 py-2 border-b border-slate-800/60 bg-indigo-500/5 text-[11px] font-mono text-indigo-300 overflow-x-auto">
                      Trigger: {JSON.stringify(run.trigger_payload)}
                    </div>
                  )}

                  <pre className="p-4 font-mono text-xs leading-relaxed text-slate-300 overflow-x-auto whitespace-pre-wrap">
                    {run.logs || "Waiting for Celery worker logs..."}
                  </pre>
                </div>
              ))
            )
          ) : (
            <div className="space-y-5">
              {workflow.status !== "active" && (
                <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs">
                  Note: Workflow status is currently <strong>{workflow.status}</strong>. Activate it first so incoming webhooks are accepted.
                </div>
              )}

              <div className="p-4 rounded-xl bg-[#070a12] border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">
                    Webhook POST Endpoint
                  </span>
                  <button
                    onClick={() => copyText("url", webhookUrl)}
                    className="inline-flex items-center gap-1 text-xs text-indigo-400 hover:text-indigo-300"
                  >
                    {copiedKey === "url" ? <Check size={13} /> : <Copy size={13} />}
                    {copiedKey === "url" ? "Copied" : "Copy"}
                  </button>
                </div>
                <div className="font-mono text-xs text-emerald-300 break-all bg-[#0c111e] p-2.5 rounded-lg border border-slate-800">
                  {webhookUrl}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-[#070a12] border border-slate-800 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400 flex items-center gap-1.5">
                    <KeyRound size={13} /> X-Webhook-Secret
                  </span>
                  <div className="flex items-center gap-3">
                    <button
                      onClick={() => setShowSecret((s) => !s)}
                      className="text-xs text-slate-400 hover:text-white flex items-center gap-1"
                    >
                      {showSecret ? <EyeOff size={13} /> : <Eye size={13} />}
                      {showSecret ? "Hide" : "Reveal"}
                    </button>
                    <button
                      onClick={() => copyText("secret", workflow.webhook_token || "")}
                      className="text-xs text-indigo-400 hover:text-indigo-300 flex items-center gap-1"
                    >
                      {copiedKey === "secret" ? <Check size={13} /> : <Copy size={13} />}
                      Copy
                    </button>
                    <button
                      onClick={handleRotateSecret}
                      disabled={rotating}
                      className="text-xs text-amber-400 hover:text-amber-300 flex items-center gap-1"
                    >
                      <RotateCcw size={13} />
                      {rotating ? "Rotating..." : "Rotate"}
                    </button>
                  </div>
                </div>
                <div className="font-mono text-xs text-slate-200 break-all bg-[#0c111e] p-2.5 rounded-lg border border-slate-800">
                  {showSecret
                    ? workflow.webhook_token
                    : "•".repeat(Math.min(workflow.webhook_token?.length || 32, 36))}
                </div>
              </div>

              <div className="p-4 rounded-xl bg-[#070a12] border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-slate-400">
                    Test via cURL
                  </span>
                  <button
                    onClick={() => copyText("curl", curlCommand)}
                    className="inline-flex items-center gap-1 text-xs text-indigo-400 hover:text-indigo-300"
                  >
                    {copiedKey === "curl" ? <Check size={13} /> : <Copy size={13} />}
                    {copiedKey === "curl" ? "Copied" : "Copy cURL"}
                  </button>
                </div>
                <pre className="font-mono text-xs text-sky-300 bg-[#0c111e] p-3.5 rounded-lg border border-slate-800 overflow-x-auto leading-relaxed">
                  {curlCommand}
                </pre>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}