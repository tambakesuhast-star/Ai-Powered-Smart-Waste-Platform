const API_BASE = import.meta.env.VITE_API_BASE || "/api/v1";

export function getStoredTokens() {
  return {
    access: localStorage.getItem("ww_access_token"),
    refresh: localStorage.getItem("ww_refresh_token"),
  };
}

export function setStoredTokens(access: string | null, refresh?: string | null) {
  if (access) localStorage.setItem("ww_access_token", access);
  else localStorage.removeItem("ww_access_token");
  if (refresh !== undefined) {
    if (refresh) localStorage.setItem("ww_refresh_token", refresh);
    else localStorage.removeItem("ww_refresh_token");
  }
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {},
  retryOnAuth = true
): Promise<T> {
  const { access, refresh } = getStoredTokens();
  const headers = new Headers(options.headers || {});
  if (access && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${access}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (res.status === 401 && retryOnAuth && refresh) {
    const refRes = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (refRes.ok) {
      const refData = await refRes.json();
      setStoredTokens(refData.access_token, refData.refresh_token);
      return apiFetch<T>(path, options, false);
    } else {
      setStoredTokens(null, null);
    }
  }

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || JSON.stringify(err);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }

  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    return res.json() as Promise<T>;
  }
  return res as unknown as T;
}

export function cacheOfflineData(key: string, data: unknown) {
  try {
    localStorage.setItem(`ww_offline_${key}`, JSON.stringify({ savedAt: Date.now(), data }));
  } catch {
    // storage quota ignored
  }
}

export function readOfflineData<T>(key: string): T | null {
  try {
    const raw = localStorage.getItem(`ww_offline_${key}`);
    if (!raw) return null;
    return JSON.parse(raw).data as T;
  } catch {
    return null;
  }
}
