import * as SecureStore from "expo-secure-store";
import Constants from "expo-constants";

const DEFAULT_API_BASE =
  Constants.expoConfig?.extra?.apiBase || "http://10.0.2.2:8000/api/v1";

export async function getAccessToken(): Promise<string | null> {
  return SecureStore.getItemAsync("ww_access_token");
}

export async function setTokens(access: string | null, refresh?: string | null): Promise<void> {
  if (access) await SecureStore.setItemAsync("ww_access_token", access);
  else await SecureStore.deleteItemAsync("ww_access_token");

  if (refresh !== undefined) {
    if (refresh) await SecureStore.setItemAsync("ww_refresh_token", refresh);
    else await SecureStore.deleteItemAsync("ww_refresh_token");
  }
}

export async function mobileFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = await getAccessToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${DEFAULT_API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}
