"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import axios from "axios";
import { motion } from "framer-motion";
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  Cloud,
  Database,
  Lock,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import BrandLogo from "@/components/BrandLogo";
import { showToast } from "@/components/ui/ToastProvider";
import {
  mergeBookmarks,
  saveStoredAuth,
  syncProfileToCloud,
} from "@/lib/auth";
import { clearStoredPlan, saveStoredPlan } from "@/lib/plan";
import {
  getStoredBookmarks,
  saveStoredBookmarks,
} from "@/components/NavigationShell";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const ENV_GOOGLE_CLIENT_ID = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "";

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (cfg: {
            client_id: string;
            callback: (resp: { credential?: string }) => void;
            auto_select?: boolean;
          }) => void;
          renderButton: (
            el: HTMLElement,
            opts: {
              theme?: string;
              size?: string;
              width?: number;
              text?: string;
              shape?: string;
              logo_alignment?: string;
            }
          ) => void;
          disableAutoSelect?: () => void;
        };
      };
    };
  }
}

const PLATFORM_PILLARS = [
  {
    icon: Database,
    title: "265,000+ Verified Official Cutoffs",
    desc: "JoSAA/CSAB (IIT, NIT, IIIT), MoE NIRF 2025 Top-100 & MHT-CET CAP Rounds 1–4.",
  },
  {
    icon: Bot,
    title: "Live Grounded AI Counsellor",
    desc: "Instant answers on college packages, FRA fees, ROI, GPS locations & 8-sem syllabi.",
  },
  {
    icon: Cloud,
    title: "Encrypted Cloud Workspace",
    desc: "Sync your shortlisted colleges, 60-choice Option Form & Pro/VIP Pass across devices.",
  },
];

export default function AuthGate({ pageName }: { pageName?: string }) {
  const router = useRouter();
  const [clientId, setClientId] = useState<string>(ENV_GOOGLE_CLIENT_ID);
  const [configLoaded, setConfigLoaded] = useState(false);
  const [gisReady, setGisReady] = useState(false);
  const [signingIn, setSigningIn] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const googleSlotRef = useRef<HTMLDivElement>(null);
  const googleBtnRef = useRef<HTMLDivElement>(null);
  const lastRenderedWidthRef = useRef<number>(0);

  useEffect(() => {
    axios
      .get(`${API_BASE}/auth/config`)
      .then((res) => {
        if (res.data?.google_client_id) {
          setClientId(res.data.google_client_id);
        }
      })
      .catch(() => undefined)
      .finally(() => setConfigLoaded(true));
  }, []);

  useEffect(() => {
    if (!clientId) return;
    if (window.google?.accounts?.id) {
      setGisReady(true);
      return;
    }
    const existing = document.getElementById("google-gsi-client");
    if (existing) {
      const onLoad = () => setGisReady(true);
      existing.addEventListener("load", onLoad);
      return () => existing.removeEventListener("load", onLoad);
    }
    const script = document.createElement("script");
    script.id = "google-gsi-client";
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.defer = true;
    script.onload = () => setGisReady(true);
    script.onerror = () =>
      setErrorMsg(
        "Unable to load Google Sign-In. Please check your network or ad-blocker and refresh."
      );
    document.head.appendChild(script);
  }, [clientId]);

  const handleGoogleCredential = useCallback(async (credential: string) => {
    setSigningIn(true);
    setErrorMsg("");
    try {
      const res = await axios.post(`${API_BASE}/auth/google`, { credential });
      const { token, user, entitlement } = res.data;
      if (!token || !user) {
        throw new Error("Invalid authentication response.");
      }

      saveStoredAuth({ token, user });

      const merged = mergeBookmarks(getStoredBookmarks(), user.bookmarks || []);
      saveStoredBookmarks(merged);
      if (merged.length > (user.bookmarks?.length || 0)) {
        syncProfileToCloud({ bookmarks: merged }).catch(() => undefined);
      }

      if (entitlement?.entitlement_token) {
        saveStoredPlan({
          plan: entitlement.plan,
          accessKey: entitlement.access_key,
          entitlementToken: entitlement.entitlement_token,
          ownerEmail: (entitlement.owner_email || user.email || "")
            .trim()
            .toLowerCase(),
          fullName: entitlement.full_name,
          status: "approved",
          utrNumber: entitlement.utr_number,
        });
        showToast(
          "Welcome back!",
          "success",
          `Signed in as ${user.full_name} — ${String(
            entitlement.plan
          ).toUpperCase()} Pass restored.`
        );
      } else {
        clearStoredPlan();
        showToast(
          "Signed in",
          "success",
          `Welcome, ${user.full_name}! Your CAP Compass workspace is ready.`
        );
      }

      if (typeof window !== "undefined") {
        const nextParam = new URLSearchParams(window.location.search).get("next");
        if (
          nextParam &&
          nextParam.startsWith("/") &&
          !nextParam.startsWith("//") &&
          !nextParam.startsWith("/login")
        ) {
          router.push(nextParam);
        }
      }
    } catch (err: any) {
      const detail =
        err?.response?.data?.detail ||
        "Google Sign-In verification failed. Please try again.";
      setErrorMsg(detail);
      showToast("Sign-In failed", "error", detail);
    } finally {
      setSigningIn(false);
    }
  }, []);

  const renderGoogleButton = useCallback(
    (force = false) => {
      if (!gisReady || !clientId || !googleBtnRef.current) return;
      if (!window.google?.accounts?.id) return;

      const slotWidth =
        googleSlotRef.current?.clientWidth ||
        googleBtnRef.current.parentElement?.clientWidth ||
        300;
      // Google GSI supports button widths from 200px to 400px; fit mobile/tablet/PC cleanly
      const targetWidth = Math.min(336, Math.max(220, Math.floor(slotWidth - 8)));
      if (
        !force &&
        Math.abs(targetWidth - lastRenderedWidthRef.current) < 14 &&
        googleBtnRef.current.childElementCount > 0
      ) {
        return;
      }
      lastRenderedWidthRef.current = targetWidth;

      try {
        googleBtnRef.current.innerHTML = "";
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: (response) => {
            if (response?.credential) {
              handleGoogleCredential(response.credential);
            }
          },
        });
        window.google.accounts.id.renderButton(googleBtnRef.current, {
          theme: "outline",
          size: "large",
          width: targetWidth,
          text: "continue_with",
          shape: "pill",
          logo_alignment: "left",
        });
      } catch {
        setErrorMsg("Unable to initialize Google Sign-In. Please refresh the page.");
      }
    },
    [gisReady, clientId, handleGoogleCredential]
  );

  useEffect(() => {
    renderGoogleButton(true);
    let resizeTimer: ReturnType<typeof setTimeout> | null = null;
    const onResize = () => {
      if (resizeTimer) clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => renderGoogleButton(false), 160);
    };
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("resize", onResize);
      if (resizeTimer) clearTimeout(resizeTimer);
    };
  }, [renderGoogleButton]);

  const showDestinationTag =
    pageName &&
    pageName !== "Student Portal" &&
    pageName !== "CAP Compass";

  return (
    <div className="min-h-dvh hero-mesh-bg flex flex-col justify-between pb-safe">
      {/* Responsive Minimal Top Bar (Mobile / Tablet / PC) */}
      <header className="w-full max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-14 sm:h-16 flex items-center justify-between gap-3 shrink-0">
        <div className="sm:hidden">
          <BrandLogo variant="compact" theme="light" size="sm" />
        </div>
        <div className="hidden sm:block">
          <BrandLogo variant="primary" theme="light" size="md" showTagline />
        </div>

        <div className="inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-1 rounded-full bg-white/95 border border-[#E2E8F0] text-[10.5px] sm:text-[11px] font-semibold text-[#475569] shadow-2xs shrink-0">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          <span className="sm:hidden">2026 Season Live</span>
          <span className="hidden sm:inline">2026–27 Admission Season Live</span>
        </div>
      </header>

      {/* Main Responsive Sign-In Container */}
      <main className="flex-1 flex items-center justify-center px-3.5 sm:px-6 lg:px-8 py-3 sm:py-6 lg:py-8">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
          className="w-full max-w-[430px] md:max-w-[840px] lg:max-w-[980px] bg-white rounded-2xl border border-[#E2E8F0] shadow-[0_16px_44px_-16px_rgba(23,37,84,0.12),0_2px_8px_rgba(15,23,42,0.03)] overflow-hidden grid grid-cols-1 md:grid-cols-12"
        >
          {/* MOBILE-ONLY COMPACT NAVY HERO BANNER (< 768px — keeps Google Sign-In above the fold!) */}
          <div className="md:hidden relative bg-[#172554] text-white px-5 py-4 overflow-hidden">
            <div
              aria-hidden="true"
              className="pointer-events-none absolute -top-12 -right-12 w-40 h-40 rounded-full bg-[#4F46E5]/40 blur-2xl"
            />
            <div className="relative z-10 space-y-2.5">
              <div className="text-[10px] font-mono font-semibold uppercase tracking-wider text-indigo-200">
                All-India &amp; Maharashtra Counselling
              </div>
              <h1 className="text-base font-extrabold tracking-tight leading-snug text-white">
                Precision engineering admissions, backed by official data.
              </h1>
              <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
                {["400+ MH Colleges", "130 IIT/NIT/IIIT", "Live AI Chat"].map(
                  (pill) => (
                    <span
                      key={pill}
                      className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded-md bg-white/10 border border-white/10 text-indigo-100"
                    >
                      {pill}
                    </span>
                  )
                )}
              </div>
            </div>
          </div>

          {/* TABLET & PC LEFT SHOWCASE PANEL (md: 5 cols on Tablet, lg: 6 cols on PC) */}
          <div className="hidden md:flex md:col-span-5 lg:col-span-6 relative bg-[#172554] text-white md:p-7 lg:p-10 flex-col justify-between overflow-hidden">
            <div
              aria-hidden="true"
              className="pointer-events-none absolute -top-24 -right-24 w-72 h-72 rounded-full bg-[#4F46E5]/35 blur-3xl"
            />
            <div
              aria-hidden="true"
              className="pointer-events-none absolute -bottom-28 -left-20 w-64 h-64 rounded-full bg-indigo-400/15 blur-3xl"
            />

            <div className="relative z-10 space-y-5 lg:space-y-6">
              <div className="inline-flex items-center gap-2 px-2.5 lg:px-3 py-1 rounded-full bg-white/10 border border-white/15 text-[10px] lg:text-[10.5px] font-mono font-semibold uppercase tracking-wider text-indigo-200">
                All-India &amp; Maharashtra Counselling
              </div>

              <div className="space-y-2">
                <h1 className="text-xl lg:text-[26px] font-extrabold tracking-tight leading-[1.24] text-white">
                  Precision engineering admissions, backed by official data.
                </h1>
                <p className="text-xs lg:text-[13px] text-slate-300 leading-relaxed">
                  Explore 400 Maharashtra CAP institutes, 130 IITs/NITs/IIITs,
                  MoE NIRF 2025 rankings, verified placements, and real-time seat
                  predictions in one workspace.
                </p>
              </div>

              <div className="space-y-3 lg:space-y-3.5 pt-1">
                {PLATFORM_PILLARS.map((p) => (
                  <div key={p.title} className="flex items-start gap-2.5 lg:gap-3">
                    <div className="w-7 h-7 lg:w-8 lg:h-8 rounded-xl bg-white/10 border border-white/10 flex items-center justify-center shrink-0 mt-0.5">
                      <p.icon size={14} className="text-indigo-200" />
                    </div>
                    <div className="min-w-0">
                      <div className="text-xs lg:text-[13px] font-bold text-white leading-snug">
                        {p.title}
                      </div>
                      <div className="text-[11px] lg:text-[11.5px] text-slate-300/90 leading-relaxed mt-0.5">
                        {p.desc}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Bottom Key Stats Strip */}
            <div className="relative z-10 pt-5 mt-6 border-t border-white/10 grid grid-cols-3 gap-2 lg:gap-4">
              <div>
                <div className="text-base lg:text-lg font-extrabold font-mono text-white">
                  400+
                </div>
                <div className="text-[10.5px] lg:text-[11px] text-slate-300">
                  MH Colleges
                </div>
              </div>
              <div>
                <div className="text-base lg:text-lg font-extrabold font-mono text-white">
                  130
                </div>
                <div className="text-[10.5px] lg:text-[11px] text-slate-300">
                  IIT / NIT / IIIT
                </div>
              </div>
              <div>
                <div className="text-base lg:text-lg font-extrabold font-mono text-white">
                  28
                </div>
                <div className="text-[10.5px] lg:text-[11px] text-slate-300">
                  State Portals
                </div>
              </div>
            </div>
          </div>

          {/* RIGHT SIGN-IN PANEL (Full width on Mobile, 7 cols on Tablet, 6 cols on PC) */}
          <div className="md:col-span-7 lg:col-span-6 p-5 sm:p-7 md:p-8 lg:p-11 flex flex-col justify-between bg-white">
            <div className="space-y-5 sm:space-y-6">
              {/* Header */}
              <div className="space-y-1.5 sm:space-y-2">
                {showDestinationTag ? (
                  <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#EEF2FF] text-[#4F46E5] text-[11px] font-semibold max-w-full">
                    <Lock size={11} className="shrink-0" />
                    <span className="truncate">Continue to {pageName}</span>
                  </div>
                ) : (
                  <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#F8FAFC] border border-[#E2E8F0] text-[#475569] text-[11px] font-semibold">
                    <ShieldCheck size={12} className="text-[#4F46E5] shrink-0" />
                    <span>Student &amp; Parent Portal</span>
                  </div>
                )}

                <h2 className="text-xl sm:text-2xl lg:text-[26px] font-extrabold text-[#172554] tracking-tight">
                  Sign in to CAP Compass
                </h2>
                <p className="text-xs sm:text-[13px] text-[#64748B] leading-relaxed">
                  Continue with your Google account for instant, passwordless
                  access to all predictors, college insights, and the AI
                  Counsellor.
                </p>
              </div>

              {/* Error Banner */}
              {errorMsg && (
                <div className="p-3 sm:p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-medium flex items-start gap-2.5">
                  <AlertCircle
                    size={15}
                    className="shrink-0 text-red-600 mt-0.5"
                  />
                  <span className="leading-relaxed">{errorMsg}</span>
                </div>
              )}

              {/* Primary Responsive Google Sign-In Slot */}
              <div
                ref={googleSlotRef}
                className="rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC]/85 px-3 sm:px-5 py-5 sm:py-6 flex flex-col items-center justify-center min-h-[96px] sm:min-h-[108px] overflow-hidden"
              >
                {signingIn ? (
                  <div className="flex items-center gap-2.5 text-xs sm:text-sm font-semibold text-[#4F46E5] py-2">
                    <RefreshCw size={16} className="animate-spin shrink-0" />
                    <span>Verifying your Google account…</span>
                  </div>
                ) : clientId ? (
                  <div className="w-full flex flex-col items-center justify-center gap-2.5">
                    <div
                      ref={googleBtnRef}
                      className="min-h-[44px] flex items-center justify-center max-w-full overflow-hidden"
                    />
                    {!gisReady && (
                      <div className="flex items-center gap-2 text-xs text-[#64748B]">
                        <RefreshCw
                          size={12}
                          className="animate-spin text-[#4F46E5]"
                        />
                        <span>Initializing Google Sign-In…</span>
                      </div>
                    )}
                  </div>
                ) : configLoaded ? (
                  <div className="text-center text-xs text-orange-800 bg-orange-50 border border-orange-200 rounded-xl px-4 py-3">
                    Google Sign-In is currently unavailable. Please refresh the
                    page in a moment.
                  </div>
                ) : (
                  <div className="w-full max-w-[280px] h-11 rounded-full skeleton-shimmer" />
                )}
              </div>

              {/* Clean Trust & Benefits List */}
              <div className="space-y-2 sm:space-y-2.5">
                {[
                  "Free instant access — no password or OTP required",
                  "Automatically restores any active CAP Pro or VIP Pass",
                  "Private & encrypted — zero spam or third-party sharing",
                ].map((line) => (
                  <div
                    key={line}
                    className="flex items-start sm:items-center gap-2.5 text-xs text-[#475569]"
                  >
                    <CheckCircle2
                      size={14}
                      className="text-emerald-600 shrink-0 mt-0.5 sm:mt-0"
                    />
                    <span className="leading-snug">{line}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Subtle Footer inside Right Card */}
            <div className="pt-5 mt-5 sm:pt-6 sm:mt-6 border-t border-[#F1F5F9] flex items-center justify-between gap-3 text-[11px] text-[#94A3B8]">
              <span>Secured by Google OAuth 2.0</span>
              <Link
                href="/admin"
                className="py-1 px-1.5 -mr-1.5 rounded-md font-medium text-[#64748B] hover:text-[#172554] transition-colors"
              >
                Admin Console
              </Link>
            </div>
          </div>
        </motion.div>
      </main>

      {/* Clean Minimal Responsive Page Footer */}
      <footer className="w-full px-4 sm:px-8 py-3.5 text-center text-[10.5px] sm:text-[11px] text-[#94A3B8] leading-relaxed shrink-0">
        &copy; {new Date().getFullYear()} CAP Compass • Built by Arsh Shaikh
        <span className="hidden sm:inline">
          {" "}
          • Official JoSAA, NIRF &amp; State CET Cell Archives
        </span>
      </footer>
    </div>
  );
}
