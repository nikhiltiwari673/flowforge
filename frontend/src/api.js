export const API_ROOT = "http://127.0.0.1:8000";
const API_BASE = `${API_ROOT}/api/v1`;

export function getToken() {
  return localStorage.getItem("flowforge_token");
}

export function setToken(token) {
  localStorage.setItem("flowforge_token", token);
}

export function clearToken() {
  localStorage.removeItem("flowforge_token");
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return { data: null, headers: res.headers };
  }

  const body = await res.json().catch(() => ({}));

  if (!res.ok) {
    const message =
      typeof body.detail === "string"
        ? body.detail
        : Array.isArray(body.detail)
          ? body.detail.map((e) => e.msg).join(", ")
          : `Request failed (${res.status})`;
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }

  return { data: body, headers: res.headers };
}

export const api = {
  register: (payload) =>
    request("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) =>
    request("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  getAnalytics: () => request("/analytics/summary"),
  getWorkflows: () => request("/workflows"),
  createWorkflow: (payload) =>
    request("/workflows", { method: "POST", body: JSON.stringify(payload) }),
  updateWorkflow: (id, payload) =>
    request(`/workflows/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteWorkflow: (id) => request(`/workflows/${id}`, { method: "DELETE" }),
  runWorkflow: (id) => request(`/workflows/${id}/run`, { method: "POST" }),
  getRuns: (id) => request(`/workflows/${id}/runs`),
  retryRun: (workflowId, runId) =>
    request(`/workflows/${workflowId}/runs/${runId}/retry`, { method: "POST" }),
  rotateWebhook: (id) =>
    request(`/workflows/${id}/webhook/rotate`, { method: "POST" }),
};