export const GPAY_NUMBER = "9920627188";
export const WHATSAPP_NUMBER = "919920627188";

export type PlanTier = "free" | "pro" | "vip";

export interface PlanSession {
  plan: PlanTier;
  accessKey?: string;
  entitlementToken?: string;
  ownerEmail?: string | null;
  fullName?: string;
  status?: "pending" | "approved" | "rejected";
  requestedPlan?: "pro" | "vip";
  utrNumber?: string;
}

export interface PlanDefinition {
  id: PlanTier;
  name: string;
  priceInr: number;
  tagline: string;
  badge?: string;
  validity: string;
  features: string[];
}

export const PLAN_DEFINITIONS: Record<PlanTier, PlanDefinition> = {
  free: {
    id: "free",
    name: "Starter Free",
    priceInr: 0,
    tagline: "All-India & State cutoff explorer",
    validity: "Always Free",
    features: [
      "Top 12 All-India JoSAA (IIT/NIT/IIIT) & MHT-CET Predictions",
      "CAP Compass AI Counsellor — Starter Budget (3,000 tokens/day • 8 msgs)",
      "Official MoE NIRF 2025 Top-100 Explorer & Submitted PDFs",
      "All 28 States & UTs Official Engineering Counselling Directory",
      "Preview Top 10 JoSAA & CAP Option Form Preferences",
      "Compare up to 2 Colleges Side-by-Side",
    ],
  },
  pro: {
    id: "pro",
    name: "CAP Pro Pass",
    priceInr: 199,
    tagline: "Complete All-India JoSAA/CSAB + State CAP toolkit",
    badge: "Most Popular",
    validity: "One-time • Full 2026 All-India & State season",
    features: [
      "Pro Strategy Lab: Monte-Carlo CAP R1→R4 Seat Simulator & Freeze-vs-Float Advisor",
      "ACAP Spot & 20% ILS Merit Sniper + Scholarship Break-Even Calculator",
      "JoSAA vs. MHT-CET CAP 5-Year Wealth Arbitrage Matrix + Printable PDF Dossier",
      "Unlimited All-India JoSAA/CSAB (IIT/NIT/IIIT) + MHT-CET Predictions",
      "AI Counsellor Pro — 75,000 tokens/day (25× larger) & 1,500-char prompts",
      "60-Choice JoSAA & CAP Option Form + Mistake Auditor & TFWS Codes",
      "Multi-Quota Seat Unlocker (50% NIT HS, 20% Female, 70% HU, TFWS) + CSV/PDF",
    ],
  },
  vip: {
    id: "vip",
    name: "Counselling VIP + 1-on-1",
    priceInr: 499,
    tagline: "Everything in Pro + personal mentor review on WhatsApp/Call",
    badge: "Personal Guidance",
    validity: "One-time • Full Season + Dedicated WhatsApp Support",
    features: [
      "Everything in CAP Pro Pass + Complete Pro Strategy Lab & PDF Dossier",
      "1-Click VIP Personal Mentor WhatsApp Dossier Dispatch for 1-on-1 Audit",
      "AI Counsellor VIP — 200,000 tokens/day (66× Free) & 400 daily messages",
      "Personal 1-on-1 Option Form Audit by CAP Counselling Experts",
      "Direct WhatsApp & Call Priority Support (Rounds 1–4)",
      "Spot Round (ACAP) & Institute-Level Seat (ILS) Custom Strategy Plan",
      "Custom TFWS / Girls 100% Waiver / EWS / Minority Optimization",
    ],
  },
};

const STORAGE_KEY = "cap_compass_plan_session";
const GOOGLE_AUTH_STORAGE_KEY = "cap_compass_google_auth_v1";

function readSignedInGoogleContext(): { token?: string; email?: string } | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(GOOGLE_AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (
      parsed &&
      typeof parsed.token === "string" &&
      parsed.token.startsWith("v1.") &&
      parsed.user &&
      typeof parsed.user.email === "string"
    ) {
      return {
        token: parsed.token,
        email: parsed.user.email.trim().toLowerCase(),
      };
    }
    return null;
  } catch {
    return null;
  }
}

export function getStoredPlan(): PlanSession {
  if (typeof window === "undefined") return { plan: "free" };
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return { plan: "free" };
    const parsed = JSON.parse(raw);
    if (parsed && (parsed.plan === "free" || parsed.plan === "pro" || parsed.plan === "vip")) {
      return parsed;
    }
    return { plan: "free" };
  } catch {
    return { plan: "free" };
  }
}

export function saveStoredPlan(session: PlanSession) {
  if (typeof window === "undefined") return;
  try {
    const normalized: PlanSession = {
      ...session,
      ownerEmail: session.ownerEmail
        ? session.ownerEmail.trim().toLowerCase()
        : undefined,
    };
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
    window.dispatchEvent(new Event("cap_plan_updated"));
  } catch {
    // ignore storage errors
  }
}

export function clearStoredPlan() {
  saveStoredPlan({ plan: "free" });
}

export function isProActive(session: PlanSession | null | undefined): boolean {
  const hasSignedToken = Boolean(
    session &&
      (session.plan === "pro" || session.plan === "vip") &&
      typeof session.entitlementToken === "string" &&
      session.entitlementToken.startsWith("v1.")
  );
  if (!hasSignedToken || !session) return false;

  // Strict per-email isolation: if a Google account is signed in on this device,
  // Pro is active ONLY when the plan session is explicitly bound to that exact email!
  const signedIn = readSignedInGoogleContext();
  if (signedIn?.email) {
    const owner = (session.ownerEmail || "").trim().toLowerCase();
    return Boolean(owner && owner === signedIn.email);
  }
  return true;
}

export function getEntitlementHeaders(
  tokenOverride?: string
): Record<string, string> {
  const headers: Record<string, string> = {};
  const signedIn = readSignedInGoogleContext();
  if (signedIn?.token) {
    headers["Authorization"] = `Bearer ${signedIn.token}`;
  }
  if (tokenOverride && tokenOverride.startsWith("v1.")) {
    headers["X-Entitlement-Token"] = tokenOverride;
    return headers;
  }
  const stored = getStoredPlan();
  if (isProActive(stored) && stored.entitlementToken) {
    headers["X-Entitlement-Token"] = stored.entitlementToken;
  }
  return headers;
}

/**
 * Neutralizes Excel/Google Sheets CSV Formula Injection (=, +, -, @, tab, CR).
 */
export function escapeCSVCell(val: unknown): string {
  let str = String(val ?? "");
  if (/^[=+\-@\t\r]/.test(str)) {
    str = `'${str}`;
  }
  return str.includes(",") || str.includes('"') || str.includes("\n")
    ? `"${str.replace(/"/g, '""')}"`
    : str;
}

export function openUpgradeModal(
  defaultPlan: "pro" | "vip" = "pro",
  reason?: string
) {
  if (typeof window === "undefined") return;
  window.dispatchEvent(
    new CustomEvent("cap_open_upgrade_modal", {
      detail: { plan: defaultPlan, reason },
    })
  );
}

export function buildWhatsAppGPayUrl(params: {
  planName: string;
  amountInr: number;
  fullName?: string;
  utrNumber?: string;
  accessKey?: string;
}): string {
  const lines = [
    `Hi CAP Compass Team! I just paid ₹${params.amountInr} via Google Pay (${GPAY_NUMBER}) for ${params.planName}.`,
  ];
  if (params.fullName) lines.push(`Name: ${params.fullName}`);
  if (params.utrNumber) lines.push(`GPay UTR / Txn ID: ${params.utrNumber}`);
  if (params.accessKey) lines.push(`Access Key: ${params.accessKey}`);
  lines.push("Please verify & activate my account.");
  return `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(lines.join("\n"))}`;
}
