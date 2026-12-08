"use client";

import React, { useState, useEffect } from "react";
import axios from "axios";
import { AnimatePresence, motion } from "framer-motion";
import {
  X,
  Crown,
  Sparkles,
  CheckCircle2,
  Copy,
  Check,
  Smartphone,
  ShieldCheck,
  KeyRound,
  RefreshCw,
  MessageCircle,
  ArrowRight,
  Clock,
  AlertCircle,
  Zap,
  CreditCard,
  Lock,
} from "lucide-react";
import {
  GPAY_NUMBER,
  PLAN_DEFINITIONS,
  PlanSession,
  buildWhatsAppGPayUrl,
  getStoredPlan,
  saveStoredPlan,
  clearStoredPlan,
  isProActive,
} from "@/lib/plan";
import { getStoredAuth } from "@/lib/auth";
import BrandLogo from "@/components/BrandLogo";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, any>) => {
      open: () => void;
      on: (event: string, cb: (resp: any) => void) => void;
    };
  }
}

function loadRazorpayCheckoutScript(): Promise<boolean> {
  return new Promise((resolve) => {
    if (typeof window === "undefined") {
      resolve(false);
      return;
    }
    if (window.Razorpay) {
      resolve(true);
      return;
    }
    const existing = document.getElementById("razorpay-checkout-js");
    if (existing) {
      existing.addEventListener("load", () => resolve(true));
      existing.addEventListener("error", () => resolve(false));
      return;
    }
    const script = document.createElement("script");
    script.id = "razorpay-checkout-js";
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.head.appendChild(script);
  });
}

interface UpgradeModalProps {
  open: boolean;
  onClose: () => void;
  initialPlan?: "pro" | "vip";
  reason?: string;
}

export default function UpgradeModal({
  open,
  onClose,
  initialPlan = "pro",
  reason,
}: UpgradeModalProps) {
  const [tab, setTab] = useState<"instant" | "manual" | "activate">("instant");
  const [selectedPlan, setSelectedPlan] = useState<"pro" | "vip">(initialPlan);
  const [copiedNum, setCopiedNum] = useState(false);
  const [copiedKey, setCopiedKey] = useState(false);

  // Payment gateway availability
  const [razorpayEnabled, setRazorpayEnabled] = useState<boolean>(false);
  const [configLoaded, setConfigLoaded] = useState<boolean>(false);

  // Shared customer details
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [utrNumber, setUtrNumber] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  // Submitted receipt or existing session
  const [session, setSession] = useState<PlanSession>({ plan: "free" });
  const [instantSuccess, setInstantSuccess] = useState<{
    plan: string;
    access_key: string;
    amount_inr: number;
    message: string;
  } | null>(null);
  const [receipt, setReceipt] = useState<{
    access_key: string;
    plan: string;
    amount_inr: number;
    status: string;
    message: string;
    utr_number?: string;
  } | null>(null);

  // Access key activation form
  const [keyInput, setKeyInput] = useState("");
  const [verifying, setVerifying] = useState(false);
  const [verifyFeedback, setVerifyFeedback] = useState<{
    type: "success" | "pending" | "error";
    text: string;
  } | null>(null);

  useEffect(() => {
    if (!open) {
      document.body.style.overflow = "";
      return;
    }
    document.body.style.overflow = "hidden";

    setSelectedPlan(initialPlan);
    setErrorMsg("");
    setVerifyFeedback(null);
    setInstantSuccess(null);

    const current = getStoredPlan();
    setSession(current);
    const auth = getStoredAuth();
    const signedInEmail = auth?.user?.email?.trim().toLowerCase();
    const currentOwner = current.ownerEmail?.trim().toLowerCase();
    if (
      current.accessKey &&
      (!signedInEmail || (currentOwner && currentOwner === signedInEmail))
    ) {
      setKeyInput(current.accessKey);
    } else {
      setKeyInput("");
    }

    // Pre-fill student name & Gmail automatically if signed in with Google!
    if (auth?.user) {
      if (!fullName && auth.user.full_name) setFullName(auth.user.full_name);
      if (auth.user.email) setEmail(auth.user.email);
    }

    if (isProActive(current)) {
      setTab("activate");
    } else {
      setTab("instant");
    }

    // Check if instant Razorpay checkout is enabled on backend
    axios
      .get(`${API_BASE}/monetization/config`)
      .then((res) => {
        const enabled = Boolean(res.data?.razorpay_enabled);
        setRazorpayEnabled(enabled);
      })
      .catch(() => setRazorpayEnabled(false))
      .finally(() => setConfigLoaded(true));
    return () => {
      document.body.style.overflow = "";
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialPlan]);

  const activePlanDef = PLAN_DEFINITIONS[selectedPlan];

  const copyText = (text: string, which: "num" | "key") => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(text);
    }
    if (which === "num") {
      setCopiedNum(true);
      setTimeout(() => setCopiedNum(false), 2000);
    } else {
      setCopiedKey(true);
      setTimeout(() => setCopiedKey(false), 2000);
    }
  };

  // DIRECT INSTANT PAYMENT -> CRYPTOGRAPHIC VERIFY -> AUTO-UNLOCK IN 1 SECOND
  const handleInstantRazorpayPay = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setSubmitting(true);

    try {
      const loaded = await loadRazorpayCheckoutScript();
      if (!loaded || !window.Razorpay) {
        setErrorMsg(
          "Could not load Razorpay Checkout. Check your internet/ad-blocker or use Manual GPay UTR."
        );
        setSubmitting(false);
        return;
      }

      // Step 1: Create server-verified order (price strictly locked on server)
      const activeAuth = getStoredAuth();
      const authHeaders: Record<string, string> = activeAuth?.token
        ? { Authorization: `Bearer ${activeAuth.token}` }
        : {};
      const orderRes = await axios.post(
        `${API_BASE}/payments/razorpay/create-order`,
        {
          plan: selectedPlan,
          full_name: fullName,
          phone,
          email: activeAuth?.user?.email || email || null,
        },
        { headers: authHeaders }
      );
      const ord = orderRes.data;

      // Step 2: Launch Razorpay native UPI / GPay / PhonePe / Card popup
      const rzp = new window.Razorpay({
        key: ord.key_id,
        amount: ord.amount,
        currency: ord.currency || "INR",
        name: "CAP Compass",
        description: `${ord.plan_name} — Full 2026 CAP Season`,
        order_id: ord.razorpay_order_id,
        prefill: {
          name: fullName.trim(),
          email: (activeAuth?.user?.email || email).trim() || undefined,
          contact: phone.replace(/\D+/g, "").slice(-10),
        },
        theme: {
          color: "#4F46E5",
        },
        modal: {
          ondismiss: () => {
            setSubmitting(false);
          },
        },
        handler: async (response: {
          razorpay_order_id: string;
          razorpay_payment_id: string;
          razorpay_signature: string;
        }) => {
          // Step 3: Verify HMAC-SHA256 signature on server -> Instant Auto-Unlock!
          try {
            const vRes = await axios.post(
              `${API_BASE}/payments/razorpay/verify`,
              {
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              },
              { headers: authHeaders }
            );
            const vData = vRes.data;
            if (vData.verified && vData.entitlement_token) {
              const ownerEmail =
                (
                  vData.owner_email ||
                  activeAuth?.user?.email ||
                  email ||
                  ""
                )
                  .trim()
                  .toLowerCase() || undefined;
              const nextSession: PlanSession = {
                plan: vData.plan,
                requestedPlan: vData.plan,
                accessKey: vData.access_key,
                entitlementToken: vData.entitlement_token,
                ownerEmail,
                fullName: vData.full_name || fullName,
                status: "approved",
                utrNumber: vData.payment_id,
              };
              saveStoredPlan(nextSession);
              setSession(nextSession);
              setKeyInput(vData.access_key);
              setInstantSuccess({
                plan: vData.plan,
                access_key: vData.access_key,
                amount_inr: vData.amount_inr,
                message: vData.message,
              });
            } else {
              setErrorMsg("Payment received, but verification failed. Please contact support.");
            }
          } catch (err: any) {
            setErrorMsg(
              err?.response?.data?.detail ||
                "Payment captured, but automatic verification hit an error. Contact WhatsApp 9920627188 with your Payment ID."
            );
          } finally {
            setSubmitting(false);
          }
        },
      });

      rzp.on("payment.failed", (resp: any) => {
        setErrorMsg(
          resp?.error?.description ||
            "Payment failed or was cancelled. No amount was deducted."
        );
        setSubmitting(false);
      });

      rzp.open();
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail ||
          "Could not start instant checkout. Please check your name and 10-digit mobile number."
      );
      setSubmitting(false);
    }
  };

  // FALLBACK: Manual GPay UTR submission
  const handleSubmitManualPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setSubmitting(true);
    try {
      const activeAuth = getStoredAuth();
      const authHeaders: Record<string, string> = activeAuth?.token
        ? { Authorization: `Bearer ${activeAuth.token}` }
        : {};
      const res = await axios.post(
        `${API_BASE}/payments/submit`,
        {
          full_name: fullName,
          phone,
          email: activeAuth?.user?.email || email || null,
          plan: selectedPlan,
          utr_number: utrNumber,
        },
        { headers: authHeaders }
      );
      const data = res.data;
      setReceipt({
        access_key: data.access_key,
        plan: data.plan,
        amount_inr: data.amount_inr,
        status: data.status,
        message: data.message,
        utr_number: utrNumber.trim().toUpperCase(),
      });
      setKeyInput(data.access_key);

      const isApprovedWithToken =
        data.status === "approved" && Boolean(data.entitlement_token);
      const ownerEmail =
        (data.owner_email || activeAuth?.user?.email || email || "")
          .trim()
          .toLowerCase() || undefined;
      const nextSession: PlanSession = {
        plan: isApprovedWithToken ? data.plan : "free",
        requestedPlan: data.plan,
        accessKey: data.access_key,
        entitlementToken: isApprovedWithToken ? data.entitlement_token : undefined,
        ownerEmail,
        fullName,
        status: data.status,
        utrNumber: utrNumber.trim().toUpperCase(),
      };
      saveStoredPlan(nextSession);
      setSession(nextSession);
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail ||
          "Could not submit GPay details. Please check your UTR and phone number."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyKey = async (overrideKey?: string) => {
    const keyToCheck = (overrideKey ?? keyInput).trim().toUpperCase();
    if (!keyToCheck) return;
    setVerifying(true);
    setVerifyFeedback(null);
    try {
      const activeAuth = getStoredAuth();
      const authHeaders: Record<string, string> = activeAuth?.token
        ? { Authorization: `Bearer ${activeAuth.token}` }
        : {};
      const res = await axios.get(`${API_BASE}/payments/verify`, {
        params: { access_key: keyToCheck },
        headers: authHeaders,
      });
      const data = res.data;
      if (data.valid && data.entitlement_token) {
        const ownerEmail =
          (data.owner_email || activeAuth?.user?.email || "")
            .trim()
            .toLowerCase() || undefined;
        const nextSession: PlanSession = {
          plan: data.plan,
          requestedPlan: data.requested_plan,
          accessKey: data.access_key,
          entitlementToken: data.entitlement_token,
          ownerEmail,
          fullName: data.full_name,
          status: "approved",
          utrNumber: data.utr_number,
        };
        saveStoredPlan(nextSession);
        setSession(nextSession);
        if (receipt) {
          setReceipt({ ...receipt, status: "approved", message: data.message });
        }
        setVerifyFeedback({ type: "success", text: data.message });
      } else if (data.status === "pending") {
        setVerifyFeedback({ type: "pending", text: data.message });
      } else {
        setVerifyFeedback({ type: "error", text: data.message });
      }
    } catch {
      setVerifyFeedback({
        type: "error",
        text: "Unable to verify key right now. Please try again in a moment.",
      });
    } finally {
      setVerifying(false);
    }
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.16 }}
          className="fixed inset-0 bg-[#172554]/55 backdrop-blur-xs z-50 flex items-end sm:items-center justify-center p-0 sm:p-4"
          onClick={onClose}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: 18 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 12 }}
            transition={{ type: "spring", stiffness: 420, damping: 32 }}
            className="bg-white rounded-t-2xl sm:rounded-2xl border border-[#E2E8F0] shadow-2xl max-w-2xl w-full max-h-[92dvh] sm:max-h-[90vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Top Header */}
            <div className="sticky top-0 glass-bar z-10 px-4 sm:px-6 py-4 sm:py-5 border-b border-[#E2E8F0] flex items-center justify-between">
              <div className="flex items-center gap-3 min-w-0">
                <BrandLogo variant="icon" theme="light" size="md" />
                <div className="min-w-0">
                  <h3 className="text-base sm:text-lg font-bold text-[#172554] leading-tight truncate">
                    Upgrade to CAP Compass Pro
                  </h3>
                  <p className="text-xs text-[#64748B] truncate">
                    {reason || "Pay directly via UPI / GPay / Cards — unlocks automatically!"}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="p-2 rounded-xl text-slate-400 hover:text-slate-800 hover:bg-slate-100 transition-colors cursor-pointer shrink-0"
                aria-label="Close upgrade modal"
              >
                <X size={20} />
              </button>
            </div>

            {/* 3-Tab Switcher */}
            <div className="px-4 sm:px-6 pt-4 sm:pt-5">
              <div className="grid grid-cols-3 gap-1 p-1 bg-[#F8FAFC] rounded-xl border border-[#E2E8F0]">
                {(
                  [
                    { id: "instant" as const, label: "Instant Pay", icon: Zap, iconColor: "text-[#4F46E5]" },
                    { id: "manual" as const, label: "GPay UTR", icon: Smartphone, iconColor: "text-[#4F46E5]" },
                    { id: "activate" as const, label: "Access Key", icon: KeyRound, iconColor: "text-emerald-600" },
                  ]
                ).map((t) => {
                  const Icon = t.icon;
                  const active = tab === t.id;
                  return (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => {
                        setTab(t.id);
                        setErrorMsg("");
                      }}
                      className={`relative py-2 px-2 rounded-lg text-[11px] sm:text-xs font-bold flex items-center justify-center gap-1.5 transition-colors cursor-pointer ${
                        active ? "text-[#172554]" : "text-[#64748B] hover:text-[#172554]"
                      }`}
                    >
                      {active && (
                        <motion.span
                          layoutId="upgrade-tab-pill"
                          transition={{ type: "spring", stiffness: 450, damping: 34 }}
                          className="absolute inset-0 bg-white rounded-lg shadow-2xs ring-1 ring-[#172554]/8"
                        />
                      )}
                      <Icon size={13} className={`relative z-10 ${t.iconColor}`} />
                      <span className="relative z-10">{t.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="p-4 sm:p-6 space-y-5 sm:space-y-6">
          {/* Plan Selector Cards (shown on Instant & Manual tabs when not completed) */}
          {(tab === "instant" || tab === "manual") && !instantSuccess && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {(["pro", "vip"] as const).map((pid) => {
                const p = PLAN_DEFINITIONS[pid];
                const active = selectedPlan === pid;
                return (
                  <button
                    key={pid}
                    type="button"
                    onClick={() => setSelectedPlan(pid)}
                    className={`p-4 rounded-2xl border text-left transition-all relative cursor-pointer ${
                      active
                        ? "bg-electric-blue/[0.05] border-electric-blue ring-2 ring-electric-blue/15"
                        : "bg-white border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    {p.badge && (
                      <span
                        className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full absolute top-3 right-3 ${
                          pid === "pro"
                            ? "bg-[#4F46E5] text-white"
                            : "bg-[#172554] text-white"
                        }`}
                      >
                        {p.badge}
                      </span>
                    )}
                    <div className="text-sm font-bold text-[#172554] pr-20">
                      {p.name}
                    </div>
                    <div className="mt-1.5 flex items-baseline gap-1">
                      <span className="text-2xl font-extrabold font-mono tabular-nums text-[#172554]">
                        ₹{p.priceInr}
                      </span>
                      <span className="text-[11px] text-slate-500">
                        / one-time
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-1.5 leading-snug">
                      {p.tagline}
                    </p>
                  </button>
                );
              })}
            </div>
          )}

          {/* TAB 1: DIRECT INSTANT AUTO-UNLOCK CHECKOUT (RAZORPAY UPI / GPAY / CARDS) */}
          {tab === "instant" && (
            <>
              {instantSuccess ? (
                <div className="rounded-2xl border border-emerald-200 bg-emerald-50/80 p-6 space-y-5 text-center">
                  <div className="w-14 h-14 rounded-2xl bg-emerald-600 text-white mx-auto flex items-center justify-center shadow-md">
                    <CheckCircle2 size={30} />
                  </div>
                  <div className="space-y-1.5">
                    <h4 className="text-xl font-extrabold text-[#172554]">
                      {PLAN_DEFINITIONS[instantSuccess.plan as "pro" | "vip"]?.name ||
                        "CAP Pro"}{" "}
                      Unlocked Instantly!
                    </h4>
                    <p className="text-xs sm:text-sm text-slate-600 max-w-md mx-auto">
                      {instantSuccess.message} All unlimited predictions,
                      60-choice Option Form, Betterment Radar, ROI Finder &amp;
                      CSV/PDF exports are now active!
                    </p>
                  </div>
                  <div className="bg-white rounded-xl border border-emerald-200 p-4 flex items-center justify-between gap-3 max-w-md mx-auto text-left">
                    <div>
                      <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                        Saved Backup Access Key
                      </div>
                      <div className="text-sm font-extrabold font-mono text-[#172554]">
                        {instantSuccess.access_key}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => copyText(instantSuccess.access_key, "key")}
                      className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-bold text-slate-800 inline-flex items-center gap-1 cursor-pointer"
                    >
                      {copiedKey ? (
                        <>
                          <Check size={13} className="text-emerald-600" /> Copied
                        </>
                      ) : (
                        <>
                          <Copy size={13} /> Copy
                        </>
                      )}
                    </button>
                  </div>
                  <button
                    type="button"
                    onClick={onClose}
                    className="px-7 py-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-sm inline-flex items-center gap-2 shadow-sm cursor-pointer"
                  >
                    Start Using {instantSuccess.plan.toUpperCase()} Now{" "}
                    <ArrowRight size={15} />
                  </button>
                </div>
              ) : (
                <>
                  {/* Instant Checkout Banner */}
                  <div className="bg-[#172554] text-white rounded-2xl p-5 border border-[#172554]">
                    <div className="space-y-2">
                      <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                        <Zap size={13} /> Zero-Wait Instant Auto-Unlock
                      </div>
                      <div className="text-sm sm:text-base font-extrabold">
                        Pay ₹{activePlanDef.priceInr} via GPay, PhonePe, Paytm,
                        UPI QR or Card
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">
                        Complete payment directly inside the encrypted Razorpay
                        checkout popup — your{" "}
                        <strong className="text-white">
                          {activePlanDef.name}
                        </strong>{" "}
                        unlocks automatically within 1 second (no waiting for
                        manual approval!).
                      </p>
                      <div className="flex flex-wrap items-center gap-2 pt-1 text-[10px] font-mono text-slate-300">
                        <span className="px-2 py-0.5 rounded bg-white/10 border border-white/10">
                          GPay / PhonePe / Paytm UPI
                        </span>
                        <span className="px-2 py-0.5 rounded bg-white/10 border border-white/10">
                          Debit / Credit Cards
                        </span>
                        <span className="px-2 py-0.5 rounded bg-white/10 border border-white/10">
                          Netbanking
                        </span>
                      </div>
                    </div>
                  </div>

                  {configLoaded && !razorpayEnabled ? (
                    <div className="p-4 rounded-2xl bg-[#EEF2FF]/70 border border-[#4F46E5]/20 space-y-3 text-xs text-[#172554]">
                      <div className="font-bold flex items-center gap-1.5 text-[#172554]">
                        <Lock size={14} className="text-[#4F46E5]" /> Instant Razorpay Gateway Awaits API
                        Keys
                      </div>
                      <p className="leading-relaxed text-[#475569]">
                        Add <code className="bg-white px-1.5 py-0.5 rounded font-mono font-bold border border-[#E2E8F0]">RAZORPAY_KEY_ID</code>{" "}
                        and{" "}
                        <code className="bg-white px-1.5 py-0.5 rounded font-mono font-bold border border-[#E2E8F0]">RAZORPAY_KEY_SECRET</code>{" "}
                        in Render Environment Variables to activate live
                        1-click auto-unlock checkout.
                      </p>
                      <button
                        type="button"
                        onClick={() => setTab("manual")}
                        className="px-4 py-2 rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white font-bold text-xs inline-flex items-center gap-1.5 cursor-pointer"
                      >
                        Use Direct GPay ({GPAY_NUMBER}) Meanwhile{" "}
                        <ArrowRight size={13} />
                      </button>
                    </div>
                  ) : (
                    <form onSubmit={handleInstantRazorpayPay} className="space-y-4">
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                        <div>
                          <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                            Student / Parent Full Name *
                          </label>
                          <input
                            type="text"
                            required
                            placeholder="e.g. Aarav Kulkarni"
                            value={fullName}
                            onChange={(e) => setFullName(e.target.value)}
                            className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                          />
                        </div>
                        <div>
                          <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                            WhatsApp / Mobile Number *
                          </label>
                          <input
                            type="tel"
                            required
                            placeholder="10-digit mobile number"
                            value={phone}
                            onChange={(e) => setPhone(e.target.value)}
                            className="w-full px-3.5 py-2.5 text-sm font-mono tabular-nums bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                          Google Email (Auto-syncs Pro across all your devices)
                        </label>
                        <input
                          type="email"
                          placeholder="you@gmail.com"
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                        />
                      </div>

                      {errorMsg && (
                        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-center gap-2">
                          <AlertCircle size={15} className="shrink-0" /> {errorMsg}
                        </div>
                      )}

                      <button
                        type="submit"
                        disabled={submitting || !configLoaded}
                        className="w-full bg-[#4F46E5] hover:bg-[#4338CA] disabled:opacity-50 text-white font-semibold text-sm py-3.5 rounded-xl shadow-xs transition-colors flex items-center justify-center gap-2 cursor-pointer"
                      >
                        {submitting ? (
                          <RefreshCw size={16} className="animate-spin" />
                        ) : (
                          <CreditCard size={16} />
                        )}
                        {submitting
                          ? "Opening Secure Checkout..."
                          : `Pay ₹${activePlanDef.priceInr} Now & Unlock Instantly`}
                        <ArrowRight size={16} />
                      </button>

                      <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1">
                        <span className="inline-flex items-center gap-1">
                          <ShieldCheck size={13} className="text-emerald-600" />
                          256-bit Secured by Razorpay
                        </span>
                        <button
                          type="button"
                          onClick={() => setTab("manual")}
                          className="text-electric-blue font-semibold hover:underline cursor-pointer"
                        >
                          Or pay manually via GPay UTR &rarr;
                        </button>
                      </div>
                    </form>
                  )}
                </>
              )}
            </>
          )}

          {/* TAB 2: MANUAL GPAY UTR FALLBACK */}
          {tab === "manual" && (
            <>
              <div className="bg-[#172554] text-white rounded-2xl p-5 border border-[#172554]">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                      <ShieldCheck size={13} /> Manual Backup Google Pay / UPI Number
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-2xl sm:text-3xl font-extrabold font-mono tabular-nums tracking-wider text-white">
                        {GPAY_NUMBER}
                      </span>
                      <button
                        type="button"
                        onClick={() => copyText(GPAY_NUMBER, "num")}
                        className="px-2.5 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 border border-white/15 text-xs font-semibold flex items-center gap-1.5 transition-colors cursor-pointer"
                      >
                        {copiedNum ? (
                          <>
                            <Check size={13} className="text-emerald-400" /> Copied
                          </>
                        ) : (
                          <>
                            <Copy size={13} /> Copy
                          </>
                        )}
                      </button>
                    </div>
                    <p className="text-xs text-slate-400">
                      Pay{" "}
                      <strong className="text-white font-mono">
                        ₹{activePlanDef.priceInr}
                      </strong>{" "}
                      to{" "}
                      <strong className="text-white font-mono">
                        {GPAY_NUMBER}
                      </strong>{" "}
                      on GPay / PhonePe / Paytm and submit your 12-digit UTR below.
                    </p>
                  </div>
                </div>
              </div>

              {receipt ? (
                <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-5 space-y-4">
                  <div className="flex items-start gap-3">
                    <CheckCircle2
                      size={22}
                      className="text-emerald-600 shrink-0 mt-0.5"
                    />
                    <div className="space-y-1 flex-1">
                      <h4 className="font-bold text-[#172554] text-sm">
                        {receipt.status === "approved"
                          ? "Payment Verified — Pro Unlocked!"
                          : "GPay Payment Recorded! Verification Pending"}
                      </h4>
                      <p className="text-xs text-slate-600 leading-relaxed">
                        {receipt.message}
                      </p>
                    </div>
                  </div>

                  <div className="bg-white rounded-xl border border-emerald-200/80 p-3.5 flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                        Your Personal Access Key
                      </div>
                      <div className="text-lg font-extrabold font-mono tabular-nums text-[#172554]">
                        {receipt.access_key}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => copyText(receipt.access_key, "key")}
                      className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-800 flex items-center gap-1.5 cursor-pointer"
                    >
                      {copiedKey ? (
                        <>
                          <Check size={13} className="text-emerald-600" /> Copied
                        </>
                      ) : (
                        <>
                          <Copy size={13} /> Copy Key
                        </>
                      )}
                    </button>
                  </div>

                  <div className="flex flex-wrap gap-2.5">
                    <a
                      href={buildWhatsAppGPayUrl({
                        planName: activePlanDef.name,
                        amountInr: receipt.amount_inr,
                        fullName,
                        utrNumber: receipt.utr_number,
                        accessKey: receipt.access_key,
                      })}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs px-4 py-3 rounded-xl flex items-center justify-center gap-2 transition-colors shadow-xs"
                    >
                      <MessageCircle size={15} /> Send Screenshot on WhatsApp (
                      {GPAY_NUMBER})
                    </a>
                    <button
                      type="button"
                      onClick={() => handleVerifyKey(receipt.access_key)}
                      disabled={verifying}
                      className="px-4 py-3 rounded-xl bg-white hover:bg-slate-50 border border-slate-200 text-xs font-bold text-slate-800 flex items-center gap-1.5 cursor-pointer"
                    >
                      <RefreshCw
                        size={14}
                        className={verifying ? "animate-spin" : ""}
                      />{" "}
                      Check Activation
                    </button>
                  </div>

                  {verifyFeedback && (
                    <div
                      className={`p-3 rounded-xl text-xs font-medium flex items-center gap-2 ${
                        verifyFeedback.type === "success"
                          ? "bg-emerald-100 text-emerald-900"
                          : verifyFeedback.type === "pending"
                          ? "bg-orange-100 text-orange-900"
                          : "bg-rose-100 text-rose-900"
                      }`}
                    >
                      {verifyFeedback.type === "success" ? (
                        <CheckCircle2 size={15} />
                      ) : (
                        <Clock size={15} />
                      )}
                      {verifyFeedback.text}
                    </div>
                  )}
                </div>
              ) : (
                <form onSubmit={handleSubmitManualPayment} className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                    <div>
                      <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                        Student / Parent Full Name *
                      </label>
                      <input
                        type="text"
                        required
                        placeholder="e.g. Aarav Kulkarni"
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                        WhatsApp / Mobile Number *
                      </label>
                      <input
                        type="tel"
                        required
                        placeholder="10-digit mobile number"
                        value={phone}
                        onChange={(e) => setPhone(e.target.value)}
                        className="w-full px-3.5 py-2.5 text-sm font-mono tabular-nums bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                    <div>
                      <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                        GPay UTR / UPI Transaction ID *
                      </label>
                      <input
                        type="text"
                        required
                        placeholder="12-digit UTR (e.g. 429812345678)"
                        value={utrNumber}
                        onChange={(e) => setUtrNumber(e.target.value)}
                        className="w-full px-3.5 py-2.5 text-sm font-mono tabular-nums bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                        Email (Optional for Cloud Restore)
                      </label>
                      <input
                        type="email"
                        placeholder="you@gmail.com"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full px-3.5 py-2.5 text-sm bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-3 focus:ring-electric-blue/15"
                      />
                    </div>
                  </div>

                  {errorMsg && (
                    <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-center gap-2">
                      <AlertCircle size={15} /> {errorMsg}
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={submitting}
                    className="w-full bg-slate-900 hover:bg-slate-800 disabled:opacity-50 text-white font-bold text-sm py-3.5 rounded-xl shadow-md transition-all flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {submitting ? (
                      <RefreshCw size={16} className="animate-spin" />
                    ) : (
                      <Sparkles size={16} />
                    )}
                    {submitting
                      ? "Recording Payment..."
                      : `Submit GPay UTR (₹${activePlanDef.priceInr}) & Get Access Key`}
                    <ArrowRight size={16} />
                  </button>
                </form>
              )}
            </>
          )}

          {/* TAB 3: ACTIVATE ACCESS KEY */}
          {tab === "activate" && (
            <div className="space-y-5">
              {isProActive(session) && (
                <div className="p-5 rounded-2xl bg-emerald-50 border border-emerald-200 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <div className="w-10 h-10 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0">
                      <Crown size={20} />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-[#172554]">
                        {PLAN_DEFINITIONS[session.plan].name} is Active!
                      </div>
                      <div className="text-xs text-slate-600 mt-0.5">
                        Key:{" "}
                        <span className="font-mono font-bold text-[#172554]">
                          {session.accessKey}
                        </span>
                        {session.fullName ? ` • ${session.fullName}` : ""}
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      clearStoredPlan();
                      setSession({ plan: "free" });
                    }}
                    className="text-xs font-semibold text-rose-600 hover:underline cursor-pointer shrink-0"
                  >
                    Switch Account
                  </button>
                </div>
              )}

              <div className="space-y-3">
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-600">
                  Enter Your CAP Compass Access Key
                </label>
                <div className="flex gap-2.5">
                  <input
                    type="text"
                    placeholder="e.g. CAP-PRO-A1B2-C3D4-E5F6"
                    value={keyInput}
                    onChange={(e) => setKeyInput(e.target.value.toUpperCase())}
                    className="flex-1 px-4 py-3 text-base font-mono tabular-nums font-bold uppercase bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-electric-blue focus:ring-4 focus:ring-electric-blue/15"
                  />
                  <button
                    type="button"
                    onClick={() => handleVerifyKey()}
                    disabled={verifying || !keyInput.trim()}
                    className="px-5 py-3 bg-slate-900 hover:bg-slate-800 disabled:opacity-50 text-white font-semibold text-sm rounded-xl transition-colors flex items-center gap-2 cursor-pointer"
                  >
                    {verifying ? (
                      <RefreshCw size={15} className="animate-spin" />
                    ) : (
                      <KeyRound size={15} />
                    )}
                    Activate
                  </button>
                </div>
                <p className="text-xs text-slate-500">
                  Already paid? Enter your Access Key or sign in with Google on{" "}
                  <strong>/login</strong> using the same Gmail to auto-restore
                  your Pro/VIP pass.
                </p>
              </div>

              {verifyFeedback && (
                <div
                  className={`p-4 rounded-xl border text-xs font-medium flex items-start gap-2.5 ${
                    verifyFeedback.type === "success"
                      ? "bg-emerald-50 border-emerald-200 text-emerald-900"
                      : verifyFeedback.type === "pending"
                      ? "bg-orange-50 border-orange-200 text-orange-900"
                      : "bg-rose-50 border-rose-200 text-rose-900"
                  }`}
                >
                  {verifyFeedback.type === "success" ? (
                    <CheckCircle2 size={16} className="shrink-0 mt-0.5" />
                  ) : verifyFeedback.type === "pending" ? (
                    <Clock size={16} className="shrink-0 mt-0.5" />
                  ) : (
                    <AlertCircle size={16} className="shrink-0 mt-0.5" />
                  )}
                  <div className="space-y-2 flex-1">
                    <div>{verifyFeedback.text}</div>
                    {verifyFeedback.type === "pending" && (
                      <a
                        href={buildWhatsAppGPayUrl({
                          planName: "CAP Compass Pro/VIP",
                          amountInr: 199,
                          accessKey: keyInput.trim().toUpperCase(),
                        })}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1.5 text-emerald-700 font-bold hover:underline"
                      >
                        <MessageCircle size={14} /> Ping WhatsApp {GPAY_NUMBER}{" "}
                        for instant approval &rarr;
                      </a>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
