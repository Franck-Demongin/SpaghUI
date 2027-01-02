// Shared HTTP helpers for nexAgent frontend modules (PRD-040).
// Centralises fetch/error handling; callers may keep thin local wrappers for
// endpoint-specific options.

export async function fetchJSON(path, options, { allowUnavailableProviders = false } = {}) {
  const response = await fetch(path, options);
  let data = {};
  try { data = await response.json(); } catch {}
  const providerPayload = allowUnavailableProviders && data && "providers" in data;
  if (!response.ok || (data && data.error && !providerPayload)) {
    throw new Error((data && data.error) || `HTTP ${response.status}`);
  }
  return data;
}

export function postJSON(path, body, options = {}) {
  return fetchJSON(path, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }, options);
}
