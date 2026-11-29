"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import axios from "axios";
import {
  Award,
  BookOpen,
  Building2,
  CheckCircle2,
  Crown,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Globe,
  Landmark,
  ListOrdered,
  Lock,
  MapPin,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { showToast } from "@/components/ui/ToastProvider";
import { getStoredAuth } from "@/lib/auth";
import {
  GPAY_NUMBER,
  PlanSession,
  escapeCSVCell,
  getStoredPlan,
  isProActive,
  openUpgradeModal,
} from "@/lib/plan";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

const POPULAR_INDIA_BRANCHES = [
  "Computer Science",
  "Artificial Intelligence",
  "Data Science",
  "Mathematics and Computing",
  "Electronics and Communication",
  "Electrical",
  "Mechanical",
  "Civil",
  "Chemical",
];

const CATEGORIES = [
  { code: "OPEN", label: "OPEN (General / CRL)" },
  { code: "EWS", label: "GEN-EWS" },
  { code: "OBC-NCL", label: "OBC-NCL" },
  { code: "SC", label: "SC" },
  { code: "ST", label: "ST" },
  { code: "OPEN (PWD)", label: "OPEN (PwD)" },
  { code: "OBC-NCL (PWD)", label: "OBC-NCL (PwD)" },
  { code: "EWS (PWD)", label: "EWS (PwD)" },
  { code: "SC (PWD)", label: "SC (PwD)" },
  { code: "ST (PWD)", label: "ST (PwD)" },
];

export default function AllIndiaHubPage() {
  const [section, setSection] = useState<"predictor" | "nirf" | "portals">("predictor");

  // Filter metadata
  const [indiaStates, setIndiaStates] = useState<string[]>([
    "Andhra Pradesh",
    "Assam",
    "Bihar",
    "Chandigarh",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jammu and Kashmir",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Puducherry",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
  ]);
  const [stats, setStats] = useState<any>(null);

  // Predictor form state
  const [exam, setExam] = useState<"JEE_MAIN" | "JEE_ADVANCED">("JEE_MAIN");
  const [inputMode, setInputMode] = useState<"percentile" | "crl_rank" | "category_rank">("percentile");
  const [percentile, setPercentile] = useState("98.20");
  const [rank, setRank] = useState("18000");
  const [category, setCategory] = useState("OPEN");
  const [gender, setGender] = useState<"Gender-Neutral" | "Female-Only">("Gender-Neutral");
  const [homeState, setHomeState] = useState("Maharashtra");
  const [incomeBracket, setIncomeBracket] = useState<"below_1l" | "1l_to_5l" | "above_5l">("1l_to_5l");
  const [instTypes, setInstTypes] = useState<string[]>(["NIT", "IIIT", "GFTI"]);
  const [selectedBranches, setSelectedBranches] = useState<string[]>([
    "Computer Science",
    "Artificial Intelligence",
    "Electronics and Communication",
  ]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [predData, setPredData] = useState<any>(null);
  const [choiceData, setChoiceData] = useState<any>(null);
  const [viewMode, setViewMode] = useState<"matches" | "choices">("matches");
  const [bandFilter, setBandFilter] = useState<string>("All");

  // NIRF Top 100 state
  const [nirfList, setNirfList] = useState<any[]>([]);
  const [nirfStates, setNirfStates] = useState<string[]>([]);
  const [nirfSearch, setNirfSearch] = useState("");
  const [nirfStateFilter, setNirfStateFilter] = useState("");
  const [nirfTypeFilter, setNirfTypeFilter] = useState("");

  // State Portals state
  const [portals, setPortals] = useState<any[]>([]);
  const [portalSearch, setPortalSearch] = useState("");

  const [planSession, setPlanSession] = useState<PlanSession>({ plan: "free" });
  const proActive = isProActive(planSession);

  useEffect(() => {
    const syncPlan = () => setPlanSession(getStoredPlan());
    syncPlan();
    window.addEventListener("cap_plan_updated", syncPlan);

    axios
      .get(`${API_BASE}/india/filters`)
      .then((res) => {
        if (res.data?.states?.length) setIndiaStates(res.data.states);
        if (res.data?.stats) setStats(res.data.stats);
      })
      .catch(() => undefined);

    axios
      .get(`${API_BASE}/india/nirf`)
      .then((res) => {
        setNirfList(res.data?.rankings || []);
        setNirfStates(res.data?.states || []);
      })
      .catch(() => undefined);

    axios
      .get(`${API_BASE}/india/state-portals`)
      .then((res) => setPortals(res.data?.portals || []))
      .catch(() => undefined);

    return () => window.removeEventListener("cap_plan_updated", syncPlan);
  }, []);

  const switchExam = (nextExam: "JEE_MAIN" | "JEE_ADVANCED") => {
    setExam(nextExam);
    if (nextExam === "JEE_ADVANCED") {
      setInputMode("category_rank");
      setRank("4500");
      setInstTypes(["IIT"]);
    } else {
      setInputMode("percentile");
      setInstTypes(["NIT", "IIIT", "GFTI"]);
    }
  };

  const toggleItem = (
    list: string[],
    setter: React.Dispatch<React.SetStateAction<string[]>>,
    val: string
  ) => {
    setter(list.includes(val) ? list.filter((x) => x !== val) : [...list, val]);
  };

  const buildPayload = () => {
    const payload: Record<string, unknown> = {
      exam,
      input_mode: exam === "JEE_ADVANCED" ? "category_rank" : inputMode,
      category,
      gender,
      home_state: homeState,
      income_bracket: incomeBracket,
      institute_types: exam === "JEE_ADVANCED" ? ["IIT"] : instTypes,
      branches: selectedBranches.length ? selectedBranches : null,
    };
    if (exam === "JEE_MAIN" && inputMode === "percentile") {
      const p = parseFloat(percentile);
      if (isNaN(p) || p <= 0 || p > 100) {
        throw new Error("Enter a valid JEE Main NTA Percentile (0.01 – 100).");
      }
      payload.percentile = p;
    } else {
      const r = parseInt(rank, 10);
      if (isNaN(r) || r < 1) {
        throw new Error("Enter a valid All-India / Category Rank (>= 1).");
      }
      payload.rank = r;
    }
    return payload;
  };

  const runAllIndiaSearch = async (tokenOverride?: string) => {
    setError("");
    let payload: Record<string, unknown>;
    try {
      payload = buildPayload();
    } catch (e: any) {
      setError(e.message || "Invalid input.");
      return;
    }

    setLoading(true);
    try {
      const tok = tokenOverride ?? getStoredPlan().entitlementToken;
      const headers: Record<string, string> = {};
      if (tok) headers["X-Entitlement-Token"] = tok;

      const [predRes, choiceRes] = await Promise.all([
        axios.post(`${API_BASE}/india/predict`, payload, { headers }),
        axios.post(
          `${API_BASE}/india/choice-list`,
          { ...payload, max_choices: 45 },
          { headers }
        ),
      ]);
      setPredData(predRes.data);
      setChoiceData(choiceRes.data);
      setBandFilter("All");
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Could not fetch JoSAA predictions. Please check your score input."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (predData && proActive && !predData.is_pro && planSession.entitlementToken) {
      runAllIndiaSearch(planSession.entitlementToken);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [proActive, planSession.entitlementToken]);

  const filteredMatches = useMemo(() => {
    const list: any[] = predData?.predictions || [];
    if (bandFilter === "All") return list;
    if (bandFilter === "HS") return list.filter((x) => x.quota === "HS");
    return list.filter((x) => x.band === bandFilter);
  }, [predData, bandFilter]);

  const filteredNirf = useMemo(() => {
    const q = nirfSearch.trim().toLowerCase();
    return nirfList.filter((r) => {
      if (nirfStateFilter && r.state !== nirfStateFilter) return false;
      if (nirfTypeFilter && r.institute_type !== nirfTypeFilter) return false;
      if (
        q &&
        !r.institute_name.toLowerCase().includes(q) &&
        !r.city.toLowerCase().includes(q) &&
        !r.state.toLowerCase().includes(q) &&
        !r.nirf_id.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [nirfList, nirfSearch, nirfStateFilter, nirfTypeFilter]);

  const filteredPortals = useMemo(() => {
    const q = portalSearch.trim().toLowerCase();
    if (!q) return portals;
    return portals.filter(
      (p) =>
        p.state.toLowerCase().includes(q) ||
        p.authority.toLowerCase().includes(q) ||
        p.institutes_covered.toLowerCase().includes(q) ||
        p.exams.some((ex: string) => ex.toLowerCase().includes(q))
    );
  }, [portals, portalSearch]);

  const exportJosaaCSV = () => {
    if (!proActive) {
      openUpgradeModal(
        "pro",
        "Export your All-India JoSAA / CSAB Choice Sheet CSV with CAP Pro Pass"
      );
      return;
    }
    const sourceRows: any[] =
      viewMode === "choices"
        ? choiceData?.choices || []
        : filteredMatches;
    if (!sourceRows.length) return;

    const headers = [
      "Pref_No",
      "Institute_Type",
      "Institute_Name",
      "City",
      "State",
      "Program",
      "Degree",
      "Quota",
      "Category",
      "Gender_Pool",
      "Band",
      "Opening_Rank",
      "Closing_Rank_2025",
      "NIRF_2025_Rank",
      "MoE_Net_Annual_Tuition_INR",
      "Waiver_Scheme",
    ];
    const rows = sourceRows.map((r, idx) =>
      [
        r.preference_no ?? idx + 1,
        r.institute_type,
        r.institute_name,
        r.city,
        r.state,
        r.branch,
        r.degree,
        r.quota,
        r.category,
        r.gender,
        r.band,
        r.opening_rank,
        r.closing_rank,
        r.nirf_rank ?? "",
        r.net_annual_tuition_inr ?? "",
        r.waiver_label || "",
      ]
        .map(escapeCSVCell)
        .join(",")
    );
    const csv = [headers.join(","), ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `All_India_JoSAA_${exam}_${category}_Choices.csv`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`Exported ${sourceRows.length} All-India JoSAA choices`, "success");

    const auth = getStoredAuth();
    const reqHeaders: Record<string, string> = {};
    if (auth?.token) reqHeaders.Authorization = `Bearer ${auth.token}`;
    axios
      .post(
        `${API_BASE}/audit/export`,
        {
          export_type: "all_india_josaa",
          format: "csv",
          record_count: sourceRows.length,
        },
        { headers: reqHeaders }
      )
      .catch(() => undefined);
  };

  return (
    <div className="flex-1 bg-[#F8FAFC] py-10 px-4 sm:px-6">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Page Header + Scope Switcher */}
        <div className="flex flex-col lg:flex-row justify-between items-start lg:items-end gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center gap-2 text-[11px] font-bold uppercase tracking-wider text-[#4F46E5] bg-[#EEF2FF] px-3 py-1 rounded-full">
              <Globe size={12} /> Authentic Sources: JoSAA • CSAB • MoE NIRF 2025 • 28 States
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#172554]">
              All-India Engineering Hub (IIT • NIT • IIIT • NIRF)
            </h1>
            <p className="text-xs sm:text-sm text-[#64748B]">
              {stats
                ? `${Number(stats.total_josaa_records).toLocaleString()} official JoSAA 2023–2025 cutoffs across ${stats.total_josaa_institutes} Central Institutes + Official NIRF Top 100.`
                : "Official JoSAA/CSAB 2023–2025 cutoffs, MoE NIRF 2025 rankings, and all 28 State Counselling portals."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/map?scope=india"
              className="px-3.5 py-2.5 rounded-xl bg-white hover:bg-slate-50 border border-[#E2E8F0] text-xs font-semibold text-[#172554] flex items-center gap-1.5"
            >
              <MapPin size={14} className="text-[#4F46E5]" /> All-India Map
            </Link>
            {!proActive && (
              <button
                type="button"
                onClick={() =>
                  openUpgradeModal(
                    "pro",
                    "Unlock full All-India JoSAA/CSAB Predictor, 60-Choice Sheet + Maharashtra CAP Pro"
                  )
                }
                className="bg-[#4F46E5] hover:bg-[#4338CA] text-white font-semibold text-xs px-4 py-2.5 rounded-xl flex items-center gap-1.5 cursor-pointer"
              >
                <Crown size={14} /> All-India + CAP Pro (₹199)
              </button>
            )}
          </div>
        </div>

        {/* 3-Tab Segmented Workspace Switcher */}
        <div className="bg-white p-1.5 rounded-2xl border border-[#E2E8F0] inline-flex flex-wrap gap-1">
          {[
            {
              id: "predictor",
              label: "JoSAA & CSAB Predictor (IIT/NIT/IIIT)",
              icon: Sparkles,
            },
            {
              id: "nirf",
              label: "Official NIRF 2025 Top 100",
              icon: Award,
            },
            {
              id: "portals",
              label: "All 28 States Counselling Portals",
              icon: Landmark,
            },
          ].map((t) => {
            const Icon = t.icon;
            const active = section === t.id;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setSection(t.id as any)}
                className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 transition-all cursor-pointer ${
                  active
                    ? "bg-[#172554] text-white shadow-2xs"
                    : "text-[#64748B] hover:text-[#172554]"
                }`}
              >
                <Icon size={14} /> {t.label}
              </button>
            );
          })}
        </div>

        {/* ============================================================ */}
        {/* TAB 1: JOSAA & CSAB ALL-INDIA PREDICTOR + CHOICE BUILDER     */}
        {/* ============================================================ */}
        {section === "predictor" && (
          <div className="space-y-6">
            <div className="bg-white rounded-3xl border border-[#E2E8F0] shadow-xs p-6 sm:p-8 space-y-6">
              {/* Exam Mode Switcher */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[#E2E8F0]">
                <div className="inline-flex bg-slate-100 p-1 rounded-xl border border-[#E2E8F0]">
                  <button
                    type="button"
                    onClick={() => switchExam("JEE_MAIN")}
                    className={`px-4 py-2 rounded-lg text-xs font-bold cursor-pointer ${
                      exam === "JEE_MAIN"
                        ? "bg-white text-[#172554] shadow-2xs"
                        : "text-[#64748B]"
                    }`}
                  >
                    JEE Main (32 NITs • 26 IIITs • 47 GFTIs)
                  </button>
                  <button
                    type="button"
                    onClick={() => switchExam("JEE_ADVANCED")}
                    className={`px-4 py-2 rounded-lg text-xs font-bold cursor-pointer ${
                      exam === "JEE_ADVANCED"
                        ? "bg-white text-[#172554] shadow-2xs"
                        : "text-[#64748B]"
                    }`}
                  >
                    JEE Advanced (All 23 IITs)
                  </button>
                </div>

                <div className="flex items-center gap-3 text-[11px] font-mono text-[#64748B]">
                  <a
                    href="https://josaa.nic.in"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="hover:text-[#4F46E5] inline-flex items-center gap-1"
                  >
                    josaa.nic.in <ExternalLink size={10} />
                  </a>
                  <span>•</span>
                  <a
                    href="https://csab.nic.in"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="hover:text-[#4F46E5] inline-flex items-center gap-1"
                  >
                    csab.nic.in <ExternalLink size={10} />
                  </a>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-12 gap-5">
                {/* Score / Rank Input */}
                <div className="md:col-span-4 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <label className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                      {exam === "JEE_ADVANCED" ? "JEE Adv Rank" : "JEE Main Score"}
                    </label>
                    {exam === "JEE_MAIN" && (
                      <div className="inline-flex bg-slate-100 p-0.5 rounded-lg border border-[#E2E8F0] text-[10px] font-bold">
                        {[
                          { id: "percentile", label: "%ile" },
                          { id: "crl_rank", label: "CRL" },
                          { id: "category_rank", label: "Cat Rank" },
                        ].map((m) => (
                          <button
                            key={m.id}
                            type="button"
                            onClick={() => setInputMode(m.id as any)}
                            className={`px-2 py-0.5 rounded-md cursor-pointer ${
                              inputMode === m.id
                                ? "bg-white text-[#172554] shadow-2xs"
                                : "text-[#64748B]"
                            }`}
                          >
                            {m.label}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                  <input
                    type="number"
                    step={exam === "JEE_MAIN" && inputMode === "percentile" ? "0.01" : "1"}
                    value={
                      exam === "JEE_MAIN" && inputMode === "percentile"
                        ? percentile
                        : rank
                    }
                    onChange={(e) =>
                      exam === "JEE_MAIN" && inputMode === "percentile"
                        ? setPercentile(e.target.value)
                        : setRank(e.target.value)
                    }
                    placeholder={
                      exam === "JEE_MAIN" && inputMode === "percentile"
                        ? "98.20"
                        : "4500"
                    }
                    className="w-full px-4 py-3 text-lg font-mono tabular-nums font-bold text-[#172554] bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-[#4F46E5] focus:ring-4 focus:ring-[#4F46E5]/15"
                  />
                </div>

                {/* JoSAA Category */}
                <div className="md:col-span-4 space-y-2">
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                    JoSAA Category
                  </label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-3.5 py-3.5 text-sm font-semibold text-[#1E293B] bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-[#4F46E5]"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Candidate 12th Home State (50% NIT HS Quota) */}
                <div className="md:col-span-4 space-y-2">
                  <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                    Class 12 Home State (50% NIT HS Quota)
                  </label>
                  <select
                    value={homeState}
                    onChange={(e) => setHomeState(e.target.value)}
                    className="w-full px-3.5 py-3.5 text-sm font-semibold text-[#1E293B] bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-[#4F46E5]"
                  >
                    {indiaStates.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Gender Pool, MoE Income Remission & Institute Type */}
              <div className="grid grid-cols-1 md:grid-cols-12 gap-5">
                <div className="md:col-span-4 space-y-1.5">
                  <span className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                    Seat Pool (20% Female Supernumerary)
                  </span>
                  <div className="grid grid-cols-2 gap-1.5 bg-slate-100 p-1 rounded-xl border border-[#E2E8F0]">
                    <button
                      type="button"
                      onClick={() => setGender("Gender-Neutral")}
                      className={`py-2 rounded-lg text-xs font-bold cursor-pointer ${
                        gender === "Gender-Neutral"
                          ? "bg-white text-[#172554] shadow-2xs"
                          : "text-[#64748B]"
                      }`}
                    >
                      Gender-Neutral
                    </button>
                    <button
                      type="button"
                      onClick={() => setGender("Female-Only")}
                      className={`py-2 rounded-lg text-xs font-bold cursor-pointer ${
                        gender === "Female-Only"
                          ? "bg-white text-[#172554] shadow-2xs"
                          : "text-[#64748B]"
                      }`}
                    >
                      Female (+20% Quota)
                    </button>
                  </div>
                </div>

                <div className="md:col-span-5 space-y-1.5">
                  <span className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                    Family Income (MoE IIT/NIT Fee Remission)
                  </span>
                  <div className="grid grid-cols-3 gap-1 bg-slate-100 p-1 rounded-xl border border-[#E2E8F0]">
                    {[
                      { id: "below_1l", label: "< ₹1L (100% Off)" },
                      { id: "1l_to_5l", label: "₹1–5L (67% Off)" },
                      { id: "above_5l", label: "> ₹5 Lakh" },
                    ].map((inc) => (
                      <button
                        key={inc.id}
                        type="button"
                        onClick={() => setIncomeBracket(inc.id as any)}
                        className={`py-2 rounded-lg text-[11px] font-bold cursor-pointer ${
                          incomeBracket === inc.id
                            ? "bg-[#4F46E5] text-white"
                            : "text-[#64748B]"
                        }`}
                      >
                        {inc.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="md:col-span-3 space-y-1.5">
                  <span className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                    Institute Types
                  </span>
                  {exam === "JEE_ADVANCED" ? (
                    <div className="py-2.5 px-3.5 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-bold border border-[#4F46E5]/20">
                      All 23 IITs Active
                    </div>
                  ) : (
                    <div className="flex gap-1.5">
                      {["NIT", "IIIT", "GFTI"].map((t) => {
                        const active = instTypes.includes(t);
                        return (
                          <button
                            key={t}
                            type="button"
                            onClick={() => toggleItem(instTypes, setInstTypes, t)}
                            className={`flex-1 py-2 rounded-xl text-xs font-bold border cursor-pointer ${
                              active
                                ? "bg-[#172554] text-white border-[#172554]"
                                : "bg-white text-[#64748B] border-[#E2E8F0]"
                            }`}
                          >
                            {t}
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>

              {/* Popular Branches */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#64748B] flex items-center gap-1.5">
                    <BookOpen size={12} className="text-[#4F46E5]" /> Program Filter{" "}
                    <span className="normal-case font-medium">
                      ({selectedBranches.length ? `${selectedBranches.length} selected` : "all branches"})
                    </span>
                  </span>
                  {selectedBranches.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setSelectedBranches([])}
                      className="text-[11px] font-semibold text-[#4F46E5] hover:underline cursor-pointer"
                    >
                      All Branches
                    </button>
                  )}
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {POPULAR_INDIA_BRANCHES.map((b) => {
                    const active = selectedBranches.includes(b);
                    return (
                      <button
                        key={b}
                        type="button"
                        onClick={() =>
                          toggleItem(selectedBranches, setSelectedBranches, b)
                        }
                        className={`px-3 py-1.5 rounded-full text-xs font-semibold border cursor-pointer ${
                          active
                            ? "bg-[#EEF2FF] text-[#4F46E5] border-[#4F46E5]/40"
                            : "bg-[#F8FAFC] text-[#1E293B] border-[#E2E8F0]"
                        }`}
                      >
                        {b}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="pt-3 border-t border-[#E2E8F0] flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
                <span className="text-xs text-[#64748B]">
                  Uses official JoSAA 2023–2025 Opening &amp; Closing Ranks and MoE statutory fee remission rules.
                </span>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => runAllIndiaSearch()}
                  className="px-7 py-3.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] disabled:bg-slate-300 text-white font-bold text-sm inline-flex items-center justify-center gap-2 cursor-pointer shrink-0"
                >
                  {loading ? (
                    <RefreshCw size={16} className="animate-spin" />
                  ) : (
                    <Sparkles size={16} />
                  )}
                  {loading ? "Scanning All-India Cutoffs..." : "Predict IIT / NIT / IIIT Seats"}
                </button>
              </div>

              {error && (
                <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold">
                  {error}
                </div>
              )}
            </div>

            {/* Prediction & Choice-Sheet Output */}
            {predData && (
              <div className="space-y-6">
                {/* KPI Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="bg-[#172554] text-white rounded-2xl p-5">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                      All-India Matches
                    </div>
                    <div className="text-3xl font-extrabold font-mono tabular-nums mt-1">
                      {predData.summary.total_matches}
                    </div>
                    <div className="text-[11px] text-slate-300 mt-1 font-mono">
                      {predData.student.rank_basis_label}: #
                      {Number(predData.student.effective_comparison_rank).toLocaleString()}
                      {predData.student.estimated_crl_rank &&
                        !predData.student.category.startsWith("OPEN") &&
                        ` (CRL ~#${Number(predData.student.estimated_crl_rank).toLocaleString()})`}
                    </div>
                  </div>

                  <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                      Safe &amp; Target Seats
                    </div>
                    <div className="text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1">
                      {predData.summary.safe_count + predData.summary.target_count}
                    </div>
                    <div className="text-[11px] text-[#64748B] mt-1">
                      {predData.summary.safe_count} Safe • {predData.summary.target_count} Target •{" "}
                      {predData.summary.dream_count} Dream
                    </div>
                  </div>

                  <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[#4F46E5]">
                      50% Home-State Quota
                    </div>
                    <div className="text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1">
                      {predData.summary.home_state_quota_matches}
                    </div>
                    <div className="text-[11px] text-[#64748B] mt-1">
                      Home State: {predData.student.home_state}
                    </div>
                  </div>

                  <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                      Female Supernumerary
                    </div>
                    <div className="text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1">
                      {predData.summary.female_supernumerary_matches}
                    </div>
                    <div className="text-[11px] text-[#64748B] mt-1">
                      20% supernumerary pool seats
                    </div>
                  </div>
                </div>

                {/* Toolbar: Matches vs Ordered JoSAA Choice List + Band Filter + Export */}
                <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setViewMode("matches")}
                      className={`px-3.5 py-2 rounded-xl text-xs font-bold cursor-pointer ${
                        viewMode === "matches"
                          ? "bg-[#172554] text-white"
                          : "bg-[#F8FAFC] text-[#64748B]"
                      }`}
                    >
                      Matched Courses ({predData.predictions.length})
                    </button>
                    <button
                      type="button"
                      onClick={() => setViewMode("choices")}
                      className={`px-3.5 py-2 rounded-xl text-xs font-bold flex items-center gap-1.5 cursor-pointer ${
                        viewMode === "choices"
                          ? "bg-[#4F46E5] text-white"
                          : "bg-[#EEF2FF] text-[#4F46E5]"
                      }`}
                    >
                      <ListOrdered size={13} /> JoSAA Choice Order (
                      {choiceData?.total_generated || 0})
                    </button>

                    {viewMode === "matches" && (
                      <div className="flex flex-wrap gap-1 ml-1">
                        {["All", "Safe", "Target", "Dream", "HS"].map((bf) => (
                          <button
                            key={bf}
                            type="button"
                            onClick={() => setBandFilter(bf)}
                            className={`px-2.5 py-1.5 rounded-lg text-[11px] font-semibold cursor-pointer ${
                              bandFilter === bf
                                ? "bg-[#EEF2FF] text-[#4F46E5]"
                                : "text-[#64748B] hover:text-[#172554]"
                            }`}
                          >
                            {bf === "HS" ? "Home State (HS)" : bf}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={exportJosaaCSV}
                    className="px-3.5 py-2 rounded-xl bg-white hover:bg-slate-50 border border-[#E2E8F0] text-xs font-semibold text-[#172554] flex items-center gap-1.5 cursor-pointer"
                  >
                    {!proActive && <Lock size={12} className="text-[#4F46E5]" />}
                    <FileSpreadsheet size={14} className="text-emerald-600" /> Export JoSAA CSV
                  </button>
                </div>

                {/* Cards List */}
                <div className="space-y-3.5">
                  {(viewMode === "choices"
                    ? choiceData?.choices || []
                    : filteredMatches
                  ).map((m: any, idx: number) => {
                    const badgeStyle =
                      m.band === "Safe"
                        ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                        : m.band === "Target"
                        ? "bg-[#EEF2FF] text-[#4F46E5] border-[#4F46E5]/20"
                        : "bg-rose-50 text-rose-700 border-rose-200";
                    return (
                      <div
                        key={`${m.institute_code}-${m.branch}-${m.quota}-${idx}`}
                        className="bg-white rounded-2xl border border-[#E2E8F0] hover:border-[#4F46E5]/40 p-5 flex flex-col lg:flex-row justify-between items-start lg:items-center gap-5 transition-all"
                      >
                        <div className="space-y-2 flex-1 min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            {viewMode === "choices" && (
                              <span className="font-mono text-xs font-extrabold px-2 py-0.5 rounded bg-[#172554] text-white">
                                #{String(m.preference_no).padStart(2, "0")}
                              </span>
                            )}
                            <span
                              className={`text-xs font-bold px-2.5 py-0.5 rounded-md border ${badgeStyle}`}
                            >
                              {m.band}
                            </span>
                            <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-[#F8FAFC] text-[#172554] border border-[#E2E8F0]">
                              {m.institute_type}
                            </span>
                            <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-[#EEF2FF] text-[#4F46E5]">
                              {m.quota === "HS"
                                ? "Home State (50%)"
                                : m.quota === "OS"
                                ? "Other State (50%)"
                                : "All-India (AI)"}
                            </span>
                            {m.gender === "Female-Only" && (
                              <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                                20% Female Pool
                              </span>
                            )}
                            {m.nirf_rank && (
                              <a
                                href={m.nirf_pdf_url || "https://www.nirfindia.org"}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-[#172554] text-white inline-flex items-center gap-1"
                                title="Open official MoE NIRF 2025 PDF report"
                              >
                                NIRF #{m.nirf_rank} <ExternalLink size={9} />
                              </a>
                            )}
                          </div>

                          <div className="text-base sm:text-lg font-bold text-[#172554] leading-snug">
                            {m.institute_name}
                          </div>

                          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
                            <span className="font-semibold text-[#4F46E5]">
                              {m.branch}
                            </span>
                            <span className="text-[#64748B]">({m.degree})</span>
                            <span className="text-[#64748B] flex items-center gap-1">
                              <MapPin size={12} className="text-[#4F46E5]" /> {m.city},{" "}
                              {m.state}
                            </span>
                            {m.net_annual_tuition_inr !== null && (
                              <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                                Tuition: ₹{(m.net_annual_tuition_inr / 1000).toFixed(0)}k/yr
                                {m.four_year_tuition_saved_inr > 0 &&
                                  ` (Saves ₹${(
                                    m.four_year_tuition_saved_inr / 100000
                                  ).toFixed(2)}L)`}
                              </span>
                            )}
                          </div>

                          {Array.isArray(m.history) && m.history.length > 0 && (
                            <div className="flex flex-wrap items-center gap-2 pt-0.5">
                              <span className="text-[11px] font-semibold text-[#64748B]">
                                JoSAA Closing:
                              </span>
                              {m.history.map((h: any) => (
                                <span
                                  key={h.year}
                                  className="text-[11px] font-mono bg-[#F8FAFC] border border-[#E2E8F0] px-2 py-0.5 rounded text-[#1E293B]"
                                >
                                  <strong>{h.year}</strong> R{h.round}: #
                                  {Number(h.closing_rank).toLocaleString()}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>

                        <div className="grid grid-cols-2 gap-2.5 w-full lg:w-auto shrink-0 border-t lg:border-t-0 pt-3 lg:pt-0 border-[#E2E8F0]">
                          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-3.5 py-2.5 text-right">
                            <div className="text-[10px] font-bold uppercase text-[#64748B]">
                              {m.year} R{m.round} Closing
                            </div>
                            <div className="text-base font-extrabold font-mono text-[#172554]">
                              #{Number(m.closing_rank).toLocaleString()}
                            </div>
                            <div className="text-[11px] font-mono text-[#64748B]">
                              OR: #{Number(m.opening_rank).toLocaleString()}
                            </div>
                          </div>

                          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-3.5 py-2.5 text-right">
                            <div className="text-[10px] font-bold uppercase text-[#64748B]">
                              R1 &rarr; R{m.round} Shift
                            </div>
                            <div className="text-base font-extrabold font-mono text-[#4F46E5]">
                              +{Number(m.round_relaxation_ranks).toLocaleString()}
                            </div>
                            <div
                              className={`text-[11px] font-mono font-semibold ${
                                m.margin_ranks >= 0
                                  ? "text-emerald-600"
                                  : "text-rose-600"
                              }`}
                            >
                              {m.margin_ranks >= 0 ? "+" : ""}
                              {Number(m.margin_ranks).toLocaleString()} margin
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })}

                  {/* Locked Teaser Cards + Pro Unlock Banner */}
                  {!proActive && predData.summary.locked_count > 0 && (
                    <div className="space-y-3 pt-2">
                      {(predData.locked_teasers || []).map((t: any, i: number) => (
                        <div
                          key={`india-teaser-${i}`}
                          onClick={() =>
                            openUpgradeModal(
                              "pro",
                              `Unlock all ${predData.summary.total_matches} All-India JoSAA matches & 60-Choice Preference Sheet`
                            )
                          }
                          className="bg-white/85 hover:bg-white rounded-2xl p-4 sm:p-5 border border-[#E2E8F0] hover:border-[#4F46E5]/40 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 cursor-pointer transition-all"
                        >
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="inline-flex items-center gap-1 text-[11px] font-bold px-2.5 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5]">
                                <Lock size={11} /> {t.band} • {t.institute_type} ({t.quota})
                              </span>
                              <span className="text-xs font-semibold text-[#172554]">
                                {t.city}, {t.state} • {t.branch}
                              </span>
                              {t.nirf_rank && (
                                <span className="text-[11px] font-mono font-bold bg-[#172554] text-white px-2 py-0.5 rounded">
                                  NIRF #{t.nirf_rank}
                                </span>
                              )}
                            </div>
                            <div className="text-sm font-bold text-slate-400 select-none blur-[4px]">
                              National Institute of Technology • Official JoSAA Program
                            </div>
                          </div>
                          <span className="text-xs font-mono font-bold text-[#4F46E5] bg-[#EEF2FF] px-3.5 py-2 rounded-xl shrink-0">
                            Closes #{Number(t.closing_rank).toLocaleString()} • Unlock &rarr;
                          </span>
                        </div>
                      ))}

                      <div className="bg-[#172554] text-white rounded-3xl p-7 sm:p-8 text-center space-y-4">
                        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-[#C7D2FE] text-xs font-bold">
                          <Lock size={13} /> +{predData.summary.locked_count} More IIT / NIT / IIIT Courses Locked
                        </div>
                        <h3 className="text-xl sm:text-2xl font-extrabold">
                          Unlock All {predData.summary.total_matches} All-India Matches &amp; JoSAA Choice Sheet
                        </h3>
                        <p className="text-xs sm:text-sm text-slate-300 max-w-xl mx-auto">
                          One pass (<strong className="font-mono text-white">₹199</strong> via GPay{" "}
                          <strong className="font-mono text-white">{GPAY_NUMBER}</strong>) unlocks BOTH All-India JoSAA/CSAB AND Maharashtra MHT-CET CAP Pro tools for the entire 2026 season.
                        </p>
                        <button
                          type="button"
                          onClick={() =>
                            openUpgradeModal(
                              "pro",
                              `Unlock all ${predData.summary.total_matches} All-India JoSAA matches & Choice Sheet`
                            )
                          }
                          className="bg-[#4F46E5] hover:bg-[#4338CA] text-white font-bold text-sm px-7 py-3.5 rounded-xl inline-flex items-center gap-2 cursor-pointer"
                        >
                          <Crown size={16} /> Unlock All-India + CAP Pro — ₹199
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ============================================================ */}
        {/* TAB 2: OFFICIAL MOE NIRF 2025 TOP 100 ENGINEERING INDIA      */}
        {/* ============================================================ */}
        {section === "nirf" && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 flex flex-col md:flex-row items-stretch md:items-center justify-between gap-4">
              <div className="relative flex-1">
                <Search
                  size={16}
                  className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <input
                  type="text"
                  value={nirfSearch}
                  onChange={(e) => setNirfSearch(e.target.value)}
                  placeholder="Search NIRF Top 100 by college, city, state, or IR-E ID..."
                  className="w-full pl-10 pr-4 py-2.5 text-sm bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl focus:outline-none focus:border-[#4F46E5]"
                />
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <select
                  value={nirfStateFilter}
                  onChange={(e) => setNirfStateFilter(e.target.value)}
                  className="px-3.5 py-2.5 text-xs font-semibold text-[#172554] bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl"
                >
                  <option value="">All Indian States ({nirfStates.length})</option>
                  {nirfStates.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>

                <select
                  value={nirfTypeFilter}
                  onChange={(e) => setNirfTypeFilter(e.target.value)}
                  className="px-3.5 py-2.5 text-xs font-semibold text-[#172554] bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl"
                >
                  <option value="">All Institute Types</option>
                  <option value="IIT">IITs</option>
                  <option value="NIT">NITs</option>
                  <option value="IIIT">IIITs</option>
                  <option value="GFTI">Universities &amp; Private</option>
                </select>

                <a
                  href="https://www.nirfindia.org/Rankings/2025/EngineeringRanking.html"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="px-3.5 py-2.5 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-bold inline-flex items-center gap-1.5"
                >
                  Official nirfindia.org <ExternalLink size={12} />
                </a>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-[#E2E8F0] overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse min-w-[740px]">
                  <thead>
                    <tr className="bg-[#172554] text-white text-[11px] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4 w-24">NIRF #</th>
                      <th className="py-3.5 px-4">Institution &amp; Official ID</th>
                      <th className="py-3.5 px-4">City &amp; State</th>
                      <th className="py-3.5 px-4 text-right">MoE Score</th>
                      <th className="py-3.5 px-4 text-right">Submitted Data PDF</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E2E8F0] text-xs">
                    {filteredNirf.map((r) => (
                      <tr
                        key={r.nirf_id}
                        className="hover:bg-[#F8FAFC] transition-colors"
                      >
                        <td className="py-3.5 px-4 font-mono font-extrabold text-sm text-[#172554]">
                          #{r.nirf_rank}
                        </td>
                        <td className="py-3.5 px-4">
                          <div className="font-bold text-[#172554] text-sm">
                            {r.institute_name}
                          </div>
                          <div className="text-[11px] font-mono text-[#64748B] mt-0.5">
                            {r.nirf_id} • {r.institute_type}
                          </div>
                        </td>
                        <td className="py-3.5 px-4 text-[#1E293B] font-medium">
                          {r.city},{" "}
                          <span className="font-semibold text-[#4F46E5]">
                            {r.state}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-right font-mono font-bold text-[#172554]">
                          {Number(r.nirf_score).toFixed(2)}
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <a
                            href={r.pdf_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#EEF2FF] hover:bg-[#E0E7FF] text-[#4F46E5] font-semibold"
                          >
                            <FileText size={12} /> MoE PDF{" "}
                            <ExternalLink size={10} />
                          </a>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ============================================================ */}
        {/* TAB 3: ALL 28 STATES & NATIONAL COUNSELLING PORTALS HUB      */}
        {/* ============================================================ */}
        {section === "portals" && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4">
              <div className="relative flex-1">
                <Search
                  size={16}
                  className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <input
                  type="text"
                  value={portalSearch}
                  onChange={(e) => setPortalSearch(e.target.value)}
                  placeholder="Search by State (e.g. Karnataka, Delhi, Tamil Nadu, UP, Bengal) or Exam (JEE, KCET, TNEA, WBJEE)..."
                  className="w-full pl-10 pr-4 py-2.5 text-sm bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl focus:outline-none focus:border-[#4F46E5]"
                />
              </div>
              <a
                href="https://scholarships.gov.in"
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2.5 rounded-xl bg-[#172554] text-white text-xs font-bold inline-flex items-center justify-center gap-1.5 shrink-0"
              >
                National Scholarship Portal (NSP) <ExternalLink size={12} />
              </a>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {filteredPortals.map((p) => (
                <div
                  key={p.id}
                  className="bg-white rounded-2xl border border-[#E2E8F0] p-5 flex flex-col justify-between gap-4"
                >
                  <div className="space-y-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full ${
                          p.scope === "National"
                            ? "bg-[#172554] text-white"
                            : "bg-[#EEF2FF] text-[#4F46E5]"
                        }`}
                      >
                        {p.state}
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {p.exams.map((ex: string) => (
                          <span
                            key={ex}
                            className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-[#F8FAFC] border border-[#E2E8F0] text-[#1E293B]"
                          >
                            {ex}
                          </span>
                        ))}
                      </div>
                    </div>

                    <h3 className="text-base font-bold text-[#172554]">
                      {p.authority}
                    </h3>
                    <p className="text-xs text-[#64748B] leading-relaxed">
                      {p.institutes_covered}
                    </p>

                    <div className="flex flex-wrap gap-1.5 pt-0.5">
                      {p.quotas.map((q: string) => (
                        <span
                          key={q}
                          className="text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-100 text-[#1E293B]"
                        >
                          {q}
                        </span>
                      ))}
                    </div>

                    <div className="p-2.5 rounded-xl bg-emerald-50/70 border border-emerald-200/80 text-[11px] text-emerald-900 flex items-start gap-2">
                      <CheckCircle2 size={13} className="shrink-0 mt-0.5 text-emerald-700" />
                      <span>{p.fee_waiver_note}</span>
                    </div>
                  </div>

                  <div className="pt-3 border-t border-[#E2E8F0] flex flex-wrap items-center justify-between gap-2">
                    <a
                      href={p.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-bold text-[#4F46E5] hover:underline inline-flex items-center gap-1"
                    >
                      <Globe size={13} /> Official Counselling Portal{" "}
                      <ExternalLink size={11} />
                    </a>
                    <a
                      href={p.scholarship_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[11px] font-semibold text-[#64748B] hover:text-[#172554] inline-flex items-center gap-1"
                    >
                      <ShieldCheck size={12} /> Fee Waiver Portal{" "}
                      <ExternalLink size={10} />
                    </a>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
