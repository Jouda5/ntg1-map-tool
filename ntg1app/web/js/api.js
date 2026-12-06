// Fetch wrapper: adds the token, turns error responses into ApiError.
export class ApiError extends Error {
  constructor(code, message, detail, vars, status) {
    super(message || code);
    this.code = code; this.detail = detail || ""; this.vars = vars || {}; this.status = status || 0;
  }
}

let token = "";

export function initToken() {
  const params = new URLSearchParams(location.search);
  const t = params.get("t");
  if (t) {
    token = t;
    try { sessionStorage.setItem("ntg1.token", t); } catch (e) { /* private mode */ }
    params.delete("t");
    const q = params.toString();
    history.replaceState(null, "", location.pathname + (q ? "?" + q : "") + location.hash);
  } else {
    try { token = sessionStorage.getItem("ntg1.token") || ""; } catch (e) { token = ""; }
  }
  return token;
}

export function withToken(url) {
  return url + (url.includes("?") ? "&" : "?") + "t=" + encodeURIComponent(token);
}

async function request(method, path, body) {
  let res;
  try {
    res = await fetch(path, {
      method,
      headers: { "X-NTG1-Token": token, ...(body !== undefined ? { "Content-Type": "application/json" } : {}) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
  } catch (e) {
    throw new ApiError("offline", String(e));
  }
  let data = null;
  try { data = await res.json(); } catch (e) { data = null; }
  if (!res.ok) {
    const err = (data && data.error) || {};
    throw new ApiError(err.code || "internal", err.message, err.detail, err.vars, res.status);
  }
  return data;
}

export const api = {
  get: (path) => request("GET", path),
  post: (path, body) => request("POST", path, body === undefined ? {} : body),
  put: (path, body) => request("PUT", path, body),
  beacon: (path) => {
    try {
      const blob = new Blob([JSON.stringify({})], { type: "application/json" });
      return navigator.sendBeacon(withToken(path), blob);
    } catch (e) { return false; }
  },
};
