const API_BASE = "/api";

export const ROLES = {
  Admin: {
    label: "Admin",
    userName: "Vikram Rao",
    initials: "VR",
    title: "Director of Analytics",
    canWrite: true,
    description: "Full access: overrides, notes, reports & exports",
  },
  Analyst: {
    label: "Analyst",
    userName: "A. Sundararajan",
    initials: "AS",
    title: "Lead Performance Analyst",
    canWrite: true,
    description: "Can annotate, override ratings & edit reports",
  },
  Coach: {
    label: "Coach",
    userName: "Stephen Fleming",
    initials: "SF",
    title: "Head Coach",
    canWrite: true,
    description: "Can add coach notes, override context & sign off",
  },
  Viewer: {
    label: "Viewer",
    userName: "Guest Scout",
    initials: "GS",
    title: "Read-Only Observer",
    canWrite: false,
    description: "Read-only access to dashboards & reports",
  },
};

async function request(path, options = {}) {
  const { role = "Analyst", headers = {}, ...rest } = options;
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      "X-User-Role": role,
      ...headers,
    },
    ...rest,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

export function buildQuery(params) {
  const sp = new URLSearchParams();
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") {
      sp.set(k, v);
    }
  });
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  getFilters: () => request("/filters"),
  getOverview: (filters) => request(`/overview${buildQuery(filters)}`),
  getMatches: (filters) => request(`/matches${buildQuery(filters)}`),
  getMatchReview: (matchId, params) => request(`/matches/${matchId}${buildQuery(params)}`),
  getDecisionDetail: (decisionId) => request(`/decisions/${decisionId}`),
  addCoachNote: (decisionId, payload, role) =>
    request(`/decisions/${decisionId}/notes`, {
      method: "POST",
      role,
      body: JSON.stringify(payload),
    }),
  overrideDecision: (decisionId, payload, role) =>
    request(`/decisions/${decisionId}/override`, {
      method: "POST",
      role,
      body: JSON.stringify(payload),
    }),
  resetOverride: (decisionId, role) =>
    request(`/decisions/${decisionId}/reset-override`, {
      method: "POST",
      role,
    }),
  getPostMatchReport: (matchId) => request(`/matches/${matchId}/report`),
  updatePostMatchReport: (matchId, payload, role) =>
    request(`/matches/${matchId}/report`, {
      method: "PUT",
      role,
      body: JSON.stringify(payload),
    }),
  getSeasonMemory: (filters) => request(`/memory${buildQuery(filters)}`),
  updateLearningAction: (actionId, status, role) =>
    request(`/learning-actions/${actionId}`, {
      method: "PATCH",
      role,
      body: JSON.stringify({ status }),
    }),
  search: (q) => request(`/search${buildQuery({ q })}`),
  csvExportUrl: (filters) => `${API_BASE}/export/decisions.csv${buildQuery(filters)}`,
  excelExportUrl: (filters) => `${API_BASE}/export/decisions.xlsx${buildQuery(filters)}`,
  pdfReportUrl: (matchId) => `${API_BASE}/matches/${matchId}/report/pdf`,
};
