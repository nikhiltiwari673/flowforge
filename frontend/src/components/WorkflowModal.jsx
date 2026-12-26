import { useState } from "react";
import {
  Clock,
  Globe,
  Plus,
  Terminal,
  Trash2,
  X,
  Zap,
} from "lucide-react";

const CRON_PRESETS = [
  { label: "Manual Only", value: "" },
  { label: "Every 1 min", value: "* * * * *" },
  { label: "Every 5 min", value: "*/5 * * * *" },
  { label: "Hourly", value: "0 * * * *" },
  { label: "Daily 9 AM", value: "0 9 * * *" },
];

const DEFAULT_STEP = (type) => {
  if (type === "delay") {
    return { name: "Wait Step", type: "delay", config: { seconds: 2 } };
  }
  if (type === "http_request") {
    return {
      name: "HTTP Ping",
      type: "http_request",
      config: { method: "GET", url: "https://httpbin.org/get" },
    };
  }
  return {
    name: "Log Message",
    type: "log",
    config: { message: "Pipeline step executed" },
  };
};

export default function WorkflowModal({ onClose, onCreate }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [scheduleCron, setScheduleCron] = useState("");
  const [maxRetries, setMaxRetries] = useState(2);
  const [activateNow, setActivateNow] = useState(true);
  const [steps, setSteps] = useState([DEFAULT_STEP("log")]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  function addStep(type) {
    setSteps((prev) => [...prev, DEFAULT_STEP(type)]);
  }

  function removeStep(idx) {
    setSteps((prev) => prev.filter((_, i) => i !== idx));
  }

  function updateStep(idx, field, value) {
    setSteps((prev) =>
      prev.map((step, i) => (i === idx ? { ...step, [field]: value } : step))
    );
  }

  function updateStepConfig(idx, key, value) {
    setSteps((prev) =>
      prev.map((step, i) =>
        i === idx
          ? { ...step, config: { ...step.config, [key]: value } }
          : step
      )
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        name: name.trim(),
        description: description.trim() || null,
        max_retries: Number(maxRetries),
        schedule_cron: scheduleCron.trim() || null,
        steps: steps.map((s) => ({
          name: s.name.trim() || "Untitled Step",
          type: s.type,
          config:
            s.type === "delay"
              ? { seconds: Number(s.config.seconds || 1) }
              : s.config,
        })),
      };
      await onCreate(payload, activateNow);
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
      <div className="glass-panel w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl shadow-2xl border border-indigo-500/25">
        <div className="sticky top-0 z-10 flex items-center justify-between px-6 py-4 bg-[#0c101c]/95 backdrop-blur border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-indigo-500/15 text-indigo-400">
              <Zap size={18} />
            </div>
            <div>
              <h3 className="text-base font-semibold text-white">
                Create Workflow Pipeline
              </h3>
              <p className="text-xs text-slate-400">
                Chain async steps with cron schedules & backoff retries
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-5">
          {error && (
            <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">
                Workflow Name *
              </label>
              <input
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Order Sync Pipeline"
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#070a12] border border-slate-800 text-sm text-white focus:outline-none focus:border-indigo-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">
                Description
              </label>
              <input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Optional summary"
                className="w-full px-3.5 py-2.5 rounded-xl bg-[#070a12] border border-slate-800 text-sm text-white focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>

          {/* Schedule & Retries */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 rounded-xl bg-[#070a12]/80 border border-slate-800/80">
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">
                Cron Schedule (5-field UTC)
              </label>
              <input
                value={scheduleCron}
                onChange={(e) => setScheduleCron(e.target.value)}
                placeholder="Leave blank for manual/webhook"
                className="w-full px-3 py-2 rounded-lg bg-[#0d1220] border border-slate-800 font-mono text-xs text-indigo-300 focus:outline-none focus:border-indigo-500"
              />
              <div className="flex flex-wrap gap-1.5 mt-2">
                {CRON_PRESETS.map((p) => (
                  <button
                    key={p.label}
                    type="button"
                    onClick={() => setScheduleCron(p.value)}
                    className={`px-2 py-0.5 rounded-md text-[11px] border transition ${
                      scheduleCron === p.value
                        ? "bg-indigo-500/20 border-indigo-500/50 text-indigo-300"
                        : "bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-xs font-medium text-slate-400">
                    Max Backoff Retries
                  </label>
                  <span className="text-xs font-mono font-semibold text-indigo-400">
                    {maxRetries} attempts
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={5}
                  value={maxRetries}
                  onChange={(e) => setMaxRetries(Number(e.target.value))}
                  className="w-full accent-indigo-500 cursor-pointer"
                />
              </div>

              <label className="flex items-center gap-2.5 mt-3 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={activateNow}
                  onChange={(e) => setActivateNow(e.target.checked)}
                  className="w-4 h-4 rounded accent-indigo-500"
                />
                <span className="text-xs text-slate-300">
                  Activate immediately after creation
                </span>
              </label>
            </div>
          </div>

          {/* Pipeline Steps */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Execution Steps ({steps.length})
              </span>
              <div className="flex gap-1.5">
                <button
                  type="button"
                  onClick={() => addStep("log")}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-emerald-500/10 text-emerald-300 border border-emerald-500/25 hover:bg-emerald-500/20 transition"
                >
                  <Terminal size={12} /> + Log
                </button>
                <button
                  type="button"
                  onClick={() => addStep("delay")}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-amber-500/10 text-amber-300 border border-amber-500/25 hover:bg-amber-500/20 transition"
                >
                  <Clock size={12} /> + Delay
                </button>
                <button
                  type="button"
                  onClick={() => addStep("http_request")}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-sky-500/10 text-sky-300 border border-sky-500/25 hover:bg-sky-500/20 transition"
                >
                  <Globe size={12} /> + HTTP
                </button>
              </div>
            </div>

            <div className="space-y-3">
              {steps.map((step, idx) => (
                <div
                  key={idx}
                  className="p-3.5 rounded-xl bg-[#070a12] border border-slate-800 space-y-2.5"
                >
                  <div className="flex items-center gap-2">
                    <span className="flex items-center justify-center w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-300 text-xs font-mono font-bold">
                      {idx + 1}
                    </span>
                    <input
                      value={step.name}
                      onChange={(e) => updateStep(idx, "name", e.target.value)}
                      placeholder="Step name"
                      className="flex-1 px-2.5 py-1.5 rounded-lg bg-[#0d1220] border border-slate-800 text-xs text-white focus:outline-none focus:border-indigo-500"
                    />
                    <span className="px-2 py-1 rounded-md bg-slate-800/80 font-mono text-[11px] uppercase text-slate-300">
                      {step.type}
                    </span>
                    <button
                      type="button"
                      onClick={() => removeStep(idx)}
                      className="p-1.5 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>

                  {step.type === "log" && (
                    <input
                      value={step.config.message || ""}
                      onChange={(e) =>
                        updateStepConfig(idx, "message", e.target.value)
                      }
                      placeholder="Message to write to execution logs..."
                      className="w-full px-3 py-2 rounded-lg bg-[#0d1220] border border-slate-800 text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
                    />
                  )}

                  {step.type === "delay" && (
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-slate-400">Sleep for</span>
                      <input
                        type="number"
                        min={1}
                        max={30}
                        value={step.config.seconds ?? 1}
                        onChange={(e) =>
                          updateStepConfig(idx, "seconds", Number(e.target.value))
                        }
                        className="w-20 px-2.5 py-1.5 rounded-lg bg-[#0d1220] border border-slate-800 text-xs font-mono text-amber-300 focus:outline-none focus:border-indigo-500"
                      />
                      <span className="text-xs text-slate-400">seconds</span>
                    </div>
                  )}

                  {step.type === "http_request" && (
                    <div className="flex gap-2">
                      <select
                        value={step.config.method || "GET"}
                        onChange={(e) =>
                          updateStepConfig(idx, "method", e.target.value)
                        }
                        className="px-2.5 py-2 rounded-lg bg-[#0d1220] border border-slate-800 text-xs font-mono text-sky-300 focus:outline-none focus:border-indigo-500"
                      >
                        <option value="GET">GET</option>
                        <option value="POST">POST</option>
                        <option value="PUT">PUT</option>
                      </select>
                      <input
                        value={step.config.url || ""}
                        onChange={(e) =>
                          updateStepConfig(idx, "url", e.target.value)
                        }
                        placeholder="https://httpbin.org/get"
                        className="flex-1 px-3 py-2 rounded-lg bg-[#0d1220] border border-slate-800 text-xs font-mono text-slate-200 focus:outline-none focus:border-indigo-500"
                      />
                    </div>
                  )}
                </div>
              ))}

              {steps.length === 0 && (
                <div className="p-6 text-center rounded-xl border border-dashed border-slate-800 text-xs text-slate-500">
                  No steps added. Click + Log, + Delay, or + HTTP above.
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-800">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl text-sm text-slate-300 hover:bg-slate-800 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 px-5 py-2 rounded-xl text-sm font-semibold bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-500/25 transition disabled:opacity-50"
            >
              <Plus size={16} />
              {submitting ? "Deploying..." : "Create Workflow"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}