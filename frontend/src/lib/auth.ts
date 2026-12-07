import axios from "axios";
import type { BookmarkedItem } from "@/components/NavigationShell";
import { clearStoredPlan, getStoredPlan } from "@/lib/plan";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const AUTH_STORAGE_KEY = "cap_compass_google_auth_v1";

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  avatar_url?: string | null;
  role?: "student" | "counsellor" | "admin" | "super_admin";
  is_active?: boolean;
  saved_input_type: "percentile" | "rank";
  saved_score?: number | null;
  saved_category: string;
  bookmarks: BookmarkedItem[];
  last_login_at?: string | null;
}

export interface AuthSession {
  token: string;
  user: AuthUser;
}

export function getStoredAuth(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (
      parsed &&
      typeof parsed.token === "string" &&
      parsed.token.startsWith("v1.") &&
      parsed.user &&
      typeof parsed.user.email === "string"
    ) {
      return parsed as AuthSession;
    }
    return null;
  } catch {
    return null;
  }
}

export function saveStoredAuth(session: AuthSession) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
    const currentPlan = getStoredPlan();
    const nextEmail = (session.user?.email || "").trim().toLowerCase();
    const planOwner = (currentPlan.ownerEmail || "").trim().toLowerCase();
    // Immediately purge any local Pro pass that is unbound or belongs to a different Google email
    if (
      (currentPlan.plan === "pro" || currentPlan.plan === "vip") &&
      (!planOwner || planOwner !== nextEmail)
    ) {
      clearStoredPlan();
    } else {
      window.dispatchEvent(new Event("cap_plan_updated"));
    }
    window.dispatchEvent(new Event("cap_auth_updated"));
  } catch {
    // ignore storage errors
  }
}

export function clearStoredAuth() {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
    window.dispatchEvent(new Event("cap_auth_updated"));
    window.dispatchEvent(new Event("cap_plan_updated"));
  } catch {
    // ignore storage errors
  }
}

export async function logoutFromServer(): Promise<void> {
  const session = getStoredAuth();
  clearStoredAuth();
  clearStoredPlan();
  if (!session?.token) return;
  try {
    await axios.post(
      `${API_BASE}/auth/logout`,
      {},
      { headers: { Authorization: `Bearer ${session.token}` } }
    );
  } catch {
    // non-blocking: client token is already purged
  }
}

export function mergeBookmarks(
  localItems: BookmarkedItem[],
  cloudItems: BookmarkedItem[]
): BookmarkedItem[] {
  const map = new Map<string, BookmarkedItem>();
  for (const item of [...(cloudItems || []), ...(localItems || [])]) {
    if (item && item.key) {
      map.set(item.key, item);
    }
  }
  return Array.from(map.values()).slice(0, 60);
}

export async function syncProfileToCloud(payload: {
  saved_input_type?: "percentile" | "rank";
  saved_score?: number | null;
  saved_category?: string;
  bookmarks?: BookmarkedItem[];
}): Promise<AuthUser | null> {
  const session = getStoredAuth();
  if (!session?.token) return null;
  const res = await axios.post(`${API_BASE}/auth/sync`, payload, {
    headers: { Authorization: `Bearer ${session.token}` },
  });
  if (res.data?.user) {
    saveStoredAuth({ token: session.token, user: res.data.user });
    return res.data.user as AuthUser;
  }
  return null;
}

let _authInterceptorsInstalled = false;

/**
 * Installs global Axios request/response interceptors once per browser session:
 *  - Automatically attaches `Authorization: Bearer <token>` to all CAP Compass API calls
 *    unless the caller explicitly provided its own Authorization header (e.g. /admin).
 *  - On 401 from non-admin endpoints, clears stale/revoked sessions cleanly so the
 *    Sign-In Gate immediately prompts re-authentication.
 */
export function installAuthInterceptors(): void {
  if (typeof window === "undefined" || _authInterceptorsInstalled) return;
  _authInterceptorsInstalled = true;

  axios.interceptors.request.use((config) => {
    const url = String(config.url || "");
    const isApiCall =
      url.startsWith(API_BASE) || url.startsWith("/api/");
    if (!isApiCall) return config;

    const session = getStoredAuth();
    if (!session?.token) return config;

    const headers = config.headers as Record<string, unknown> | undefined;
    const hasAuth = Boolean(
      headers &&
        (headers["Authorization"] ||
          headers["authorization"] ||
          (typeof (headers as { get?: (k: string) => unknown }).get === "function" &&
            (headers as { get: (k: string) => unknown }).get("Authorization")))
    );
    if (!hasAuth) {
      if (config.headers && typeof (config.headers as { set?: (k: string, v: string) => void }).set === "function") {
        (config.headers as { set: (k: string, v: string) => void }).set(
          "Authorization",
          `Bearer ${session.token}`
        );
      } else {
        config.headers = {
          ...(config.headers as Record<string, string>),
          Authorization: `Bearer ${session.token}`,
        } as any;
      }
    }
    return config;
  });

  axios.interceptors.response.use(
    (response) => response,
    (error) => {
      const status = error?.response?.status;
      const url = String(error?.config?.url || "");
      const isApiCall = url.startsWith(API_BASE) || url.startsWith("/api/");
      const isExcluded =
        url.includes("/admin/") ||
        url.includes("/auth/google") ||
        url.includes("/auth/logout");

      if (status === 401 && isApiCall && !isExcluded && getStoredAuth()?.token) {
        clearStoredAuth();
        clearStoredPlan();
      }
      return Promise.reject(error);
    }
  );
}
