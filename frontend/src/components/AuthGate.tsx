"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import axios from "axios";
import {
  AlertCircle,
  BookOpen,
  Bot,
  CheckCircle2,
  Compass,
  Globe,
  Lock,
  MapPin,
  RefreshCw,
  ShieldCheck,
  Sparkles,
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

const FEATURE_HIGHLIGHTS = [
  {
    icon: Bot,
    label: "CAP Compass AI Counsellor (Packages, Fees, Maps & Cutoffs)",
  },
  {
    icon: Compass,
    label: "MHT-CET 2023–2026 Predictor, Option Form & Quota Unlocker",
  },
  {
    icon: Globe,
    label: "All-India JoSAA/CSAB (IIT, NIT, IIIT) & MoE NIRF 2025 Top-100",
  },
  {
    icon: MapPin,
    label: "400 College Explorer, Side-by-Side Compare & Live GPS Map",
  },
  {
    icon: BookOpen,
    label: "25 Engineering Branches, 8-Sem Syllabus & 2026 ACAP Spot Seats",
  },
];

export default function AuthGate({ pageName }: { pageName: string }) {
  const [clientId, setClientId] = useState<string>(ENV_GOOGLE_CLIENT_ID);
  const [configLoaded, setConfigLoaded] = useState(false);
  const [gisReady, setGisReady] = useState(false);
  const [signingIn, setSigningIn] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const googleBtnRef = useRef<HTMLDivElement>(null);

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
        "Could not load Google Sign-In script. Please check your network or ad-blocker."
      );
    document.head.appendChild(script);
  }, [clientId]);

  const handleGoogleCredential = async (credential: string) => {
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
          `Signed in as ${user.full_name} — ${String(entitlement.plan).toUpperCase()} Pass active!`
        );
      } else {
        clearStoredPlan();
        showToast(
          "Signed in successfully",
          "success",
          `Welcome, ${user.full_name}! All CAP Compass tools are unlocked.`
        );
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
  };

  useEffect(() => {
    if (!gisReady || !clientId || !googleBtnRef.current) return;
    if (!window.google?.accounts?.id) return;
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
        theme: "filled_blue",
        size: "large",
        width: 280,
        text: "continue_with",
        shape: "rectangular",
        logo_alignment: "left",
      });
    } catch {
      setErrorMsg("Unable to initialize Google Sign-In. Please refresh the page.");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gisReady, clientId]);

  return (
    <div className="flex-1 bg-[#F8FAFC] py-8 sm:py-12 px-4 sm:px-6 flex items-center justify-center">
      <div className="max-w-4xl w-full bg-white rounded-3xl border border-[#E2E8F0] shadow-[0_20px_60px_-20px_rgba(23,37,84,0.16)] overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        {/* Left Navy Brand & Feature Preview Panel */}
        <div className="lg:col-span-5 bg-gradient-to-br from-[#172554] via-[#1E3A8A] to-[#4F46E5] text-white p-6 sm:p-8 flex flex-col justify-between gap-6">
          <div className="space-y-4">
            <BrandLogo variant="primary" theme="dark" size="md" />
            <div className="space-y-1.5">
              <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/15 border border-white/20 text-[10px] font-mono font-bold uppercase tracking-wider text-indigo-100">
                <Sparkles size={11} /> Members-Only Workspace
              </div>
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight leading-snug">
                Sign in to access all CAP Compass tools
              </h1>
              <p className="text-xs text-indigo-100/90 leading-relaxed">
                Free one-click Google Sign-In unlocks every predictor, college profile,
                AI counsellor, and cloud shortlist sync.
              </p>
            </div>

            <ul className="space-y-2.5 pt-2">
              {FEATURE_HIGHLIGHTS.map((item) => (
                <li
                  key={item.label}
                  className="flex items-start gap-2.5 text-xs text-indigo-50/95"
                >
                  <span className="w-6 h-6 rounded-lg bg-white/15 flex items-center justify-center shrink-0 mt-0.5">
                    <item.icon size={13} className="text-white" />
                  </span>
                  <span className="leading-snug">{item.label}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="text-[11px] text-indigo-200/80 flex items-center gap-1.5">
            <ShieldCheck size={13} /> Verified Google OAuth 2.0 • Zero Spam
          </div>
        </div>

        {/* Right Clean Sign-In Action Panel */}
        <div className="lg:col-span-7 p-6 sm:p-8 flex flex-col justify-between gap-6">
          <div className="space-y-5">
            <div className="space-y-2">
              <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#EEF2FF] text-[#4F46E5] border border-[#4F46E5]/20 text-[11px] font-bold">
                <Lock size={12} /> Login Required • {pageName}
              </div>
              <h2 className="text-2xl font-extrabold text-[#172554] tracking-tight">
                Sign in with Google to continue
              </h2>
              <p className="text-xs sm:text-sm text-[#64748B] leading-relaxed">
                Only signed-in users can access CAP Compass features, live cutoffs,
                predictions, and the AI Counsellor. Sign in below to unlock{" "}
                <strong className="text-[#172554]">{pageName}</strong> instantly.
              </p>
            </div>

            {errorMsg && (
              <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-semibold flex items-center gap-2">
                <AlertCircle size={15} className="shrink-0 text-red-600" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div className="p-5 sm:p-6 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-4">
              {signingIn ? (
                <div className="py-3.5 px-4 rounded-xl bg-[#EEF2FF] border border-[#4F46E5]/20 flex items-center justify-center gap-2.5 text-sm font-semibold text-[#4F46E5]">
                  <RefreshCw size={16} className="animate-spin" />
                  Verifying Google account &amp; unlocking workspace…
                </div>
              ) : clientId ? (
                <div className="space-y-3">
                  <div
                    ref={googleBtnRef}
                    className="min-h-[44px] flex items-center justify-start"
                  />
                  {!gisReady && (
                    <div className="text-xs text-[#64748B] flex items-center gap-2">
                      <RefreshCw
                        size={12}
                        className="animate-spin text-[#4F46E5]"
                      />
                      Loading Google Sign-In…
                    </div>
                  )}
                </div>
              ) : configLoaded ? (
                <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
                  Google Sign-In is initializing. Please try again or visit the{" "}
                  <Link href="/login" className="font-bold underline">
                    Student Login Portal
                  </Link>
                  .
                </div>
              ) : (
                <div className="py-3 text-xs text-[#64748B] flex items-center gap-2">
                  <RefreshCw size={14} className="animate-spin text-[#4F46E5]" />
                  Checking authentication configuration…
                </div>
              )}

              <div className="pt-3 border-t border-[#E2E8F0] grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] text-[#475569]">
                <div className="flex items-center gap-1.5">
                  <CheckCircle2 size={13} className="text-emerald-600 shrink-0" />
                  <span>Auto-restores CAP Pro / VIP Pass</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <CheckCircle2 size={13} className="text-emerald-600 shrink-0" />
                  <span>Syncs shortlist &amp; option form</span>
                </div>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-[#E2E8F0] text-xs text-[#64748B]">
            <span>Already have an account? Just click Continue with Google above.</span>
            <Link
              href="/login"
              className="font-semibold text-[#4F46E5] hover:underline"
            >
              Student Portal →
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
