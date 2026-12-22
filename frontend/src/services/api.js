const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export function resolveMediaUrl(pathOrUrl) {
  if (!pathOrUrl) return null;
  if (pathOrUrl.startsWith("http://") || pathOrUrl.startsWith("https://")) {
    return pathOrUrl;
  }
  return `${API_BASE}${pathOrUrl.startsWith("/") ? "" : "/"}${pathOrUrl}`;
}

async function handleResponse(res) {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      const txt = await res.text().catch(() => "");
      if (txt) message = txt;
    }
    const err = new Error(message);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export async function getHealth() {
  const res = await fetch(`${API_BASE}/api/health`);
  return handleResponse(res);
}

export async function getModels() {
  const res = await fetch(`${API_BASE}/api/models`);
  return handleResponse(res);
}

export async function getModelLabels(modelId, query = "", limit = 100) {
  const params = new URLSearchParams({ query, limit: String(limit) });
  const res = await fetch(`${API_BASE}/api/models/${encodeURIComponent(modelId)}/labels?${params}`);
  return handleResponse(res);
}

export async function analyzeImage({
  file,
  modelId,
  confidenceThreshold,
  enhance,
  colorCorrection,
  runOnEnhanced,
  classifySpecies,
}) {
  const form = new FormData();
  form.append("file", file);
  form.append("model_id", modelId);
  form.append("confidence_threshold", String(confidenceThreshold));
  form.append("enhance", String(Boolean(enhance)));
  form.append("color_correction", String(Boolean(colorCorrection)));
  form.append("run_on_enhanced", String(Boolean(runOnEnhanced)));
  form.append("classify_species", String(Boolean(classifySpecies)));

  const res = await fetch(`${API_BASE}/api/analyze/image`, {
    method: "POST",
    body: form,
  });
  return handleResponse(res);
}

export async function analyzeVideo({
  file,
  modelId,
  confidenceThreshold,
  sampleIntervalSec,
  maxDurationOverride,
}) {
  const form = new FormData();
  form.append("file", file);
  form.append("model_id", modelId);
  form.append("confidence_threshold", String(confidenceThreshold));
  form.append("sample_interval_sec", String(sampleIntervalSec));
  if (maxDurationOverride) {
    form.append("max_duration_override", String(maxDurationOverride));
  }

  const res = await fetch(`${API_BASE}/api/analyze/video`, {
    method: "POST",
    body: form,
  });
  return handleResponse(res);
}

export async function getVideoJob(jobId) {
  const res = await fetch(`${API_BASE}/api/jobs/${encodeURIComponent(jobId)}`);
  return handleResponse(res);
}

export async function cancelVideoJob(jobId) {
  const res = await fetch(`${API_BASE}/api/jobs/${encodeURIComponent(jobId)}/cancel`, {
    method: "POST",
  });
  return handleResponse(res);
}

export async function searchSpecies(query) {
  const params = new URLSearchParams({ q: query });
  const res = await fetch(`${API_BASE}/api/species/search?${params}`);
  return handleResponse(res);
}

export async function getSpeciesDetail(taxonId) {
  const res = await fetch(`${API_BASE}/api/species/${encodeURIComponent(taxonId)}`);
  return handleResponse(res);
}

export async function getDistribution(taxonId, filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== undefined && v !== null && String(v).trim() !== "") {
      params.set(k, String(v));
    }
  });
  const qs = params.toString();
  const res = await fetch(
    `${API_BASE}/api/distribution/${encodeURIComponent(taxonId)}${qs ? `?${qs}` : ""}`
  );
  return handleResponse(res);
}

export async function sendChatMessage(payload) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function listJournalEntries(filters = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== undefined && v !== null && String(v).trim() !== "" && v !== false) {
      params.set(k, String(v));
    }
  });
  const qs = params.toString();
  const res = await fetch(`${API_BASE}/api/journal${qs ? `?${qs}` : ""}`);
  return handleResponse(res);
}

export async function createJournalEntry(payload) {
  const res = await fetch(`${API_BASE}/api/journal`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function getJournalEntry(entryId) {
  const res = await fetch(`${API_BASE}/api/journal/${encodeURIComponent(entryId)}`);
  return handleResponse(res);
}

export async function updateJournalEntry(entryId, payload) {
  const res = await fetch(`${API_BASE}/api/journal/${encodeURIComponent(entryId)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse(res);
}

export async function deleteJournalEntry(entryId) {
  const res = await fetch(`${API_BASE}/api/journal/${encodeURIComponent(entryId)}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}

export function getJournalReportUrl(entryId) {
  return `${API_BASE}/api/journal/${encodeURIComponent(entryId)}/report`;
}

export function getJournalCsvUrl(entryId) {
  return `${API_BASE}/api/journal/${encodeURIComponent(entryId)}/csv`;
}
