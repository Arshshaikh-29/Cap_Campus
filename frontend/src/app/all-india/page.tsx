"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import axios from "axios";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Award,
  BookOpen,
  CheckCircle2,
  Crown,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  GitCompare,
  Globe,
  Landmark,
  ListOrdered,
  Lock,
  MapPin,
  Plus,
  Radar,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wand2,
  X,
} from "lucide-react";
import { showToast } from "@/components/ui/ToastProvider";
import { TrustBar } from "@/components/ui/Primitives";
import { getStoredAuth } from "@/lib/auth";
import {
  GPAY_NUMBER,
  PlanSession,
  escapeCSVCell,
  getEntitlementHeaders,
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

type HubSection = "predictor" | "drops" | "compare" | "nirf" | "portals";

export default function AllIndiaHubPage() {
  const [section, setSection] = useState<HubSection>("predictor");

  // Shared metadata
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
  const [allInstitutes, setAllInstitutes] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);

  // Predictor & Choice Builder state
  const [exam, setExam] = useState<"JEE_MAIN" | "JEE_ADVANCED">("JEE_MAIN");
  const [inputMode, setInputMode] = useState<
    "percentile" | "crl_rank" | "category_rank"
  >("percentile");
  const [percentile, setPercentile] = useState("98.20");
  const [rank, setRank] = useState("18000");
  const [category, setCategory] = useState("OPEN");
  const [gender, setGender] = useState<"Gender-Neutral" | "Female-Only">(
    "Gender-Neutral"
  );
  const [homeState, setHomeState] = useState("Maharashtra");
  const [incomeBracket, setIncomeBracket] = useState<
    "below_1l" | "1l_to_5l" | "above_5l"
  >("1l_to_5l");
  const [instTypes, setInstTypes] = useState<string[]>(["NIT", "IIIT", "GFTI"]);
  const [selectedBranches, setSelectedBranches] = useState<string[]>([
    "Computer Science",
    "Artificial Intelligence",
    "Electronics and Communication",
  ]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [predData, setPredData] = useState<any>(null);
  const [editableChoices, setEditableChoices] = useState<any[]>([]);
  const [choiceLockedCount, setChoiceLockedCount] = useState(0);
  const [choiceTotalGenerated, setChoiceTotalGenerated] = useState(0);
  const [viewMode, setViewMode] = useState<"matches" | "choices">("matches");
  const [bandFilter, setBandFilter] = useState<string>("All");

  // JoSAA Choice Mistake Auditor state
  const [auditingChoices, setAuditingChoices] = useState(false);
  const [josaaAudit, setJosaaAudit] = useState<any>(null);

  // Round 1 -> Round 6 & CSAB Drop Radar state
  const [dropsLoading, setDropsLoading] = useState(false);
  const [dropsData, setDropsData] = useState<any>(null);
  const [dropsTab, setDropsTab] = useState<"unlocks" | "csab">("unlocks");

  // All-India Compare state
  const [compareSearch, setCompareSearch] = useState("");
  const [selectedCompareInsts, setSelectedCompareInsts] = useState<any[]>([]);
  const [compareLoading, setCompareLoading] = useState(false);
  const [compareData, setCompareData] = useState<any>(null);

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
  const maxCompareSlots = proActive ? 4 : 2;

  useEffect(() => {
    const syncPlan = () => setPlanSession(getStoredPlan());
    syncPlan();
    window.addEventListener("cap_plan_updated", syncPlan);

    axios
      .get(`${API_BASE}/india/filters`)
      .then((res) => {
        if (res.data?.states?.length) setIndiaStates(res.data.states);
        if (res.data?.institutes?.length) setAllInstitutes(res.data.institutes);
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

  const liveEstCrl = useMemo(() => {
    if (exam !== "JEE_MAIN" || inputMode !== "percentile") return null;
    const p = parseFloat(percentile);
    if (isNaN(p) || p <= 0 || p > 100) return null;
    if (p >= 99.9994) return 1;
    return Math.max(1, Math.round(((100 - p) / 100) * 1475103));
  }, [exam, inputMode, percentile]);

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

  const runJosaaChoiceAudit = async (
    targetList?: any[],
    tokenOverride?: string
  ) => {
    const list = targetList ?? editableChoices;
    if (!list.length) return;
    setAuditingChoices(true);
    try {
      const base = buildPayload();
      const headers = getEntitlementHeaders(tokenOverride);
      const res = await axios.post(
        `${API_BASE}/india/audit-choices`,
        {
          ...base,
          choices: list.slice(0, 80).map((c) => ({
            institute_code: c.institute_code,
            branch: c.branch,
            degree: c.degree || null,
            quota: c.quota || null,
          })),
        },
        { headers }
      );
      setJosaaAudit(res.data);
    } catch {
      showToast("Could not audit JoSAA preference order.", "error");
    } finally {
      setAuditingChoices(false);
    }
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
    setJosaaAudit(null);
    try {
      const headers = getEntitlementHeaders(tokenOverride);

      const [predRes, choiceRes] = await Promise.all([
        axios.post(`${API_BASE}/india/predict`, payload, { headers }),
        axios.post(
          `${API_BASE}/india/choice-list`,
          { ...payload, max_choices: 45 },
          { headers }
        ),
      ]);
      setPredData(predRes.data);
      const nextChoices = choiceRes.data?.choices || [];
      setEditableChoices(nextChoices);
      setChoiceLockedCount(Number(choiceRes.data?.locked_choices_count || 0));
      setChoiceTotalGenerated(Number(choiceRes.data?.total_generated || nextChoices.length));
      setBandFilter("All");
      if (nextChoices.length > 0) {
        runJosaaChoiceAudit(nextChoices, tokenOverride);
      }
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "Could not fetch JoSAA predictions. Please check your score input."
      );
    } finally {
      setLoading(false);
    }
  };

  const runDropRadar = async (tokenOverride?: string) => {
    setError("");
    let payload: Record<string, unknown>;
    try {
      payload = buildPayload();
    } catch (e: any) {
      setError(e.message || "Invalid input.");
      return;
    }
    setDropsLoading(true);
    try {
      const headers = getEntitlementHeaders(tokenOverride);
      const res = await axios.post(`${API_BASE}/india/round-drops`, payload, {
        headers,
      });
      setDropsData(res.data);
    } catch (err: any) {
      showToast(
        err?.response?.data?.detail || "Could not scan R1→R6 cutoff drops.",
        "error"
      );
    } finally {
      setDropsLoading(false);
    }
  };

  useEffect(() => {
    if (proActive && planSession.entitlementToken) {
      if (predData && !predData.is_pro) {
        runAllIndiaSearch(planSession.entitlementToken);
      }
      if (dropsData && !dropsData.is_pro) {
        runDropRadar(planSession.entitlementToken);
      }
    } else if (!proActive) {
      if (predData?.is_pro) {
        runAllIndiaSearch();
      }
      if (dropsData?.is_pro) {
        runDropRadar();
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [proActive, planSession.entitlementToken]);

  const moveChoice = (index: number, delta: number) => {
    const target = index + delta;
    if (target < 0 || target >= editableChoices.length) return;
    const copy = [...editableChoices];
    const [item] = copy.splice(index, 1);
    copy.splice(target, 0, item);
    const updated = copy.map((c, idx) => ({ ...c, preference_no: idx + 1 }));
    setEditableChoices(updated);
    runJosaaChoiceAudit(updated);
  };

  const removeChoice = (index: number) => {
    const updated = editableChoices
      .filter((_, i) => i !== index)
      .map((c, idx) => ({ ...c, preference_no: idx + 1 }));
    setEditableChoices(updated);
    if (updated.length > 0) runJosaaChoiceAudit(updated);
  };

  const applyJosaaAutoFix = () => {
    if (!proActive || !josaaAudit?.is_pro) {
      openUpgradeModal(
        "pro",
        "Auto-fix fatal JoSAA preference ordering blunders with CAP Pro Pass"
      );
      return;
    }
    if (josaaAudit?.optimized_choices?.length) {
      setEditableChoices(josaaAudit.optimized_choices);
      runJosaaChoiceAudit(josaaAudit.optimized_choices);
      showToast("Applied optimal JoSAA closing-rank preference order!", "success");
    }
  };

  // Compare helpers
  const compareSuggestions = useMemo(() => {
    const q = compareSearch.trim().toLowerCase();
    if (q.length < 2) return [];
    return allInstitutes
      .filter(
        (inst) =>
          inst.name.toLowerCase().includes(q) ||
          inst.city.toLowerCase().includes(q) ||
          inst.state.toLowerCase().includes(q) ||
          inst.code.toLowerCase().includes(q)
      )
      .slice(0, 8);
  }, [allInstitutes, compareSearch]);

  const addCompareInst = (inst: any) => {
    if (selectedCompareInsts.some((x) => x.code === inst.code)) {
      setCompareSearch("");
      return;
    }
    if (selectedCompareInsts.length >= maxCompareSlots) {
      if (!proActive) {
        openUpgradeModal(
          "pro",
          "Compare up to 4 IITs, NITs, or IIITs side-by-side with CAP Pro Pass"
        );
      }
      setCompareSearch("");
      return;
    }
    setSelectedCompareInsts([...selectedCompareInsts, inst]);
    setCompareSearch("");
  };

  const runIndiaCompare = async (overrideInsts?: any[]) => {
    const target = overrideInsts ?? selectedCompareInsts;
    if (!target.length) return;
    setCompareLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/india/compare`, {
        institute_codes: target.map((i) => i.code),
        category,
        gender,
        income_bracket: incomeBracket,
        year: 2025,
      });
      setCompareData(res.data);
    } catch {
      showToast("Could not load side-by-side JoSAA comparison.", "error");
    } finally {
      setCompareLoading(false);
    }
  };

  const loadComparePreset = (type: "IIT" | "NIT") => {
    const pool = allInstitutes.filter((i) => i.institute_type === type);
    const picked = pool.slice(0, maxCompareSlots);
    if (picked.length > 0) {
      setSelectedCompareInsts(picked);
      runIndiaCompare(picked);
    }
  };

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
      viewMode === "choices" ? editableChoices : filteredMatches;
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
    <div className="flex-1 bg-[#F8FAFC] py-6 sm:py-9 px-4 sm:px-6 animate-fade-in">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Page Header */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end gap-3">
          <div className="space-y-1">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#172554]">
              All-India Engineering Hub
            </h1>
            <p className="text-xs sm:text-sm text-[#64748B]">
              {stats
                ? `${Number(stats.total_josaa_records).toLocaleString()} official JoSAA cutoffs across ${stats.total_josaa_institutes} IITs, NITs, IIITs & GFTIs + NIRF Top 100.`
                : "Official JoSAA/CSAB cutoffs, R1→R6 Drop Radar, Compare & 28 State Portals."}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/map?scope=india"
              className="px-3.5 py-2 rounded-xl bg-white hover:bg-slate-50 border border-[#E2E8F0] text-xs font-semibold text-[#172554] flex items-center gap-1.5"
            >
              <MapPin size={14} className="text-[#4F46E5]" /> India Map
            </Link>
            {!proActive && (
              <button
                type="button"
                onClick={() =>
                  openUpgradeModal(
                    "pro",
                    "Unlock full All-India JoSAA/CSAB Predictor, 60-Choice Auditor, Drop Radar + CAP Pro"
                  )
                }
                className="bg-[#4F46E5] hover:bg-[#4338CA] text-white font-semibold text-xs px-4 py-2 rounded-xl flex items-center gap-1.5 cursor-pointer"
              >
                <Crown size={14} /> Unlock Pro • ₹199
              </button>
            )}
          </div>
        </div>

        {/* 5-Tab Segmented Workspace Rail */}
        <div className="overflow-x-auto no-scrollbar -mx-4 px-4 sm:mx-0 sm:px-0">
          <div className="surface-card p-1.5 rounded-2xl inline-flex items-center gap-1 min-w-max">
            {[
              {
                id: "predictor",
                label: "Predictor & Choice Auditor",
                icon: Sparkles,
              },
              {
                id: "drops",
                label: "R1→R6 & CSAB Radar",
                icon: Radar,
              },
              {
                id: "compare",
                label: "Compare IIT / NIT",
                icon: GitCompare,
              },
              {
                id: "nirf",
                label: "NIRF 2025 Top 100",
                icon: Award,
              },
              {
                id: "portals",
                label: "28 State Portals",
                icon: Landmark,
              },
            ].map((t) => {
              const Icon = t.icon;
              const active = section === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setSection(t.id as HubSection)}
                  className={`relative px-3.5 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 transition-colors cursor-pointer ${
                    active
                      ? "text-white"
                      : "text-[#64748B] hover:text-[#172554] hover:bg-[#F8FAFC]"
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="india-hub-tab"
                      transition={{ type: "spring", stiffness: 450, damping: 34 }}
                      className="absolute inset-0 rounded-xl bg-[#172554] shadow-2xs"
                    />
                  )}
                  <Icon size={14} className="relative z-10" />
                  <span className="relative z-10">{t.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* ============================================================ */}
        {/* SHARED PROFILE INPUT CARD FOR PREDICTOR & R1->R6 DROP RADAR  */}
        {/* ============================================================ */}
        {(section === "predictor" || section === "drops") && (
          <div className="surface-card rounded-2xl p-4 sm:p-6 lg:p-8 space-y-6">
            {/* Exam Mode + Quick Presets */}
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 pb-4 border-b border-[#E2E8F0]">
              <div className="grid grid-cols-2 sm:inline-flex bg-[#F8FAFC] p-1 rounded-xl border border-[#E2E8F0]">
                <button
                  type="button"
                  onClick={() => switchExam("JEE_MAIN")}
                  className={`relative px-3 sm:px-3.5 py-2 rounded-lg text-[11px] sm:text-xs font-bold cursor-pointer transition-colors ${
                    exam === "JEE_MAIN"
                      ? "text-white"
                      : "text-[#64748B] hover:text-[#172554]"
                  }`}
                >
                  {exam === "JEE_MAIN" && (
                    <motion.span
                      layoutId="india-exam-pill"
                      transition={{ type: "spring", stiffness: 450, damping: 34 }}
                      className="absolute inset-0 rounded-lg bg-[#172554] shadow-2xs"
                    />
                  )}
                  <span className="relative z-10">JEE Main (NIT • IIIT • GFTI)</span>
                </button>
                <button
                  type="button"
                  onClick={() => switchExam("JEE_ADVANCED")}
                  className={`relative px-3 sm:px-3.5 py-2 rounded-lg text-[11px] sm:text-xs font-bold cursor-pointer transition-colors ${
                    exam === "JEE_ADVANCED"
                      ? "text-white"
                      : "text-[#64748B] hover:text-[#172554]"
                  }`}
                >
                  {exam === "JEE_ADVANCED" && (
                    <motion.span
                      layoutId="india-exam-pill"
                      transition={{ type: "spring", stiffness: 450, damping: 34 }}
                      className="absolute inset-0 rounded-lg bg-[#172554] shadow-2xs"
                    />
                  )}
                  <span className="relative z-10">JEE Advanced (23 IITs)</span>
                </button>
              </div>

              <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                <span className="font-semibold text-[#64748B] mr-1">Quick presets:</span>
                {exam === "JEE_MAIN" ? (
                  <>
                    {["99.40", "98.20", "96.50", "93.50"].map((p) => (
                      <button
                        key={p}
                        type="button"
                        onClick={() => {
                          setInputMode("percentile");
                          setPercentile(p);
                        }}
                        className={`font-mono px-2.5 py-1 rounded-full border cursor-pointer ${
                          inputMode === "percentile" && percentile === p
                            ? "bg-[#4F46E5] text-white border-[#4F46E5] font-bold"
                            : "bg-[#F8FAFC] text-[#1E293B] border-[#E2E8F0] hover:border-slate-300"
                        }`}
                      >
                        {p}%ile
                      </button>
                    ))}
                  </>
                ) : (
                  <>
                    {["850", "2500", "6000", "11000"].map((r) => (
                      <button
                        key={r}
                        type="button"
                        onClick={() => setRank(r)}
                        className={`font-mono px-2.5 py-1 rounded-full border cursor-pointer ${
                          rank === r
                            ? "bg-[#4F46E5] text-white border-[#4F46E5] font-bold"
                            : "bg-[#F8FAFC] text-[#1E293B] border-[#E2E8F0] hover:border-slate-300"
                        }`}
                      >
                        AIR #{Number(r).toLocaleString()}
                      </button>
                    ))}
                  </>
                )}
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
                <div className="relative">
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
                    className="w-full px-4 py-3 text-lg font-mono tabular-nums font-bold text-[#172554] bg-white border border-slate-300 rounded-xl focus:outline-none focus:border-[#4F46E5] focus:ring-4 focus:ring-[#4F46E5]/15"
                  />
                  {liveEstCrl != null && (
                    <span className="absolute right-3 top-1/2 -translate-y-1/2 text-[11px] font-mono font-bold text-[#4F46E5] bg-[#EEF2FF] px-2 py-1 rounded-lg pointer-events-none">
                      ~CRL #{liveEstCrl.toLocaleString()}
                    </span>
                  )}
                </div>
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

              {/* Home State */}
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
                  Family Income (MoE Fee Waiver)
                </span>
                <div className="grid grid-cols-3 gap-1 bg-slate-100 p-1 rounded-xl border border-[#E2E8F0]">
                  {[
                    { id: "below_1l", label: "< ₹1L (100%)" },
                    { id: "1l_to_5l", label: "₹1–5L (67%)" },
                    { id: "above_5l", label: "> ₹5L" },
                  ].map((inc) => (
                    <button
                      key={inc.id}
                      type="button"
                      onClick={() => setIncomeBracket(inc.id as any)}
                      className={`py-2 px-1 rounded-lg text-[11px] font-bold cursor-pointer truncate ${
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

            <div className="pt-3 border-t border-[#E2E8F0] flex justify-end">
              {section === "predictor" ? (
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => runAllIndiaSearch()}
                  className="w-full sm:w-auto px-7 py-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] disabled:bg-slate-300 text-white font-bold text-sm inline-flex items-center justify-center gap-2 cursor-pointer shadow-xs"
                >
                  {loading ? (
                    <RefreshCw size={16} className="animate-spin" />
                  ) : (
                    <Sparkles size={16} />
                  )}
                  {loading ? "Scanning Cutoffs..." : "Predict IIT / NIT / IIIT Seats"}
                </button>
              ) : (
                <button
                  type="button"
                  disabled={dropsLoading}
                  onClick={() => runDropRadar()}
                  className="w-full sm:w-auto px-7 py-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] disabled:bg-slate-300 text-white font-bold text-sm inline-flex items-center justify-center gap-2 cursor-pointer shadow-xs"
                >
                  {dropsLoading ? (
                    <RefreshCw size={16} className="animate-spin" />
                  ) : (
                    <Radar size={16} />
                  )}
                  {dropsLoading ? "Scanning R1→R6 Drops..." : "Scan R1→R6 & CSAB Drops"}
                </button>
              )}
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-semibold">
                {error}
              </div>
            )}
          </div>
        )}

        {/* ============================================================ */}
        {/* TAB 1 OUTPUT: PREDICTOR + JOSAA CHOICE SHEET & AUDITOR       */}
        {/* ============================================================ */}
        {section === "predictor" && predData && (
          <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
              <div className="bg-[#172554] text-white rounded-2xl p-4 sm:p-5">
                <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                  All-India Matches
                </div>
                <div className="text-2xl sm:text-3xl font-extrabold font-mono tabular-nums mt-1">
                  {predData.summary.total_matches}
                </div>
                <div className="text-[11px] text-slate-300 mt-0.5 font-mono truncate">
                  #{Number(predData.student.effective_comparison_rank).toLocaleString()}
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 sm:p-5">
                <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                  Safe &amp; Target
                </div>
                <div className="text-2xl sm:text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1">
                  {predData.summary.safe_count + predData.summary.target_count}
                </div>
                <div className="text-[11px] text-[#64748B] mt-0.5 truncate">
                  {predData.summary.safe_count} Safe • {predData.summary.target_count} Target
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 sm:p-5">
                <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-[#4F46E5]">
                  Home State (50%)
                </div>
                <div className="text-2xl sm:text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1">
                  {predData.summary.home_state_quota_matches}
                </div>
                <div className="text-[11px] text-[#64748B] mt-0.5 truncate">
                  {predData.student.home_state}
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 sm:p-5">
                <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                  Female Pool (20%)
                </div>
                <div className="text-2xl sm:text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1">
                  {predData.summary.female_supernumerary_matches}
                </div>
                <div className="text-[11px] text-[#64748B] mt-0.5 truncate">
                  Supernumerary
                </div>
              </div>
            </div>

            {/* Toolbar */}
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
                  <ListOrdered size={13} /> JoSAA Choice Sheet &amp; Auditor (
                  {choiceTotalGenerated})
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

            {/* JoSAA Choice-Filling Mistake Auditor Panel (visible on Choice Sheet mode) */}
            {viewMode === "choices" && josaaAudit && (
              <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 space-y-3.5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold uppercase tracking-wider text-[#4F46E5]">
                        JoSAA Preference Mistake Auditor
                      </span>
                      <span
                        className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full ${
                          josaaAudit.safety_score >= 85
                            ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                            : "bg-rose-50 text-rose-700 border border-rose-200"
                        }`}
                      >
                        Safety {josaaAudit.safety_score}/100 ({josaaAudit.risk_level})
                      </span>
                    </div>
                    <p className="text-xs text-[#64748B]">
                      {josaaAudit.summary.ordering_blunders} Ordering Blunder(s) •{" "}
                      {josaaAudit.summary.safe_backups} Safe Backup(s). Reorder rows below with ↑/↓ to test your custom JoSAA order!
                    </p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      disabled={auditingChoices}
                      onClick={() => runJosaaChoiceAudit()}
                      className="px-3 py-2 rounded-xl bg-[#F8FAFC] hover:bg-slate-100 border border-[#E2E8F0] text-xs font-semibold text-[#172554] flex items-center gap-1.5 cursor-pointer"
                    >
                      <RefreshCw
                        size={12}
                        className={auditingChoices ? "animate-spin" : ""}
                      />
                      Re-Audit
                    </button>
                    {josaaAudit.summary.ordering_blunders > 0 && (
                      <button
                        type="button"
                        onClick={applyJosaaAutoFix}
                        className="px-3.5 py-2 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold flex items-center gap-1.5 cursor-pointer"
                      >
                        {!proActive && <Lock size={12} />}
                        <Wand2 size={13} /> Auto-Fix JoSAA Order
                      </button>
                    )}
                  </div>
                </div>

                {josaaAudit.issues?.length > 0 && (
                  <div className="space-y-2">
                    {josaaAudit.issues.slice(0, 3).map((iss: any, idx: number) => (
                      <div
                        key={idx}
                        className="p-3 rounded-xl bg-rose-50/70 border border-rose-200 text-rose-900 text-xs flex items-start gap-2"
                      >
                        <AlertTriangle size={14} className="shrink-0 mt-0.5" />
                        <div>
                          <div className="font-bold">{iss.title}</div>
                          <div className="text-[11px] opacity-85 mt-0.5">
                            {iss.detail}
                          </div>
                        </div>
                      </div>
                    ))}
                    {!proActive && josaaAudit.summary.locked_issues_count > 0 && (
                      <button
                        type="button"
                        onClick={() =>
                          openUpgradeModal(
                            "pro",
                            "Reveal all JoSAA ordering blunders & 1-click Auto-Fix"
                          )
                        }
                        className="w-full p-2.5 rounded-xl bg-[#172554] text-white text-xs font-semibold flex items-center justify-between px-4 cursor-pointer"
                      >
                        <span>
                          +{josaaAudit.summary.locked_issues_count} more JoSAA ordering warning(s) locked
                        </span>
                        <span className="text-[#C7D2FE] font-bold">
                          Unlock Pro (₹199) &rarr;
                        </span>
                      </button>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* Cards List */}
            <div className="space-y-3.5">
              {(viewMode === "choices" ? editableChoices : filteredMatches).map(
                (m: any, idx: number) => {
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
                              #{String(m.preference_no ?? idx + 1).padStart(2, "0")}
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
                          <Link
                            href={`/branches?branch=${encodeURIComponent(
                              m.branch_slug || m.branch
                            )}`}
                            className="text-[11px] font-bold text-[#4F46E5] bg-[#EEF2FF] hover:bg-[#E0E7FF] px-2 py-0.5 rounded border border-[#4F46E5]/20"
                          >
                            Syllabus
                          </Link>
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

                      <div className="flex flex-wrap items-center gap-2.5 w-full lg:w-auto justify-between lg:justify-end border-t lg:border-t-0 pt-3 lg:pt-0 border-[#E2E8F0]">
                        <div className="grid grid-cols-2 gap-2 flex-1 sm:flex-initial">
                          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-3 py-2 text-right">
                            <div className="text-[10px] font-bold uppercase text-[#64748B]">
                              {m.year || 2025} Closing
                            </div>
                            <div className="text-sm sm:text-base font-extrabold font-mono text-[#172554]">
                              #{Number(m.closing_rank).toLocaleString()}
                            </div>
                            <div className="text-[10px] font-mono text-[#64748B]">
                              OR: #{Number(m.opening_rank || 0).toLocaleString()}
                            </div>
                          </div>

                          <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-3 py-2 text-right">
                            <div className="text-[10px] font-bold uppercase text-[#64748B]">
                              Margin
                            </div>
                            <div
                              className={`text-sm sm:text-base font-extrabold font-mono ${
                                (m.margin_ranks ?? 0) >= 0
                                  ? "text-emerald-600"
                                  : "text-rose-600"
                              }`}
                            >
                              {(m.margin_ranks ?? 0) >= 0 ? "+" : ""}
                              {Number(m.margin_ranks || 0).toLocaleString()}
                            </div>
                            <div className="text-[10px] font-mono text-[#4F46E5]">
                              {m.quota} Pool
                            </div>
                          </div>
                        </div>

                        {viewMode === "choices" && (
                          <div className="inline-flex items-center gap-1">
                            <button
                              type="button"
                              onClick={() => moveChoice(idx, -1)}
                              disabled={idx === 0}
                              className="p-2 rounded-lg border border-[#E2E8F0] hover:bg-slate-100 disabled:opacity-30 cursor-pointer"
                              title="Move Up"
                            >
                              <ArrowUp size={14} />
                            </button>
                            <button
                              type="button"
                              onClick={() => moveChoice(idx, 1)}
                              disabled={idx === editableChoices.length - 1}
                              className="p-2 rounded-lg border border-[#E2E8F0] hover:bg-slate-100 disabled:opacity-30 cursor-pointer"
                              title="Move Down"
                            >
                              <ArrowDown size={14} />
                            </button>
                            <button
                              type="button"
                              onClick={() => removeChoice(idx)}
                              className="p-2 rounded-lg border border-[#E2E8F0] hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                              title="Remove"
                            >
                              <Trash2 size={14} />
                            </button>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                }
              )}

              {/* Locked Teasers + Pro Unlock Banner */}
              {!proActive &&
                ((viewMode === "matches" && predData.summary.locked_count > 0) ||
                  (viewMode === "choices" && choiceLockedCount > 0)) && (
                  <div className="space-y-3 pt-2">
                    {(predData.locked_teasers || []).map((t: any, i: number) => (
                      <div
                        key={`india-teaser-${i}`}
                        onClick={() =>
                          openUpgradeModal(
                            "pro",
                            `Unlock all ${predData.summary.total_matches} All-India JoSAA matches & 60-Choice Sheet`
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
                          </div>
                          <div className="text-sm font-bold text-slate-400 select-none blur-[4px]">
                            National Institute of Technology • Official JoSAA Seat
                          </div>
                        </div>
                        <span className="text-xs font-mono font-bold text-[#4F46E5] bg-[#EEF2FF] px-3.5 py-2 rounded-xl shrink-0">
                          Closes #{Number(t.closing_rank).toLocaleString()} • Unlock &rarr;
                        </span>
                      </div>
                    ))}

                    <div className="bg-[#172554] text-white rounded-2xl p-7 sm:p-8 text-center space-y-4">
                      <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 text-[#C7D2FE] text-xs font-bold">
                        <Lock size={13} /> +
                        {viewMode === "choices"
                          ? choiceLockedCount
                          : predData.summary.locked_count}{" "}
                        More All-India IIT / NIT / IIIT Seats Locked
                      </div>
                      <h3 className="text-xl sm:text-2xl font-extrabold">
                        Unlock Full All-India JoSAA + State CAP Pro Pass
                      </h3>
                      <p className="text-xs sm:text-sm text-slate-300 max-w-lg mx-auto">
                        One-time <strong className="font-mono text-white">₹199</strong> pass unlocks all All-India predictions, 60-choice JoSAA Auditor, R1→R6/CSAB Radar, 4-Institute Compare, and Maharashtra CAP Pro.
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

        {/* ============================================================ */}
        {/* TAB 2 OUTPUT: ALL-INDIA R1 -> R6 & CSAB DROP RADAR           */}
        {/* ============================================================ */}
        {section === "drops" && (
          <div className="space-y-6">
            {!dropsData && !dropsLoading && (
              <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-10 text-center space-y-2">
                <Radar size={28} className="mx-auto text-[#4F46E5]" />
                <div className="text-sm font-bold text-[#172554]">
                  Find IITs, NITs &amp; IIITs Unlocked Between Round 1 &amp; Round 6 + CSAB
                </div>
                <p className="text-xs text-[#64748B] max-w-lg mx-auto">
                  Press <strong>Scan R1→R6 &amp; CSAB Drops</strong> above to find institutes that closed above your rank in Round 1 but relaxed into reach by Round 6 or CSAB Special Rounds.
                </p>
              </div>
            )}

            {dropsData && (
              <div className="space-y-5">
                <div className="grid grid-cols-3 gap-2.5 sm:gap-4">
                  <div className="bg-[#172554] text-white rounded-2xl p-3.5 sm:p-5">
                    <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-[#C7D2FE]">
                      R6 Unlocks
                    </div>
                    <div className="text-xl sm:text-3xl font-extrabold font-mono mt-1">
                      {dropsData.summary.total_round6_unlocks}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-[#E2E8F0] p-3.5 sm:p-5">
                    <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-[#4F46E5]">
                      CSAB Targets
                    </div>
                    <div className="text-xl sm:text-3xl font-extrabold font-mono text-[#172554] mt-1">
                      {dropsData.summary.total_csab_watchlist}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-[#E2E8F0] p-3.5 sm:p-5">
                    <div className="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                      Max Shift
                    </div>
                    <div className="text-xl sm:text-3xl font-extrabold font-mono text-[#172554] mt-1">
                      +{Number(dropsData.summary.max_rank_relaxation || 0).toLocaleString()}
                    </div>
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setDropsTab("unlocks")}
                    className={`px-4 py-2 rounded-xl text-xs font-bold cursor-pointer ${
                      dropsTab === "unlocks"
                        ? "bg-[#172554] text-white"
                        : "bg-[#F8FAFC] text-[#64748B]"
                    }`}
                  >
                    Round 6 FLOAT Unlocks ({dropsData.summary.total_round6_unlocks})
                  </button>
                  {exam === "JEE_MAIN" && (
                    <button
                      type="button"
                      onClick={() => setDropsTab("csab")}
                      className={`px-4 py-2 rounded-xl text-xs font-bold cursor-pointer ${
                        dropsTab === "csab"
                          ? "bg-[#4F46E5] text-white"
                          : "bg-[#EEF2FF] text-[#4F46E5]"
                      }`}
                    >
                      CSAB Special Watchlist ({dropsData.summary.total_csab_watchlist})
                    </button>
                  )}
                </div>

                <div className="space-y-3.5">
                  {(dropsTab === "unlocks"
                    ? dropsData.round6_unlocks || []
                    : dropsData.csab_watchlist || []
                  ).map((item: any, i: number) => (
                    <div
                      key={`drop-${i}`}
                      className="bg-white rounded-2xl border border-[#E2E8F0] p-5 flex flex-col lg:flex-row justify-between items-start lg:items-center gap-4"
                    >
                      <div className="space-y-1.5 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-[#172554] text-white">
                            {item.institute_type}
                          </span>
                          <span className="text-[11px] font-bold px-2.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                            {item.verdict}
                          </span>
                          {item.nirf_rank && (
                            <span className="text-[11px] font-mono font-semibold text-[#4F46E5] bg-[#EEF2FF] px-2 py-0.5 rounded">
                              NIRF #{item.nirf_rank}
                            </span>
                          )}
                        </div>
                        <div className="text-base font-bold text-[#172554]">
                          {item.institute_name}
                        </div>
                        <div className="text-xs text-[#64748B]">
                          <span className="font-semibold text-[#4F46E5]">
                            {item.branch}
                          </span>{" "}
                          ({item.degree}) • {item.city}, {item.state} • {item.quota}
                        </div>
                      </div>

                      <div className="grid grid-cols-3 gap-2.5 w-full lg:w-auto text-right font-mono">
                        <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-3 py-2">
                          <div className="text-[10px] font-sans font-bold uppercase text-[#64748B]">
                            Round 1
                          </div>
                          <div className="text-sm font-bold text-[#172554]">
                            #{Number(item.r1_closing_rank).toLocaleString()}
                          </div>
                        </div>
                        <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl px-3 py-2">
                          <div className="text-[10px] font-sans font-bold uppercase text-[#64748B]">
                            Round {item.final_round}
                          </div>
                          <div className="text-sm font-extrabold text-[#4F46E5]">
                            #{Number(item.final_closing_rank).toLocaleString()}
                          </div>
                        </div>
                        <div className="bg-emerald-50/70 border border-emerald-200 rounded-xl px-3 py-2">
                          <div className="text-[10px] font-sans font-bold uppercase text-emerald-700">
                            Shift
                          </div>
                          <div className="text-sm font-extrabold text-emerald-800">
                            +{Number(item.rank_relaxation).toLocaleString()}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}

                  {!proActive &&
                    ((dropsTab === "unlocks" &&
                      dropsData.summary.locked_unlocks_count > 0) ||
                      (dropsTab === "csab" &&
                        dropsData.summary.locked_csab_count > 0)) && (
                      <div className="bg-[#172554] text-white rounded-2xl p-7 text-center space-y-3">
                        <div className="text-xs font-bold text-[#C7D2FE]">
                          <Lock size={12} className="inline mr-1" />+
                          {dropsTab === "unlocks"
                            ? dropsData.summary.locked_unlocks_count
                            : dropsData.summary.locked_csab_count}{" "}
                          More Round-6 &amp; CSAB Targets Locked
                        </div>
                        <h3 className="text-lg sm:text-xl font-extrabold">
                          Unlock Complete JoSAA R1→R6 &amp; CSAB Drop Radar
                        </h3>
                        <button
                          type="button"
                          onClick={() =>
                            openUpgradeModal(
                              "pro",
                              "Unlock all All-India Round-6 FLOAT Unlocks & CSAB Spot Watchlist"
                            )
                          }
                          className="bg-[#4F46E5] hover:bg-[#4338CA] text-white font-bold text-xs px-6 py-3 rounded-xl inline-flex items-center gap-2 cursor-pointer"
                        >
                          <Crown size={14} /> Unlock Pro Pass — ₹199
                        </button>
                      </div>
                    )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ============================================================ */}
        {/* TAB 3: SIDE-BY-SIDE ALL-INDIA IIT / NIT / IIIT COMPARE       */}
        {/* ============================================================ */}
        {section === "compare" && (
          <div className="space-y-6">
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-6 sm:p-8 space-y-6">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-extrabold text-[#172554]">
                    Compare IITs, NITs, IIITs &amp; GFTIs ({selectedCompareInsts.length}/
                    {maxCompareSlots})
                  </h2>
                  <p className="text-xs text-[#64748B]">
                    Compare MoE NIRF 2025 Rank, statutory tuition remission, and branch closing ranks.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => loadComparePreset("IIT")}
                    className="px-3 py-2 rounded-xl bg-[#EEF2FF] text-[#4F46E5] text-xs font-bold cursor-pointer"
                  >
                    Preset: Top IITs
                  </button>
                  <button
                    type="button"
                    onClick={() => loadComparePreset("NIT")}
                    className="px-3 py-2 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-[#172554] text-xs font-bold cursor-pointer"
                  >
                    Preset: Top NITs
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-12 gap-4">
                <div className="md:col-span-6 relative">
                  <Search
                    size={16}
                    className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400"
                  />
                  <input
                    type="text"
                    value={compareSearch}
                    onChange={(e) => setCompareSearch(e.target.value)}
                    placeholder="Search IIT Bombay, NIT Trichy, IIIT Allahabad, PEC..."
                    className="w-full pl-10 pr-4 py-3 text-sm bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl focus:outline-none focus:border-[#4F46E5]"
                  />
                  {compareSuggestions.length > 0 && (
                    <div className="absolute z-20 w-full mt-1.5 bg-white rounded-xl shadow-xl border border-[#E2E8F0] overflow-hidden max-h-60 overflow-y-auto">
                      {compareSuggestions.map((inst) => (
                        <button
                          key={inst.code}
                          type="button"
                          onClick={() => addCompareInst(inst)}
                          className="w-full text-left px-4 py-3 hover:bg-[#F8FAFC] border-b border-[#E2E8F0] last:border-0 flex items-center justify-between gap-3 cursor-pointer"
                        >
                          <div className="min-w-0">
                            <div className="text-[10px] font-mono font-bold text-[#4F46E5]">
                              {inst.institute_type} • {inst.city}, {inst.state}
                              {inst.nirf_rank ? ` • NIRF #${inst.nirf_rank}` : ""}
                            </div>
                            <div className="text-xs font-bold text-[#172554] truncate">
                              {inst.name}
                            </div>
                          </div>
                          <Plus size={16} className="text-[#4F46E5] shrink-0" />
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <div className="md:col-span-3">
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full px-3.5 py-3 text-xs font-bold text-[#172554] bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="md:col-span-3">
                  <button
                    type="button"
                    disabled={!selectedCompareInsts.length || compareLoading}
                    onClick={() => runIndiaCompare()}
                    className="w-full py-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] disabled:opacity-50 text-white text-xs font-bold flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {compareLoading ? (
                      <RefreshCw size={14} className="animate-spin" />
                    ) : (
                      <GitCompare size={14} />
                    )}
                    Compare Now
                  </button>
                </div>
              </div>

              {/* Selected Institute Pills */}
              {selectedCompareInsts.length > 0 && (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                  {selectedCompareInsts.map((inst) => (
                    <div
                      key={inst.code}
                      className="p-3.5 rounded-xl border border-[#4F46E5]/30 bg-[#F8FAFC] flex items-start justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <div className="text-[10px] font-mono font-bold text-[#4F46E5]">
                          {inst.code} • {inst.city}
                        </div>
                        <div className="text-xs font-bold text-[#172554] line-clamp-2 mt-0.5">
                          {inst.name}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() =>
                          setSelectedCompareInsts(
                            selectedCompareInsts.filter((x) => x.code !== inst.code)
                          )
                        }
                        className="p-1 text-slate-400 hover:text-rose-600 cursor-pointer"
                      >
                        <X size={14} />
                      </button>
                    </div>
                  ))}
                  {!proActive && (
                    <button
                      type="button"
                      onClick={() =>
                        openUpgradeModal(
                          "pro",
                          "Unlock 4-Institute All-India Side-by-Side Comparison"
                        )
                      }
                      className="p-3.5 rounded-xl border border-dashed border-[#4F46E5]/40 bg-[#EEF2FF]/50 text-left flex items-center justify-between gap-2 cursor-pointer"
                    >
                      <div>
                        <div className="text-[11px] font-bold text-[#4F46E5] flex items-center gap-1">
                          <Lock size={11} /> Slots #3 &amp; #4
                        </div>
                        <div className="text-xs font-semibold text-[#172554] mt-0.5">
                          Compare 4 Institutes (₹199)
                        </div>
                      </div>
                      <Crown size={16} className="text-[#4F46E5] shrink-0" />
                    </button>
                  )}
                </div>
              )}
            </div>

            {compareData && compareData.institutes?.length > 0 && (
              <div className="bg-white rounded-2xl border border-[#E2E8F0] overflow-hidden shadow-xs">
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse min-w-[500px] sm:min-w-[720px]">
                    <thead>
                      <tr className="bg-[#172554] text-white text-xs">
                        <th className="p-2.5 sm:p-4 font-bold w-32 sm:w-56 sticky left-0 z-10 bg-[#172554] text-[11px] sm:text-xs">
                          Program
                        </th>
                        {compareData.institutes.map((inst: any) => (
                          <th
                            key={inst.code}
                            className="p-2.5 sm:p-4 font-semibold min-w-[160px] sm:min-w-[205px] border-l border-white/10"
                          >
                            <div className="text-[10px] font-mono text-[#C7D2FE] uppercase">
                              {inst.institute_type} • {inst.city}
                            </div>
                            <div className="text-xs font-bold mt-0.5 line-clamp-2">
                              {inst.name}
                            </div>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E2E8F0] text-xs">
                      <tr className="bg-[#EEF2FF]/50">
                        <td className="p-2.5 sm:p-4 font-extrabold text-[#172554] sticky left-0 bg-[#EEF2FF] text-[11px] sm:text-xs">
                          NIRF 2025
                        </td>
                        {compareData.institutes.map((inst: any) => (
                          <td key={`nr-${inst.code}`} className="p-2.5 sm:p-4 font-mono font-bold">
                            {inst.nirf_rank ? (
                              <a
                                href={inst.nirf_pdf_url || "https://www.nirfindia.org"}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-[#4F46E5] hover:underline inline-flex items-center gap-1"
                              >
                                #{inst.nirf_rank} ({inst.nirf_score}) <ExternalLink size={10} />
                              </a>
                            ) : (
                              <span className="text-[#64748B]">—</span>
                            )}
                          </td>
                        ))}
                      </tr>
                      <tr className="bg-[#F8FAFC]">
                        <td className="p-2.5 sm:p-4 font-extrabold text-[#172554] sticky left-0 bg-[#F8FAFC] text-[11px] sm:text-xs">
                          Net Tuition
                        </td>
                        {compareData.institutes.map((inst: any) => (
                          <td key={`fee-${inst.code}`} className="p-2.5 sm:p-4 font-mono">
                            {inst.net_annual_tuition_inr != null ? (
                              <div>
                                <span className="font-extrabold text-emerald-700">
                                  ₹{(inst.net_annual_tuition_inr / 1000).toFixed(0)}k/yr
                                </span>
                                <div className="text-[10px] font-sans text-[#64748B]">
                                  {inst.waiver_label}
                                </div>
                              </div>
                            ) : (
                              <span className="font-sans text-[#64748B]">—</span>
                            )}
                          </td>
                        ))}
                      </tr>
                      {compareData.branches.map((br: string) => (
                        <tr key={br} className="hover:bg-[#F8FAFC]">
                          <td className="p-2.5 sm:p-4 font-bold text-[#172554] sticky left-0 bg-white border-r border-[#E2E8F0] text-[11px] sm:text-xs">
                            {br}
                          </td>
                          {compareData.institutes.map((inst: any) => {
                            const cell = compareData.matrix?.[br]?.[inst.code];
                            return (
                              <td key={`${br}-${inst.code}`} className="p-2.5 sm:p-4 font-mono">
                                {cell ? (
                                  <div>
                                    <div className="text-xs sm:text-sm font-extrabold text-[#172554]">
                                      #{Number(cell.closing_rank).toLocaleString()}
                                    </div>
                                    <div className="text-[10px] text-[#64748B]">
                                      {cell.quota} R{cell.round}
                                    </div>
                                  </div>
                                ) : (
                                  <span className="text-slate-300 font-sans">—</span>
                                )}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ============================================================ */}
        {/* TAB 4: OFFICIAL MOE NIRF 2025 TOP 100 ENGINEERING INDIA      */}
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

            {/* Mobile Card List (< md) */}
            <div className="md:hidden space-y-2.5">
              {filteredNirf.map((r) => (
                <div
                  key={r.nirf_id}
                  className="bg-white rounded-2xl border border-[#E2E8F0] p-4 space-y-2.5"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-extrabold text-xs px-2 py-0.5 rounded bg-[#172554] text-white">
                        #{r.nirf_rank}
                      </span>
                      <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-[#EEF2FF] text-[#4F46E5]">
                        {r.institute_type}
                      </span>
                    </div>
                    <span className="font-mono text-xs font-bold text-[#172554]">
                      Score {Number(r.nirf_score).toFixed(2)}
                    </span>
                  </div>
                  <div className="font-bold text-sm text-[#172554] leading-snug">
                    {r.institute_name}
                  </div>
                  <div className="flex items-center justify-between gap-2 pt-1 text-xs">
                    <span className="text-[#64748B] truncate">
                      {r.city}, <strong className="text-[#1E293B]">{r.state}</strong>
                    </span>
                    <a
                      href={r.pdf_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#EEF2FF] text-[#4F46E5] font-semibold shrink-0"
                    >
                      <FileText size={11} /> PDF <ExternalLink size={10} />
                    </a>
                  </div>
                </div>
              ))}
            </div>

            {/* Tablet & Desktop Table (>= md) */}
            <div className="hidden md:block bg-white rounded-2xl border border-[#E2E8F0] overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-[#172554] text-white text-[11px] font-bold uppercase tracking-wider">
                      <th className="py-3.5 px-4 w-24">NIRF #</th>
                      <th className="py-3.5 px-4">Institution &amp; ID</th>
                      <th className="py-3.5 px-4">City &amp; State</th>
                      <th className="py-3.5 px-4 text-right">MoE Score</th>
                      <th className="py-3.5 px-4 text-right">Official PDF</th>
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
        {/* TAB 5: ALL 28 STATES & NATIONAL COUNSELLING PORTALS HUB      */}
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
                      <CheckCircle2
                        size={13}
                        className="shrink-0 mt-0.5 text-emerald-700"
                      />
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

        <TrustBar
          sources={[
            "JoSAA Official Rounds 1–6 (2023–2025)",
            "CSAB Special & NEUT Portals",
            "MoE NIRF 2025 Rankings & PDFs",
            "NTA Candidate Pool & MoE Fee Waivers",
          ]}
          cutoffYear="2023–2025 Official JoSAA Archive"
        />
      </div>
    </div>
  );
}
