"use client";

import React, { useEffect, useState } from "react";
import axios from "axios";
import {
  ArrowRight,
  Award,
  Check,
  CheckCircle2,
  Copy,
  Crown,
  Download,
  ExternalLink,
  FileText,
  Flame,
  Globe,
  Layers,
  Lock,
  MessageCircle,
  Printer,
  Radar,
  RefreshCw,
  Scale,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import {
  PlanSession,
  WHATSAPP_NUMBER,
  escapeCSVCell,
  getEntitlementHeaders,
  getStoredPlan,
  isProActive,
  openUpgradeModal,
} from "@/lib/plan";
import { getStoredAuth } from "@/lib/auth";
import { showToast } from "@/components/ui/ToastProvider";
import { CardSkeleton, TableSkeleton, TrustBar } from "@/components/ui/Primitives";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

const POPULAR_CITIES = [
  "Pune",
  "Mumbai",
  "Nagpur",
  "Nashik",
  "Chhatrapati Sambhajinagar",
  "Sangli",
  "Thane",
  "Navi Mumbai",
  "Other",
];

const QUICK_ANCHOR_COLLEGES = [
  { code: "", label: "Auto-simulate from my Round 1 projection" },
  { code: "6006", label: "6006 — COEP Technological Univ, Pune" },
  { code: "3012", label: "3012 — VJTI Matunga, Mumbai" },
  { code: "3215", label: "3215 — S.P.I.T. Andheri, Mumbai" },
  { code: "6271", label: "6271 — PICT Dhankawadi, Pune" },
  { code: "6175", label: "6175 — PCCOE Nigdi, Pune" },
  { code: "6273", label: "6273 — VIT Bibwewadi, Pune" },
  { code: "3199", label: "3199 — DJ Sanghvi, Mumbai" },
  { code: "3182", label: "3182 — Thadomal Shahani, Mumbai" },
  { code: "6007", label: "6007 — Walchand Sangli" },
  { code: "3185", label: "3185 — VESIT Chembur, Mumbai" },
];

type TabId = "rounds" | "sniper" | "matrix" | "dossier";

export default function ProStrategyCommandPage() {
  const [planSession, setPlanSession] = useState<PlanSession>({ plan: "free" });
  const [activeTab, setActiveTab] = useState<TabId>("rounds");

  // Profile & Scenario inputs
  const [scoreMode, setScoreMode] = useState<"percentile" | "rank">("percentile");
  const [scoreValue, setScoreValue] = useState("97.80");
  const [category, setCategory] = useState("GOPENS");
  const [gender, setGender] = useState<"male" | "female">("male");
  const [incomeBracket, setIncomeBracket] = useState<"below_1l" | "1l_to_5l" | "5l_to_8l" | "above_8l">("1l_to_5l");
  const [branchGroup, setBranchGroup] = useState("cs_it_ai");
  const [homeCity, setHomeCity] = useState("Pune");
  const [jeePercentile, setJeePercentile] = useState("96.80");

  // Freeze-vs-Float inputs
  const [allottedCode, setAllottedCode] = useState("");
  const [allottedRound, setAllottedRound] = useState<1 | 2 | 3>(1);
  const [sniperMode, setSniperMode] = useState<"both" | "acap" | "ils">("both");

  // API outputs
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [roundData, setRoundData] = useState<any>(null);
  const [sniperData, setSniperData] = useState<any>(null);
  const [matrixData, setMatrixData] = useState<any>(null);
  const [copiedCodes, setCopiedCodes] = useState(false);

  const incomeBelow8L = incomeBracket !== "above_8l";
  const familyIncomeLakhs =
    incomeBracket === "below_1l"
      ? 0.8
      : incomeBracket === "1l_to_5l"
      ? 3.5
      : incomeBracket === "5l_to_8l"
      ? 6.5
      : 12.0;

  const branchListForGroup = (grp: string): string[] | undefined => {
    if (grp === "cs_it_ai") {
      return [
        "Computer Engineering",
        "Computer Science and Engineering",
        "Information Technology",
        "Artificial Intelligence and Data Science",
        "Computer Science and Engineering(Artificial Intelligence and Machine Learning)",
        "Computer Science and Engineering (Artificial Intelligence)",
      ];
    }
    if (grp === "ece_entc") {
      return [
        "Electronics and Telecommunication Engg",
        "Electronics and Communication Engineering",
        "Electronics Engineering",
      ];
    }
    if (grp === "core_mech_elec") {
      return [
        "Mechanical Engineering",
        "Electrical Engineering",
        "Instrumentation and Control Engineering",
      ];
    }
    return undefined;
  };

  const runCommandCenter = async (overrideScore?: string, overrideCat?: string) => {
    const rawVal = Number(overrideScore ?? scoreValue);
    if (!Number.isFinite(rawVal) || rawVal <= 0) {
      setErrorMsg("Enter a valid MHT-CET percentile (e.g. 97.8) or State Merit Rank.");
      return;
    }

    setLoading(true);
    setErrorMsg("");
    const headers = getEntitlementHeaders();
    const cat = (overrideCat ?? category).toUpperCase().trim() || "GOPENS";
    const mhPayload: Record<string, any> = {
      category: cat,
      gender,
      income_below_8l: incomeBelow8L,
      branches: branchListForGroup(branchGroup),
    };
    if (scoreMode === "percentile") {
      mhPayload.percentile = Math.min(100, Math.max(0.1, rawVal));
    } else {
      mhPayload.rank = Math.max(1, Math.round(rawVal));
    }

    const jeeNum = Number(jeePercentile);
    const josaaCat =
      cat.includes("OBC")
        ? "OBC-NCL"
        : cat === "EWS"
        ? "EWS"
        : cat.includes("SC") && !cat.includes("SEBC")
        ? "SC"
        : cat.includes("ST") && !cat.includes("STATE")
        ? "ST"
        : "OPEN";

    try {
      const [rSim, rSnipe, rMatrix] = await Promise.all([
        axios.post(
          `${API_BASE}/pro/round-simulator`,
          {
            ...mhPayload,
            current_allotted_college_code: allottedCode.trim() || undefined,
            current_round: allottedRound,
          },
          { headers }
        ),
        axios.post(
          `${API_BASE}/pro/acap-ils-sniper`,
          {
            ...mhPayload,
            mode: sniperMode,
          },
          { headers }
        ),
        axios.post(
          `${API_BASE}/pro/cross-counselling-matrix`,
          {
            mhtcet_percentile:
              scoreMode === "percentile"
                ? Math.min(100, Math.max(0.1, rawVal))
                : roundData?.student?.percentile || 97.5,
            jee_main_percentile:
              jeePercentile.trim() && Number.isFinite(jeeNum) && jeeNum > 0 && jeeNum <= 100
                ? jeeNum
                : undefined,
            mhtcet_category: cat,
            josaa_category: josaaCat,
            gender: gender === "female" ? "Female-Only" : "Gender-Neutral",
            home_state: "Maharashtra",
            home_city: homeCity,
            family_income_lakhs: familyIncomeLakhs,
            preferred_branch_group: branchGroup,
          },
          { headers }
        ),
      ]);
      setRoundData(rSim.data);
      setSniperData(rSnipe.data);
      setMatrixData(rMatrix.data);
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail ||
          "Could not compute Pro Strategy Lab analytics. Check your score and filters."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const syncPlan = () => setPlanSession(getStoredPlan());
    syncPlan();

    let initScore = "97.80";
    let initCat = "GOPENS";
    if (typeof window !== "undefined") {
      const qs = new URLSearchParams(window.location.search);
      const qScore = qs.get("score") || qs.get("percentile");
      const qCat = qs.get("category");
      const qType = qs.get("input_type");
      if (qType === "rank") setScoreMode("rank");
      if (qScore && Number(qScore) > 0) {
        initScore = qScore;
        setScoreValue(qScore);
      } else {
        const storedUser = getStoredAuth()?.user;
        if (storedUser?.saved_score && storedUser.saved_score > 0) {
          initScore = String(storedUser.saved_score);
          setScoreValue(initScore);
          if (storedUser.saved_input_type === "rank") setScoreMode("rank");
        }
        if (storedUser?.saved_category) {
          initCat = storedUser.saved_category;
          setCategory(initCat);
        }
      }
      if (qCat) {
        initCat = qCat;
        setCategory(qCat);
      }
    }

    runCommandCenter(initScore, initCat);

    const handlePlanUpdate = () => {
      syncPlan();
      runCommandCenter();
    };
    window.addEventListener("cap_plan_updated", handlePlanUpdate);
    return () => window.removeEventListener("cap_plan_updated", handlePlanUpdate);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const proActive = isProActive(planSession);
  const serverIsPro = Boolean(
    roundData?.is_pro || sniperData?.is_pro || matrixData?.is_pro
  );
  const effectivePro = proActive || serverIsPro;
  const effectiveTier =
    roundData?.tier && roundData.tier !== "free"
      ? roundData.tier
      : planSession.plan;

  const formatLakhs = (inr?: number | null) => {
    if (inr === null || inr === undefined) return "Verify FRA";
    return `₹${(inr / 100000).toFixed(2)}L`;
  };

  const handleCopyBettermentCodes = () => {
    const rows = roundData?.freeze_float_advisor?.safe_betterment_option_list || [];
    if (!rows.length) return;
    const text = rows
      .map(
        (r: any) =>
          `${r.betterment_pref_no}. [${r.choice_code || r.college_code}] ${r.college_name} — ${r.branch} (${r.prob_r4}% R4 odds)`
      )
      .join("\n");
    navigator.clipboard?.writeText(text);
    setCopiedCodes(true);
    showToast("Copied Zero-Downside Betterment List", "success");
    setTimeout(() => setCopiedCodes(false), 2000);
  };

  const handleExportBettermentCsv = () => {
    const rows = roundData?.freeze_float_advisor?.safe_betterment_option_list || [];
    if (!rows.length) return;
    const headers = [
      "Betterment Pref",
      "Choice Code",
      "College Code",
      "College Name",
      "City",
      "Branch",
      "R1 Cutoff %ile",
      "R4 Cutoff %ile",
      "R4 Probability %",
      "NIRF Median LPA",
    ];
    const csvLines = [
      headers.map(escapeCSVCell).join(","),
      ...rows.map((r: any) =>
        [
          r.betterment_pref_no,
          r.choice_code || r.college_code,
          r.college_code,
          r.college_name,
          r.city,
          r.branch,
          r.r1_percentile,
          r.r4_percentile,
          r.prob_r4,
          r.nirf_median_lpa ?? "",
        ]
          .map(escapeCSVCell)
          .join(",")
      ),
    ];
    const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "cap-compass-zero-downside-betterment.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const buildVipWhatsappDossierUrl = () => {
    const traj = roundData?.round_trajectory || [];
    const r1 = traj[0];
    const r4 = traj[3];
    const ff = roundData?.freeze_float_advisor;
    const champ = matrixData?.executive_verdict;
    const topSnipe = sniperData?.targets?.[0];
    const lines = [
      "Hi CAP Compass VIP Mentor! Sharing my Pro Strategy Lab Dossier for 1-on-1 review:",
      `• Score: ${scoreValue} (${scoreMode}) | Cat: ${category} | Income: ₹${familyIncomeLakhs}L | Home: ${homeCity}`,
      jeePercentile ? `• JEE Main: ${jeePercentile} %ile` : null,
      r1 ? `• R1 Projected: ${r1.college_name || r1.city} (${r1.branch}) — ${r1.probability_pct}%` : null,
      r4 ? `• R4 Projected: ${r4.college_name || r4.city} (${r4.branch}) — ${r4.probability_pct}%` : null,
      ff ? `• Freeze vs Float: ${ff.verdict} (${ff.by_round4_upgrade_prob_pct}% R4 upgrade odds)` : null,
      topSnipe ? `• Top Spot/ILS Snipe: ${topSnipe.college_name} (${topSnipe.roi_verdict})` : null,
      champ ? `• Matrix Champion: ${champ.champion_name} (${champ.recommended_track}, Score ${champ.champion_score_100}/100)` : null,
      "Please review my option form order & Spot/ILS plan.",
    ].filter(Boolean);
    return `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(lines.join("\n"))}`;
  };

  return (
    <div className="flex-1 bg-[#F8FAFC] py-6 sm:py-8 px-4 sm:px-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* EXECUTIVE USP HEADER BANNER */}
        <section className="rounded-2xl bg-[#172554] border border-[#1E3A8A] text-white p-6 sm:p-8 shadow-sm relative overflow-hidden">
          <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
            <div className="space-y-2 max-w-2xl">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                <Crown size={13} className="text-[#C7D2FE]" />
                Flagship Paid USP • Decision Intelligence Suite
              </div>
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
                Pro Strategy Lab &amp; VIP Command Center
              </h1>
              <p className="text-xs sm:text-sm text-indigo-100/90 leading-relaxed">
                Three exclusive counselling engines built for your exact rank: Monte-Carlo{" "}
                <strong className="text-white">R1→R4 Seat Simulator &amp; Freeze-vs-Float Advisor</strong>,{" "}
                <strong className="text-white">ACAP/ILS Spot Sniper with Scholarship Break-Even</strong>, and{" "}
                <strong className="text-white">JoSAA vs. CAP 5-Year Wealth Matrix</strong>.
              </p>
            </div>

            <div className="flex flex-col sm:flex-row lg:flex-col items-stretch sm:items-center lg:items-end gap-2.5 shrink-0 print:hidden">
              {effectivePro ? (
                <div className="inline-flex items-center gap-2 px-4 py-2 rounded-2xl bg-emerald-500/20 border border-emerald-400/40 text-emerald-200 text-xs font-bold">
                  <CheckCircle2 size={15} className="text-emerald-300" />
                  {effectiveTier === "vip"
                    ? "Counselling VIP Active (Full Dossier + Mentor)"
                    : "CAP Pro Pass Active (All 3 Engines Unlocked)"}
                </div>
              ) : (
                <button
                  type="button"
                  onClick={() =>
                    openUpgradeModal(
                      "pro",
                      "Unlock Full Round 2–4 Trajectory, ACAP/ILS Spot Sniper & Printable Strategy Dossier"
                    )
                  }
                  className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-2xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-bold shadow-md transition-colors cursor-pointer"
                >
                  <Sparkles size={15} /> Unlock Full Pro Lab — ₹199
                </button>
              )}
              {effectiveTier === "vip" ? (
                <a
                  href={buildVipWhatsappDossierUrl()}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold transition-colors"
                >
                  <MessageCircle size={14} /> Send Dossier to VIP Mentor
                </a>
              ) : (
                <button
                  type="button"
                  onClick={() =>
                    openUpgradeModal(
                      "vip",
                      "Unlock VIP 1-on-1 Personal Option Form Review + Priority R1–R4 WhatsApp Support"
                    )
                  }
                  className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-white/10 hover:bg-white/15 border border-white/15 text-xs font-semibold text-indigo-100 cursor-pointer"
                >
                  <Award size={13} className="text-[#C7D2FE]" /> Upgrade to VIP (₹499) for 1-on-1 Mentor
                </button>
              )}
            </div>
          </div>
        </section>

        {/* SCENARIO INPUT BAR */}
        <section className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 shadow-2xs space-y-4 print:hidden">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-1">
                MHT-CET Score ({scoreMode === "percentile" ? "%ile" : "Rank"})
              </label>
              <div className="flex gap-1.5">
                <select
                  value={scoreMode}
                  onChange={(e) => setScoreMode(e.target.value as "percentile" | "rank")}
                  className="px-2 py-2 rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] text-xs font-bold text-[#172554]"
                >
                  <option value="percentile">%ile</option>
                  <option value="rank">Rank</option>
                </select>
                <input
                  type="number"
                  step={scoreMode === "percentile" ? "0.01" : "1"}
                  value={scoreValue}
                  onChange={(e) => setScoreValue(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-[#CBD5E1] text-sm font-mono font-bold text-[#172554] focus:outline-none focus:ring-2 focus:ring-[#4F46E5]"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-1">
                CAP Category &amp; Gender
              </label>
              <div className="flex gap-1.5">
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full px-2.5 py-2 rounded-xl border border-[#CBD5E1] bg-white text-xs font-bold text-[#172554]"
                >
                  <option value="GOPENS">GOPENS (Open)</option>
                  <option value="GOBCS">GOBCS (OBC)</option>
                  <option value="GSEBCS">GSEBCS (SEBC)</option>
                  <option value="EWS">EWS</option>
                  <option value="TFWS">TFWS</option>
                  <option value="GSCS">GSCS (SC)</option>
                  <option value="GSTS">GSTS (ST)</option>
                  <option value="LOPENS">LOPENS (Ladies Open)</option>
                  <option value="LOBCS">LOBCS (Ladies OBC)</option>
                  <option value="MI">MI (Minority)</option>
                </select>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value as "male" | "female")}
                  className="px-2.5 py-2 rounded-xl border border-[#CBD5E1] bg-white text-xs font-bold text-[#172554]"
                >
                  <option value="male">Male</option>
                  <option value="female">Female</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-1">
                Family Income &amp; Home City
              </label>
              <div className="flex gap-1.5">
                <select
                  value={incomeBracket}
                  onChange={(e) => setIncomeBracket(e.target.value as any)}
                  className="w-full px-2.5 py-2 rounded-xl border border-[#CBD5E1] bg-white text-xs font-bold text-[#172554]"
                >
                  <option value="below_1l">&lt; ₹1L / yr</option>
                  <option value="1l_to_5l">₹1L – ₹5L / yr</option>
                  <option value="5l_to_8l">₹5L – ₹8L / yr</option>
                  <option value="above_8l">&gt; ₹8L / yr</option>
                </select>
                <select
                  value={homeCity}
                  onChange={(e) => setHomeCity(e.target.value)}
                  className="px-2.5 py-2 rounded-xl border border-[#CBD5E1] bg-white text-xs font-bold text-[#172554]"
                >
                  {POPULAR_CITIES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-1">
                Target Domain &amp; JEE Main %ile
              </label>
              <div className="flex gap-1.5">
                <select
                  value={branchGroup}
                  onChange={(e) => setBranchGroup(e.target.value)}
                  className="w-full px-2.5 py-2 rounded-xl border border-[#CBD5E1] bg-white text-xs font-bold text-[#172554]"
                >
                  <option value="cs_it_ai">CS / IT / AI-DS</option>
                  <option value="ece_entc">ENTC / ECE</option>
                  <option value="core_mech_elec">Mech / Elec</option>
                  <option value="all">All Branches</option>
                </select>
                <input
                  type="number"
                  step="0.01"
                  placeholder="JEE %ile"
                  value={jeePercentile}
                  onChange={(e) => setJeePercentile(e.target.value)}
                  className="w-24 px-2.5 py-2 rounded-xl border border-[#CBD5E1] text-xs font-mono font-bold text-[#172554]"
                  title="Optional JEE Main percentile for JoSAA vs CAP Matrix"
                />
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div className="flex flex-wrap items-center gap-2 text-xs text-[#64748B]">
              {roundData?.student && (
                <span className="px-2.5 py-1 rounded-lg bg-[#EEF2FF] text-[#172554] font-mono font-semibold">
                  Est. {roundData.student.rank_scale_year} Merit Rank:{" "}
                  <strong>#{Number(roundData.student.rank).toLocaleString()}</strong> (
                  {Number(roundData.student.percentile).toFixed(2)}%ile)
                </span>
              )}
              {incomeBelow8L && (
                <span className="px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
                  {gender === "female"
                    ? "Girls 100% Tuition Waiver (<₹8L) + TFWS Active"
                    : "MahaDBT / TFWS Fee Concession Applied"}
                </span>
              )}
            </div>

            <button
              type="button"
              disabled={loading}
              onClick={() => runCommandCenter()}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-bold shadow-sm disabled:opacity-60 cursor-pointer"
            >
              <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
              {loading ? "Computing Strategy..." : "Run Pro Strategy Engines"}
            </button>
          </div>

          {errorMsg && (
            <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-xs font-semibold text-red-700">
              {errorMsg}
            </div>
          )}
        </section>

        {/* NAVIGATION TABS */}
        <div className="flex flex-wrap gap-2 print:hidden">
          {[
            { id: "rounds" as TabId, label: "1. Round 1→4 & Freeze/Float", icon: Radar },
            { id: "sniper" as TabId, label: "2. ACAP Spot & 20% ILS Sniper", icon: Target },
            { id: "matrix" as TabId, label: "3. JoSAA vs CAP Wealth Matrix", icon: Scale },
            { id: "dossier" as TabId, label: "4. Executive Strategy Dossier (PDF)", icon: FileText },
          ].map((t) => {
            const Icon = t.icon;
            const active = activeTab === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveTab(t.id)}
                className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-2xl text-xs sm:text-sm font-bold transition-all cursor-pointer ${
                  active
                    ? "bg-[#172554] text-white shadow-sm"
                    : "bg-white text-[#475569] border border-[#E2E8F0] hover:border-[#4F46E5]/40 hover:text-[#172554]"
                }`}
              >
                <Icon size={15} className={active ? "text-[#C7D2FE]" : "text-[#4F46E5]"} />
                {t.label}
              </button>
            );
          })}
        </div>

        {/* LOADING SKELETON ON INITIAL LOAD */}
        {loading && !roundData && (
          <div className="space-y-4">
            <CardSkeleton count={3} />
            <div className="bg-white rounded-2xl border border-[#E2E8F0]">
              <TableSkeleton rows={5} />
            </div>
          </div>
        )}

        {/* TAB 1: ROUND 1->4 SIMULATOR & FREEZE-VS-FLOAT */}
        {activeTab === "rounds" && roundData && (
          <div className="space-y-6">
            {/* 4-Round Trajectory Cards */}
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-lg font-extrabold text-[#172554]">
                    Projected CAP Round 1 → Round 4 Allotment Trajectory
                  </h2>
                  <p className="text-xs text-[#64748B]">
                    Simulated across {roundData.summary?.evaluated_courses || 0} matching courses using multi-year round cutoff drops &amp; rank dispersion.
                  </p>
                </div>
                {!effectivePro && (
                  <button
                    type="button"
                    onClick={() =>
                      openUpgradeModal("pro", "Reveal Round 2, Round 3 & Round 4 Allotment Colleges")
                    }
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-bold hover:bg-[#E0E7FF] cursor-pointer"
                  >
                    <Lock size={13} /> Unlock Rounds 2–4 (₹199)
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                {(roundData.round_trajectory || []).map((step: any) => (
                  <div
                    key={step.round}
                    className={`rounded-2xl p-4 border flex flex-col justify-between gap-3 ${
                      step.upgraded_from_prev_round
                        ? "bg-emerald-50/50 border-emerald-200"
                        : "bg-[#F8FAFC] border-[#E2E8F0]"
                    }`}
                  >
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-mono font-bold uppercase px-2 py-0.5 rounded bg-[#172554] text-white">
                          CAP Round {step.round}
                        </span>
                        <span className="text-xs font-mono font-bold text-[#4F46E5]">
                          {step.probability_pct}% odds
                        </span>
                      </div>

                      {step.locked ? (
                        <div className="py-2 space-y-1.5">
                          <div className="inline-flex items-center gap-1 text-xs font-bold text-[#172554]">
                            <Lock size={13} className="text-[#4F46E5]" />
                            Pref #{step.preference_no} in {step.city}
                          </div>
                          <div className="text-[11px] text-[#64748B]">
                            {step.branch} • Cutoff {step.cutoff_percentile}%ile
                          </div>
                          {step.upgraded_from_prev_round && (
                            <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">
                              ↑ Betterment Upgrade Detected
                            </span>
                          )}
                        </div>
                      ) : (
                        <div className="py-1 space-y-1">
                          <div className="text-sm font-extrabold text-[#172554] leading-snug">
                            {step.college_name}
                          </div>
                          <div className="text-[11px] font-mono text-[#64748B]">
                            DTE {step.college_code} • {step.city}
                          </div>
                          <div className="text-xs font-semibold text-[#4F46E5]">
                            {step.branch} {step.is_tfws ? "(TFWS)" : ""}
                          </div>
                          {step.upgraded_from_prev_round && (
                            <span className="inline-block text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700">
                              ↑ Upgraded from earlier round
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="pt-2 border-t border-[#E2E8F0] text-[11px] text-[#475569] leading-relaxed">
                      {step.action_guidance}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* FREEZE VS FLOAT ADVISOR */}
            {roundData.freeze_float_advisor && (
              <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-5">
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#4F46E5]">
                      <Flame size={13} /> Freeze vs. Float Decision Engine
                    </div>
                    <h3 className="text-lg font-extrabold text-[#172554]">
                      {roundData.freeze_float_advisor.headline}
                    </h3>
                    <p className="text-xs text-[#64748B]">
                      Anchor seat:{" "}
                      <strong className="text-[#172554]">
                        {roundData.freeze_float_advisor.anchor_seat?.college_name}
                      </strong>{" "}
                      ({roundData.freeze_float_advisor.anchor_seat?.branch})
                    </p>
                  </div>

                  {/* Interactive Currently Allotted Selector */}
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      value={allottedCode}
                      onChange={(e) => setAllottedCode(e.target.value)}
                      className="px-3 py-2 rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] text-xs font-semibold text-[#172554]"
                    >
                      {QUICK_ANCHOR_COLLEGES.map((opt) => (
                        <option key={opt.code} value={opt.code}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                    <select
                      value={allottedRound}
                      onChange={(e) => setAllottedRound(Number(e.target.value) as 1 | 2 | 3)}
                      className="px-3 py-2 rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] text-xs font-bold text-[#172554]"
                    >
                      <option value={1}>Allotted in R1</option>
                      <option value={2}>Allotted in R2</option>
                      <option value={3}>Allotted in R3</option>
                    </select>
                    <button
                      type="button"
                      onClick={() => runCommandCenter()}
                      className="px-3.5 py-2 rounded-xl bg-[#172554] text-white text-xs font-bold hover:bg-[#1E3A8A] cursor-pointer"
                    >
                      Recalculate
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
                  <div className="rounded-2xl bg-[#EEF2FF] p-4">
                    <div className="text-[11px] font-bold uppercase text-[#4F46E5]">
                      Next Round (R{roundData.freeze_float_advisor.next_round}) Upgrade Odds
                    </div>
                    <div className="text-2xl font-extrabold font-mono text-[#172554] mt-1">
                      {roundData.freeze_float_advisor.next_round_upgrade_prob_pct}%
                    </div>
                  </div>
                  <div className="rounded-2xl bg-emerald-50 p-4 border border-emerald-100">
                    <div className="text-[11px] font-bold uppercase text-emerald-700">
                      Cumulative Upgrade Odds by R4
                    </div>
                    <div className="text-2xl font-extrabold font-mono text-emerald-800 mt-1">
                      {roundData.freeze_float_advisor.by_round4_upgrade_prob_pct}%
                    </div>
                  </div>
                  <div className="rounded-2xl bg-[#F8FAFC] p-4 border border-[#E2E8F0]">
                    <div className="text-[11px] font-bold uppercase text-[#64748B]">
                      Potential Package Upside
                    </div>
                    <div className="text-2xl font-extrabold font-mono text-[#172554] mt-1">
                      +{roundData.freeze_float_advisor.max_median_lpa_gain} LPA
                    </div>
                  </div>
                </div>

                {/* Zero-Downside Betterment List */}
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-sm font-bold text-[#172554]">
                      Zero-Downside Betterment-Only List (Strictly Superior Preferences)
                    </h4>
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={handleCopyBettermentCodes}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-bold text-[#172554] hover:bg-slate-100 cursor-pointer"
                      >
                        {copiedCodes ? <Check size={13} className="text-emerald-600" /> : <Copy size={13} />}
                        Copy Choice Codes
                      </button>
                      {effectivePro && (
                        <button
                          type="button"
                          onClick={handleExportBettermentCsv}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#4F46E5] text-white text-xs font-bold hover:bg-[#4338CA] cursor-pointer"
                        >
                          <Download size={13} /> Export Betterment CSV
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="overflow-x-auto rounded-2xl border border-[#E2E8F0]">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[11px] font-bold uppercase text-[#64748B]">
                          <th className="py-2.5 px-3">#</th>
                          <th className="py-2.5 px-3">Institute &amp; Choice Code</th>
                          <th className="py-2.5 px-3">Branch</th>
                          <th className="py-2.5 px-3">R1 → R4 Cutoff</th>
                          <th className="py-2.5 px-3">R4 Upgrade Odds</th>
                          <th className="py-2.5 px-3">NIRF Median</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E2E8F0]">
                        {(roundData.freeze_float_advisor.safe_betterment_option_list || []).map(
                          (item: any) => (
                            <tr key={`${item.betterment_pref_no}-${item.choice_code}`} className="hover:bg-[#F8FAFC]">
                              <td className="py-2.5 px-3 font-mono font-bold text-[#4F46E5]">
                                {item.betterment_pref_no}
                              </td>
                              <td className="py-2.5 px-3">
                                <div className="font-bold text-[#172554]">{item.college_name}</div>
                                <div className="font-mono text-[11px] text-[#64748B]">
                                  {item.choice_code || item.college_code} • {item.city}
                                </div>
                              </td>
                              <td className="py-2.5 px-3 font-medium text-[#1E293B]">
                                {item.branch} {item.is_tfws ? "(TFWS)" : ""}
                              </td>
                              <td className="py-2.5 px-3 font-mono text-[#475569]">
                                {item.r1_percentile}% → {item.r4_percentile}%
                              </td>
                              <td className="py-2.5 px-3">
                                <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 font-mono font-bold">
                                  {item.prob_r4}%
                                </span>
                              </td>
                              <td className="py-2.5 px-3 font-mono font-bold text-[#172554]">
                                {item.nirf_median_lpa ? `${item.nirf_median_lpa} LPA` : "—"}
                              </td>
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </div>

                  {!effectivePro && (roundData.summary?.locked_betterment_count || 0) > 0 && (
                    <div className="p-4 rounded-2xl bg-[#EEF2FF] border border-[#C7D2FE] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div className="text-xs text-[#172554]">
                        <strong>{roundData.summary.locked_betterment_count} additional superior betterment targets</strong>{" "}
                        matched your profile. Unlock Pro to view all choice codes &amp; export CSV.
                      </div>
                      <button
                        type="button"
                        onClick={() =>
                          openUpgradeModal("pro", "Unlock Full Betterment-Only Option List & CSV Export")
                        }
                        className="px-4 py-2 rounded-xl bg-[#4F46E5] text-white text-xs font-bold shrink-0 cursor-pointer"
                      >
                        Unlock All ({roundData.summary.betterment_targets_count}) — ₹199
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 2: ACAP SPOT & 20% ILS SNIPER */}
        {activeTab === "sniper" && sniperData && (
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-5">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div className="space-y-1">
                <h2 className="text-lg font-extrabold text-[#172554]">
                  ACAP Spot Round &amp; 20% ILS Merit Sniper + Scholarship Break-Even
                </h2>
                <p className="text-xs text-[#64748B]">
                  Evaluates whether forfeiting your CAP fee waiver for a full-fee Spot/ILS seat pays back via higher placement salary.
                </p>
              </div>
              <div className="flex items-center gap-1.5">
                {(["both", "acap", "ils"] as const).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => {
                      setSniperMode(m);
                      setTimeout(() => runCommandCenter(), 0);
                    }}
                    className={`px-3 py-1.5 rounded-xl text-xs font-bold cursor-pointer ${
                      sniperMode === m
                        ? "bg-[#172554] text-white"
                        : "bg-[#F8FAFC] text-[#475569] border border-[#E2E8F0]"
                    }`}
                  >
                    {m === "both" ? "ACAP + 20% ILS" : m === "acap" ? "ACAP Vacant Only" : "20% ILS Only"}
                  </button>
                ))}
              </div>
            </div>

            {sniperData.best_cap_anchor && (
              <div className="p-4 rounded-2xl bg-[#EEF2FF] border border-[#C7D2FE] flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                <div>
                  <div className="font-bold text-[#172554]">
                    Your Guaranteed CAP Scholarship Baseline:{" "}
                    {sniperData.best_cap_anchor.college_name} ({sniperData.best_cap_anchor.branch})
                  </div>
                  <div className="text-[#475569] mt-0.5">
                    {sniperData.best_cap_anchor.scheme_applied} • Net 4-Yr Fee:{" "}
                    <strong className="font-mono text-[#172554]">
                      {formatLakhs(sniperData.best_cap_anchor.four_year_net_fee_inr)}
                    </strong>{" "}
                    • Median Salary:{" "}
                    <strong className="font-mono text-[#172554]">
                      {sniperData.best_cap_anchor.nirf_median_lpa} LPA
                    </strong>
                  </div>
                </div>
                <div className="font-mono font-bold text-[#4F46E5] shrink-0">
                  {sniperData.summary?.high_roi_snipes || 0} High-ROI Snipes Found
                </div>
              </div>
            )}

            <div className="overflow-x-auto rounded-2xl border border-[#E2E8F0]">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[11px] font-bold uppercase text-[#64748B]">
                    <th className="py-2.5 px-3">Institute &amp; Branch</th>
                    <th className="py-2.5 px-3">Official Seats</th>
                    <th className="py-2.5 px-3">Spot Odds</th>
                    <th className="py-2.5 px-3">4-Yr Spot Fee</th>
                    <th className="py-2.5 px-3">Salary Jump</th>
                    <th className="py-2.5 px-3">Break-Even</th>
                    <th className="py-2.5 px-3">Verdict</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  {(sniperData.targets || []).map((t: any) => (
                    <tr key={`${t.college_code}-${t.branch}`} className="hover:bg-[#F8FAFC]">
                      <td className="py-3 px-3">
                        <div className="font-bold text-[#172554]">{t.college_name}</div>
                        <div className="text-[11px] text-[#4F46E5] font-semibold">{t.branch}</div>
                        <div className="font-mono text-[10px] text-[#64748B]">
                          DTE {t.college_code} • {t.city} • CAP Final {t.cap_final_percentile}% → Est Spot {t.est_spot_percentile}%
                        </div>
                      </td>
                      <td className="py-3 px-3 font-mono text-[11px]">
                        <div>ACAP: <strong>{t.acap_vacant_seats}</strong></div>
                        <div>ILS 20%: <strong>{t.ils_seats}</strong></div>
                      </td>
                      <td className="py-3 px-3 font-mono font-bold text-[#172554]">
                        {t.spot_probability_pct}%
                      </td>
                      <td className="py-3 px-3 font-mono">
                        {formatLakhs(t.spot_four_year_fee_inr)}
                      </td>
                      <td className="py-3 px-3 font-mono font-bold text-emerald-700">
                        {t.salary_jump_lpa !== null ? `${t.salary_jump_lpa > 0 ? "+" : ""}${t.salary_jump_lpa} LPA` : "Verify NIRF"}
                      </td>
                      <td className="py-3 px-3 font-mono">
                        {t.breakeven_months !== null ? `${t.breakeven_months} mo` : "—"}
                      </td>
                      <td className="py-3 px-3">
                        <span
                          className={`px-2 py-1 rounded-full text-[10px] font-bold whitespace-nowrap ${
                            t.roi_verdict === "HIGH_ROI_SNIPE"
                              ? "bg-emerald-100 text-emerald-800"
                              : t.roi_verdict === "MODERATE_UPGRADE"
                              ? "bg-indigo-100 text-indigo-800"
                              : "bg-orange-100 text-orange-800"
                          }`}
                        >
                          {t.roi_verdict.replace(/_/g, " ")}
                        </span>
                      </td>
                    </tr>
                  ))}

                  {!effectivePro &&
                    (sniperData.locked_teasers || []).map((lt: any, idx: number) => (
                      <tr key={`teaser-${idx}`} className="bg-slate-50/70">
                        <td className="py-3 px-3">
                          <div className="inline-flex items-center gap-1.5 font-bold text-[#64748B]">
                            <Lock size={12} className="text-[#4F46E5]" />
                            Locked High-Tier Institute ({lt.city})
                          </div>
                          <div className="text-[11px] text-[#64748B]">{lt.branch}</div>
                        </td>
                        <td className="py-3 px-3 font-mono text-[11px] text-[#64748B]">
                          ACAP: {lt.acap_vacant_seats} • ILS: {lt.ils_seats}
                        </td>
                        <td className="py-3 px-3 font-mono text-[#64748B]">{lt.spot_probability_pct}%</td>
                        <td className="py-3 px-3 text-[#64748B]">Pro Only</td>
                        <td className="py-3 px-3 font-mono font-bold text-emerald-700">
                          {lt.salary_jump_lpa !== null ? `+${lt.salary_jump_lpa} LPA` : "Verified"}
                        </td>
                        <td className="py-3 px-3 font-mono text-[#64748B]">
                          {lt.breakeven_months !== null ? `${lt.breakeven_months} mo` : "—"}
                        </td>
                        <td className="py-3 px-3">
                          <button
                            type="button"
                            onClick={() => openUpgradeModal("pro", "Unlock Full ACAP Spot & 20% ILS Merit Sniper")}
                            className="px-2.5 py-1 rounded-lg bg-[#4F46E5] text-white text-[10px] font-bold cursor-pointer"
                          >
                            Unlock
                          </button>
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* TAB 3: JOSAA VS CAP WEALTH MATRIX */}
        {activeTab === "matrix" && matrixData && (
          <div className="space-y-5">
            {matrixData.executive_verdict && (
              <div className="rounded-2xl bg-[#172554] border border-[#1E3A8A] text-white p-6 space-y-2 shadow-sm">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                    <TrendingUp size={13} /> Matrix Champion Verdict
                  </span>
                  <span className="px-2.5 py-0.5 rounded-full bg-white/15 font-mono text-xs font-bold">
                    Decision Score: {matrixData.executive_verdict.champion_score_100}/100
                  </span>
                </div>
                <p className="text-sm sm:text-base font-bold leading-relaxed">
                  {matrixData.executive_verdict.summary}
                </p>
              </div>
            )}

            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-lg font-extrabold text-[#172554]">
                    All-India JoSAA vs. MHT-CET CAP vs. Spot 5-Year Wealth Arbitrage
                  </h2>
                  <p className="text-xs text-[#64748B]">
                    Accounts for Day-Scholar vs Hostel savings in {homeCity}, MoE/MahaDBT tuition waivers, and 5-year net career earnings.
                  </p>
                </div>
              </div>

              <div className="overflow-x-auto rounded-2xl border border-[#E2E8F0]">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[11px] font-bold uppercase text-[#64748B]">
                      <th className="py-2.5 px-3">Institute &amp; Track</th>
                      <th className="py-2.5 px-3">Branch &amp; Cutoff</th>
                      <th className="py-2.5 px-3">Living Mode</th>
                      <th className="py-2.5 px-3">4-Yr All-In Cost</th>
                      <th className="py-2.5 px-3">Median LPA</th>
                      <th className="py-2.5 px-3">5-Yr Net Wealth</th>
                      <th className="py-2.5 px-3">Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0]">
                    {(matrixData.contenders || []).map((c: any, i: number) => (
                      <tr key={`${c.track}-${c.code}-${c.branch}-${i}`} className="hover:bg-[#F8FAFC]">
                        <td className="py-3 px-3">
                          <span className="inline-block px-2 py-0.5 rounded bg-[#EEF2FF] text-[#4F46E5] text-[10px] font-bold mb-1">
                            {c.track_label}
                          </span>
                          <div className="font-bold text-[#172554]">{c.institute_name}</div>
                          <div className="text-[10px] text-[#64748B]">{c.tuition_scheme}</div>
                        </td>
                        <td className="py-3 px-3">
                          <div className="font-semibold text-[#1E293B]">{c.branch}</div>
                          <div className="font-mono text-[10px] text-[#64748B]">{c.cutoff_label}</div>
                        </td>
                        <td className="py-3 px-3 font-medium text-[#475569]">
                          {c.living_mode_label}
                        </td>
                        <td className="py-3 px-3 font-mono font-bold text-[#172554]">
                          {formatLakhs(c.total_four_year_all_in_inr)}
                        </td>
                        <td className="py-3 px-3 font-mono font-bold text-[#4F46E5]">
                          {c.median_lpa} LPA
                        </td>
                        <td className="py-3 px-3 font-mono font-bold text-emerald-700">
                          {formatLakhs(c.five_year_net_wealth_inr)}
                        </td>
                        <td className="py-3 px-3 font-mono font-extrabold text-[#172554]">
                          {c.decision_score_100}
                        </td>
                      </tr>
                    ))}

                    {!effectivePro &&
                      (matrixData.locked_teasers || []).map((lt: any, idx: number) => (
                        <tr key={`m-teaser-${idx}`} className="bg-slate-50/70">
                          <td className="py-3 px-3">
                            <span className="inline-block px-2 py-0.5 rounded bg-slate-200 text-slate-700 text-[10px] font-bold mb-1">
                              {lt.track_label}
                            </span>
                            <div className="inline-flex items-center gap-1 font-bold text-[#64748B]">
                              <Lock size={12} className="text-[#4F46E5]" />
                              Locked Contender ({lt.city}, {lt.state})
                            </div>
                          </td>
                          <td className="py-3 px-3 text-[#64748B]">{lt.branch}</td>
                          <td className="py-3 px-3 text-[#64748B]">{lt.city}</td>
                          <td className="py-3 px-3 font-mono text-[#64748B]">
                            {formatLakhs(lt.total_four_year_all_in_inr)}
                          </td>
                          <td className="py-3 px-3 font-mono text-[#64748B]">{lt.median_lpa} LPA</td>
                          <td className="py-3 px-3 font-mono font-bold text-emerald-700">
                            {formatLakhs(lt.five_year_net_wealth_inr)}
                          </td>
                          <td className="py-3 px-3 font-mono font-bold text-[#4F46E5]">
                            {lt.decision_score_100}
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: PRINTABLE EXECUTIVE STRATEGY DOSSIER */}
        {activeTab === "dossier" && (
          <div className="bg-white rounded-2xl border border-[#E2E8F0] p-6 sm:p-8 space-y-6">
            {effectivePro ? (
              <>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#E2E8F0] pb-5">
                  <div>
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[#4F46E5]">
                      CAP Compass Executive Strategy Dossier • 2026 Season
                    </div>
                    <h2 className="text-xl font-extrabold text-[#172554]">
                      Personalized Admission &amp; Wealth Roadmap
                    </h2>
                    <p className="text-xs text-[#64748B] mt-0.5">
                      Profile: {scoreValue} ({scoreMode}) • Category {category} • Income ₹{familyIncomeLakhs}L/yr • Home City {homeCity}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2 print:hidden">
                    <button
                      type="button"
                      onClick={() => window.print()}
                      className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs font-bold cursor-pointer"
                    >
                      <Printer size={14} /> Print / Save Executive PDF
                    </button>
                    {effectiveTier === "vip" ? (
                      <a
                        href={buildVipWhatsappDossierUrl()}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
                      >
                        <MessageCircle size={14} /> Dispatch to VIP Mentor
                      </a>
                    ) : (
                      <button
                        type="button"
                        onClick={() =>
                          openUpgradeModal("vip", "Upgrade to VIP for 1-on-1 WhatsApp Mentor Dossier Review")
                        }
                        className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-bold cursor-pointer"
                      >
                        <Award size={14} /> Upgrade to VIP Mentor Review
                      </button>
                    )}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-1">
                    <div className="text-[11px] font-bold uppercase text-[#64748B]">
                      Freeze vs. Float Verdict
                    </div>
                    <div className="text-sm font-extrabold text-[#172554]">
                      {roundData?.freeze_float_advisor?.verdict?.replace(/_/g, " ") || "Ready"}
                    </div>
                    <div className="text-xs text-[#475569]">
                      R4 Upgrade Odds: {roundData?.freeze_float_advisor?.by_round4_upgrade_prob_pct ?? 0}%
                    </div>
                  </div>
                  <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-1">
                    <div className="text-[11px] font-bold uppercase text-[#64748B]">
                      Top ACAP / 20% ILS Snipe
                    </div>
                    <div className="text-sm font-extrabold text-[#172554]">
                      {sniperData?.targets?.[0]?.college_name || "No higher spot needed"}
                    </div>
                    <div className="text-xs text-[#475569]">
                      {sniperData?.targets?.[0]
                        ? `${sniperData.targets[0].roi_verdict.replace(/_/g, " ")} • ${sniperData.targets[0].spot_probability_pct}% odds`
                        : "CAP anchor already optimal"}
                    </div>
                  </div>
                  <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-1">
                    <div className="text-[11px] font-bold uppercase text-[#64748B]">
                      5-Year Matrix Champion
                    </div>
                    <div className="text-sm font-extrabold text-[#172554]">
                      {matrixData?.executive_verdict?.champion_name || "Computed"}
                    </div>
                    <div className="text-xs text-emerald-700 font-bold">
                      {formatLakhs(matrixData?.executive_verdict?.champion_5yr_net_wealth_inr)} Net Career Value
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="text-center max-w-lg mx-auto py-8 space-y-4">
                <div className="w-12 h-12 rounded-2xl bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center mx-auto">
                  <Crown size={24} />
                </div>
                <h2 className="text-xl font-extrabold text-[#172554]">
                  Unlock Your Printable 2026 Executive Strategy Dossier
                </h2>
                <p className="text-xs sm:text-sm text-[#64748B]">
                  Get a complete 1-page PDF dossier combining your Round 1→4 trajectory, Zero-Downside Betterment Choice Codes, ACAP/ILS Break-Even targets, and JoSAA vs CAP 5-Year Wealth Champion.
                </p>
                <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
                  <button
                    type="button"
                    onClick={() => openUpgradeModal("pro", "Unlock Full Pro Strategy Lab & PDF Dossier")}
                    className="px-5 py-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-bold cursor-pointer"
                  >
                    Unlock CAP Pro Pass — ₹199
                  </button>
                  <button
                    type="button"
                    onClick={() => openUpgradeModal("vip", "Unlock VIP Pass + 1-on-1 WhatsApp Mentor Dossier")}
                    className="px-5 py-3 rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs sm:text-sm font-bold cursor-pointer"
                  >
                    VIP + Personal Mentor — ₹499
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        <TrustBar
          sources={[
            "State CET Cell CAP Rounds 1–4 (2023–2026)",
            "Official 2026–27 ACAP & 20% ILS Seat Matrix",
            "JoSAA / CSAB (2023–2025) & MoE NIRF 2025",
            "Maharashtra FRA & MahaDBT Scholarship Rules",
          ]}
          cutoffYear="2023–2026 Multi-Round Simulation"
          disclaimer="Round trajectories, ACAP Spot probabilities, and 5-year wealth projections are statistical estimates from historical cutoffs and institutional fee/salary benchmarks; they do not guarantee admission or salary outcomes."
        />
      </div>
    </div>
  );
}
