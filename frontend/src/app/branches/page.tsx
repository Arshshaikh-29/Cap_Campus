"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import axios from "axios";
import { motion } from "framer-motion";
import {
  ArrowLeftRight,
  ArrowRight,
  Award,
  BookOpen,
  Briefcase,
  Building2,
  CheckCircle2,
  Code2,
  Cpu,
  ExternalLink,
  FileText,
  GraduationCap,
  IndianRupee,
  Info,
  Layers,
  Search,
  ShieldAlert,
  Sparkles,
  Users,
} from "lucide-react";
import { TrustBar } from "@/components/ui/Primitives";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

const POPULAR_CITIES = [
  "Pune",
  "Mumbai",
  "Navi Mumbai",
  "Thane",
  "Nagpur",
  "Nashik",
  "Chhatrapati Sambhajinagar",
  "Amravati",
  "Sangli",
  "Kolhapur",
];

export default function BranchesAndSyllabusPage() {
  const [activeTab, setActiveTab] = useState<"syllabus" | "compare" | "spot">("syllabus");
  const [catalogData, setCatalogData] = useState<any>(null);
  const [selectedSlug, setSelectedSlug] = useState<string>("computer-science-engineering");
  const [branchDetail, setBranchDetail] = useState<any>(null);
  const [loadingCatalog, setLoadingCatalog] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const [domainFilter, setDomainFilter] = useState<string>("All");
  const [branchSearch, setBranchSearch] = useState<string>("");
  const [yearFilter, setYearFilter] = useState<number>(0); // 0 = All 8 sems, 1..4 = Year 1..4

  // Branch vs Branch Compare state
  const [cmpLeftSlug, setCmpLeftSlug] = useState<string>("computer-science-engineering");
  const [cmpRightSlug, setCmpRightSlug] = useState<string>("information-technology");

  // Spot (ACAP) & ILS Seat Explorer state
  const [spotMode, setSpotMode] = useState<"acap" | "ils">("acap");
  const [spotCity, setSpotCity] = useState<string>("");
  const [spotBranchSlug, setSpotBranchSlug] = useState<string>("");
  const [spotSearch, setSpotSearch] = useState<string>("");
  const [spotData, setSpotData] = useState<any>(null);
  const [loadingSpot, setLoadingSpot] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const params = new URLSearchParams(window.location.search);
      const b = params.get("branch");
      const t = params.get("tab");
      if (b) setSelectedSlug(b);
      if (t === "compare" || t === "spot" || t === "syllabus") {
        setActiveTab(t);
      }
    }

    axios
      .get(`${API_BASE}/branches`)
      .then((res) => {
        setCatalogData(res.data);
      })
      .catch(() => undefined)
      .finally(() => setLoadingCatalog(false));
  }, []);

  useEffect(() => {
    if (!selectedSlug) return;
    setLoadingDetail(true);
    axios
      .get(`${API_BASE}/branches/${encodeURIComponent(selectedSlug)}`)
      .then((res) => {
        setBranchDetail(res.data);
        if (res.data?.slug && res.data.slug !== selectedSlug) {
          setSelectedSlug(res.data.slug);
        }
      })
      .catch(() => undefined)
      .finally(() => setLoadingDetail(false));
  }, [selectedSlug]);

  useEffect(() => {
    if (activeTab !== "spot") return;
    const timer = setTimeout(() => {
      setLoadingSpot(true);
      axios
        .get(`${API_BASE}/spot-vacancies`, {
          params: {
            mode: spotMode,
            city: spotCity || undefined,
            branch_slug: spotBranchSlug || undefined,
            search: spotSearch.trim() || undefined,
            limit: 80,
          },
        })
        .then((res) => setSpotData(res.data))
        .catch(() => undefined)
        .finally(() => setLoadingSpot(false));
    }, 180);
    return () => clearTimeout(timer);
  }, [activeTab, spotMode, spotCity, spotBranchSlug, spotSearch]);

  const branches: any[] = catalogData?.branches || [];
  const domains: string[] = catalogData?.domains || [];
  const statewideSummary = catalogData?.statewide_seat_summary;
  const curriculumSources = catalogData?.official_curriculum_sources || {};

  const filteredBranches = useMemo(() => {
    const q = branchSearch.trim().toLowerCase();
    return branches.filter((b) => {
      if (domainFilter !== "All" && b.domain_group !== domainFilter) return false;
      if (
        q &&
        !b.title.toLowerCase().includes(q) &&
        !b.short_code.toLowerCase().includes(q) &&
        !b.overview.toLowerCase().includes(q) &&
        !(b.career_roles || []).some((r: string) => r.toLowerCase().includes(q))
      ) {
        return false;
      }
      return true;
    });
  }, [branches, domainFilter, branchSearch]);

  const activeBranch = useMemo(() => {
    if (branchDetail && branchDetail.slug === selectedSlug) return branchDetail;
    return branches.find((b) => b.slug === selectedSlug) || branches[0] || null;
  }, [branchDetail, branches, selectedSlug]);

  const visibleSemesters = useMemo(() => {
    const sems: any[] = activeBranch?.syllabus_semesters || [];
    if (!yearFilter) return sems;
    const startSem = (yearFilter - 1) * 2 + 1;
    return sems.filter((s) => s.sem === startSem || s.sem === startSem + 1);
  }, [activeBranch, yearFilter]);

  const leftBranch = useMemo(
    () => branches.find((b) => b.slug === cmpLeftSlug) || branches[0],
    [branches, cmpLeftSlug]
  );
  const rightBranch = useMemo(
    () => branches.find((b) => b.slug === cmpRightSlug) || branches[1] || branches[0],
    [branches, cmpRightSlug]
  );

  return (
    <div className="flex-1 bg-[#F8FAFC] py-6 sm:py-8 px-4 sm:px-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Page Header */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
          <div className="space-y-1.5 max-w-3xl">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#EEF2FF] border border-[#4F46E5]/20 text-[11px] font-bold text-[#4F46E5]">
              <GraduationCap size={13} /> AICTE NEP-2020 Syllabus &amp; Official 2026–27 Seat Matrix
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#172554]">
              Engineering Branches, Syllabus &amp; Seat Intake
            </h1>
            <p className="text-xs sm:text-sm text-[#64748B]">
              Explore 8-semester curricula, coding vs hardware workload, career outcomes, exact college-wise sanctioned intake, 20% ILS seats, and post-CAP-IV Spot (ACAP) vacancies.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {statewideSummary?.seat_matrix_pdf_url && (
              <a
                href={statewideSummary.seat_matrix_pdf_url}
                target="_blank"
                rel="noopener noreferrer"
                className="px-3.5 py-2 rounded-xl bg-white hover:bg-slate-50 border border-[#E2E8F0] text-xs font-bold text-[#172554] inline-flex items-center gap-1.5"
              >
                <FileText size={13} className="text-[#4F46E5]" /> 2026 Seat Matrix PDF
                <ExternalLink size={11} />
              </a>
            )}
            <Link
              href="/?start=1"
              className="px-4 py-2 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-xs"
            >
              <Sparkles size={13} /> Predict Colleges
            </Link>
          </div>
        </div>

        {/* Statewide 2026-27 Official Seat Matrix Strip */}
        {statewideSummary && (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {[
              {
                label: "Sanctioned Seats (SI)",
                val: Number(statewideSummary.total_sanctioned_intake || 0).toLocaleString(),
                sub: `${statewideSummary.colleges_count} DTE Institutes`,
              },
              {
                label: "CAP Merit Seats",
                val: Number(statewideSummary.total_cap_seats || 0).toLocaleString(),
                sub: "State + All-India + MI",
              },
              {
                label: "20% ILS Quota Seats",
                val: Number(statewideSummary.total_ils_seats || 0).toLocaleString(),
                sub: "Institute-Level Merit",
              },
              {
                label: "TFWS Zero-Tuition",
                val: Number(statewideSummary.total_tfws_seats || 0).toLocaleString(),
                sub: "100% Tuition Waived",
              },
              {
                label: "EWS Supernumerary",
                val: Number(statewideSummary.total_ews_seats || 0).toLocaleString(),
                sub: "10% Over & Above SI",
              },
              {
                label: "ACAP Spot Vacancies",
                val: Number(statewideSummary.total_acap_vacant_seats || 0).toLocaleString(),
                sub: "After CAP Round IV",
              },
            ].map((k) => (
              <div
                key={k.label}
                className="bg-white rounded-2xl border border-[#E2E8F0] p-3.5 shadow-2xs"
              >
                <div className="text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
                  {k.label}
                </div>
                <div className="text-lg sm:text-xl font-extrabold font-mono tabular-nums text-[#172554] mt-0.5">
                  {k.val}
                </div>
                <div className="text-[11px] text-[#64748B] truncate">{k.sub}</div>
              </div>
            ))}
          </div>
        )}

        {/* Primary Mode Tabs */}
        <div className="overflow-x-auto no-scrollbar -mx-4 px-4 sm:mx-0 sm:px-0">
          <div className="inline-flex items-center gap-1 p-1.5 surface-card rounded-2xl min-w-max">
            {[
              { id: "syllabus", label: "Branches & 8-Sem Syllabus", icon: BookOpen },
              { id: "compare", label: "Compare 2 Branches", icon: ArrowLeftRight },
              { id: "spot", label: "Spot (ACAP) & ILS Seats", icon: Users },
            ].map((t) => {
              const Icon = t.icon;
              const active = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setActiveTab(t.id as any)}
                  className={`relative px-3.5 py-2 rounded-xl text-xs font-bold inline-flex items-center gap-1.5 transition-colors cursor-pointer ${
                    active ? "text-white" : "text-[#1E293B] hover:bg-[#F8FAFC]"
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="branches-mode-tab"
                      transition={{ type: "spring", stiffness: 450, damping: 34 }}
                      className="absolute inset-0 rounded-xl bg-[#4F46E5] shadow-xs"
                    />
                  )}
                  <Icon size={14} className="relative z-10" />
                  <span className="relative z-10">{t.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* ================================================================= */}
        {/* TAB 1: ENGINEERING BRANCHES & 8-SEMESTER SYLLABUS                 */}
        {/* ================================================================= */}
        {activeTab === "syllabus" && (
          <div className="space-y-5">
            {/* Domain Chips + Search */}
            <div className="surface-card rounded-2xl p-3.5 sm:p-4 flex flex-col md:flex-row gap-3 md:items-center justify-between">
              <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-0.5 md:pb-0 md:flex-wrap">
                {["All", ...domains].map((d) => (
                  <button
                    key={d}
                    type="button"
                    onClick={() => setDomainFilter(d)}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold border whitespace-nowrap transition-all cursor-pointer ${
                      domainFilter === d
                        ? "bg-[#172554] text-white border-[#172554]"
                        : "bg-[#F8FAFC] text-[#1E293B] border-[#E2E8F0] hover:border-[#4F46E5]/40"
                    }`}
                  >
                    {d}
                  </button>
                ))}
              </div>
              <div className="relative w-full md:w-72 shrink-0">
                <Search
                  size={14}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-[#64748B]"
                />
                <input
                  type="text"
                  value={branchSearch}
                  onChange={(e) => setBranchSearch(e.target.value)}
                  placeholder="Search branch, role, or skill..."
                  className="w-full pl-9 pr-3 py-2 text-xs bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-[#1E293B] focus:outline-none focus:border-[#4F46E5]"
                />
              </div>
            </div>

            {loadingCatalog ? (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                <div className="hidden lg:block lg:col-span-4 space-y-2.5">
                  {[1, 2, 3, 4, 5, 6].map((n) => (
                    <div key={n} className="h-20 rounded-2xl skeleton-shimmer border border-[#E2E8F0]" />
                  ))}
                </div>
                <div className="lg:col-span-8 space-y-4">
                  <div className="h-56 rounded-2xl skeleton-shimmer border border-[#E2E8F0]" />
                  <div className="h-72 rounded-2xl skeleton-shimmer border border-[#E2E8F0]" />
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 lg:gap-6 items-start">
                {/* Mobile & Tablet Compact Discipline Selector (< 1024px — eliminates nested vertical scroll trap) */}
                <div className="lg:hidden surface-card rounded-2xl p-3.5 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <label
                      htmlFor="mobile-branch-picker"
                      className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]"
                    >
                      Select Engineering Discipline ({filteredBranches.length})
                    </label>
                    {activeBranch?.intake_stats?.total_sanctioned_intake ? (
                      <span className="text-[11px] font-mono font-bold text-[#4F46E5] bg-[#EEF2FF] px-2 py-0.5 rounded-md">
                        {Number(activeBranch.intake_stats.total_sanctioned_intake).toLocaleString()} MH seats
                      </span>
                    ) : null}
                  </div>
                  <select
                    id="mobile-branch-picker"
                    value={activeBranch?.slug || ""}
                    onChange={(e) => setSelectedSlug(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs sm:text-sm font-bold text-[#172554] focus:outline-none focus:border-[#4F46E5]"
                  >
                    {filteredBranches.map((b) => (
                      <option key={b.slug} value={b.slug}>
                        {b.short_code} — {b.title}
                      </option>
                    ))}
                  </select>
                  <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pt-0.5">
                    {filteredBranches.map((b) => {
                      const selected = b.slug === activeBranch?.slug;
                      return (
                        <button
                          key={b.slug}
                          type="button"
                          onClick={() => setSelectedSlug(b.slug)}
                          className={`px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap border transition-colors cursor-pointer shrink-0 ${
                            selected
                              ? "bg-[#4F46E5] text-white border-[#4F46E5] shadow-2xs"
                              : "bg-white text-[#172554] border-[#E2E8F0] hover:bg-[#F8FAFC]"
                          }`}
                        >
                          {b.short_code}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Desktop Left Column: Branch Directory Rail (>= 1024px) */}
                <div className="hidden lg:block lg:col-span-4 surface-card rounded-2xl p-3 space-y-1.5 lg:sticky lg:top-20 lg:max-h-[calc(100vh-110px)] overflow-y-auto">
                  <div className="px-2 py-1 text-[11px] font-bold uppercase tracking-wider text-[#64748B] flex items-center justify-between">
                    <span>Disciplines ({filteredBranches.length})</span>
                    <span>2026 Intake</span>
                  </div>
                  {filteredBranches.map((b) => {
                    const selected = b.slug === activeBranch?.slug;
                    const si = b.intake_stats?.total_sanctioned_intake || 0;
                    const cols = b.intake_stats?.mhtcet_colleges_count || 0;
                    return (
                      <button
                        key={b.slug}
                        type="button"
                        onClick={() => setSelectedSlug(b.slug)}
                        className={`w-full text-left p-3 rounded-xl border transition-all cursor-pointer ${
                          selected
                            ? "bg-[#EEF2FF] border-[#4F46E5] shadow-2xs"
                            : "bg-white hover:bg-[#F8FAFC] border-[#E2E8F0]/70"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded-md ${
                              selected
                                ? "bg-[#4F46E5] text-white"
                                : "bg-slate-100 text-[#172554]"
                            }`}
                          >
                            {b.short_code}
                          </span>
                          {si > 0 && (
                            <span className="text-[11px] font-mono font-bold text-[#172554]">
                              {Number(si).toLocaleString()} seats
                            </span>
                          )}
                        </div>
                        <div className="text-xs font-bold text-[#172554] mt-1.5 leading-snug">
                          {b.title}
                        </div>
                        <div className="text-[11px] text-[#64748B] mt-0.5 flex items-center justify-between">
                          <span>{b.domain_group}</span>
                          {cols > 0 && <span>{cols} colleges</span>}
                        </div>
                      </button>
                    );
                  })}
                </div>

                {/* Right Column: Active Branch Deep-Dive & 8-Semester Syllabus */}
                {activeBranch && (
                  <motion.div
                    key={activeBranch.slug}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
                    className="lg:col-span-8 space-y-6 min-w-0"
                  >
                    {/* Hero Overview Card */}
                    <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-7 space-y-5 shadow-2xs">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-1.5 max-w-2xl">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-lg bg-[#172554] text-white">
                              {activeBranch.short_code}
                            </span>
                            <span className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-[#EEF2FF] text-[#4F46E5] border border-[#4F46E5]/20">
                              {activeBranch.domain_group}
                            </span>
                            <span className="text-xs font-medium text-[#64748B]">
                              {activeBranch.aicte_credits}
                            </span>
                          </div>
                          <h2 className="text-xl sm:text-2xl font-extrabold text-[#172554]">
                            {activeBranch.title}
                          </h2>
                        </div>
                        <Link
                          href={`/?start=1&b=${encodeURIComponent(
                            branchDetail?.matched_cet_branch_variants?.[0] ||
                              activeBranch.title.split("/")[0].trim()
                          )}`}
                          className="px-4 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold inline-flex items-center gap-1.5 shrink-0"
                        >
                          Predict Colleges for {activeBranch.short_code} <ArrowRight size={13} />
                        </Link>
                      </div>

                      <p className="text-sm text-[#1E293B] leading-relaxed">
                        {activeBranch.overview}
                      </p>

                      {/* Counsellor Sibling-Branch Comparison Note */}
                      {activeBranch.sibling_difference && (
                        <div className="p-4 rounded-2xl bg-[#EEF2FF]/70 border border-[#4F46E5]/20 flex items-start gap-2.5">
                          <Info size={16} className="text-[#4F46E5] shrink-0 mt-0.5" />
                          <div className="text-xs text-[#1E293B] leading-relaxed">
                            <strong className="text-[#172554]">Counsellor Insight: </strong>
                            {activeBranch.sibling_difference}
                          </div>
                        </div>
                      )}

                      {/* Live Branch Seat Matrix Strip */}
                      {activeBranch.intake_stats?.total_sanctioned_intake > 0 && (
                        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 pt-1">
                          {[
                            {
                              k: "MH Colleges",
                              v: activeBranch.intake_stats.mhtcet_colleges_count,
                            },
                            {
                              k: "Sanctioned Intake",
                              v: Number(
                                activeBranch.intake_stats.total_sanctioned_intake
                              ).toLocaleString(),
                            },
                            {
                              k: "CAP Merit Seats",
                              v: Number(
                                activeBranch.intake_stats.total_cap_seats
                              ).toLocaleString(),
                            },
                            {
                              k: "TFWS Seats",
                              v: Number(
                                activeBranch.intake_stats.total_tfws_seats
                              ).toLocaleString(),
                            },
                            {
                              k: "20% ILS Seats",
                              v: Number(
                                activeBranch.intake_stats.total_ils_seats
                              ).toLocaleString(),
                            },
                          ].map((s) => (
                            <div
                              key={s.k}
                              className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]"
                            >
                              <div className="text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
                                {s.k}
                              </div>
                              <div className="text-base font-extrabold font-mono text-[#172554] mt-0.5">
                                {s.v}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Curriculum Workload Split */}
                      {activeBranch.workload_split && (
                        <div className="space-y-2 pt-1">
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                            <span className="font-bold text-[#172554]">
                              4-Year Curriculum Workload Distribution
                            </span>
                            <span className="text-[11px] font-semibold text-[#64748B]">
                              Difficulty: <strong className="text-[#172554]">{activeBranch.difficulty_level}</strong>
                            </span>
                          </div>
                          <div className="h-3 w-full rounded-full overflow-hidden flex bg-slate-100">
                            <div
                              style={{ width: `${activeBranch.workload_split.coding_pct}%` }}
                              className="bg-[#4F46E5]"
                              title={`Coding & Software: ${activeBranch.workload_split.coding_pct}%`}
                            />
                            <div
                              style={{ width: `${activeBranch.workload_split.math_pct}%` }}
                              className="bg-[#172554]"
                              title={`Mathematics & Theory: ${activeBranch.workload_split.math_pct}%`}
                            />
                            <div
                              style={{
                                width: `${activeBranch.workload_split.hardware_labs_pct}%`,
                              }}
                              className="bg-emerald-600"
                              title={`Hardware & Wet Labs: ${activeBranch.workload_split.hardware_labs_pct}%`}
                            />
                            <div
                              style={{
                                width: `${activeBranch.workload_split.core_design_pct}%`,
                              }}
                              className="bg-slate-400"
                              title={`System & Core Design: ${activeBranch.workload_split.core_design_pct}%`}
                            />
                          </div>
                          <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-[#64748B]">
                            <span className="inline-flex items-center gap-1.5">
                              <span className="w-2.5 h-2.5 rounded-xs bg-[#4F46E5]" />
                              Coding &amp; Software: <strong>{activeBranch.workload_split.coding_pct}%</strong>
                            </span>
                            <span className="inline-flex items-center gap-1.5">
                              <span className="w-2.5 h-2.5 rounded-xs bg-[#172554]" />
                              Mathematics: <strong>{activeBranch.workload_split.math_pct}%</strong>
                            </span>
                            <span className="inline-flex items-center gap-1.5">
                              <span className="w-2.5 h-2.5 rounded-xs bg-emerald-600" />
                              Hardware &amp; Labs: <strong>{activeBranch.workload_split.hardware_labs_pct}%</strong>
                            </span>
                            <span className="inline-flex items-center gap-1.5">
                              <span className="w-2.5 h-2.5 rounded-xs bg-slate-400" />
                              Design &amp; Core: <strong>{activeBranch.workload_split.core_design_pct}%</strong>
                            </span>
                          </div>
                        </div>
                      )}
                    </div>

                    {/* 8-SEMESTER SYLLABUS EXPLORER */}
                    <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-7 space-y-5 shadow-2xs">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                        <div>
                          <h3 className="text-lg font-extrabold text-[#172554] flex items-center gap-2">
                            <BookOpen size={18} className="text-[#4F46E5]" />
                            Semester-by-Semester Syllabus (Sem 1 – Sem 8)
                          </h3>
                          <p className="text-xs text-[#64748B]">
                            Standardized across AICTE NEP-2020, SPPU Pune, Mumbai University, DBATU &amp; IIT/NIT curricula.
                          </p>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {[
                            { y: 0, lbl: "All Years" },
                            { y: 1, lbl: "1st Year" },
                            { y: 2, lbl: "2nd Year" },
                            { y: 3, lbl: "3rd Year" },
                            { y: 4, lbl: "4th Year" },
                          ].map((btn) => (
                            <button
                              key={btn.y}
                              type="button"
                              onClick={() => setYearFilter(btn.y)}
                              className={`px-2.5 py-1.5 rounded-lg text-xs font-bold border cursor-pointer ${
                                yearFilter === btn.y
                                  ? "bg-[#4F46E5] text-white border-[#4F46E5]"
                                  : "bg-[#F8FAFC] text-[#1E293B] border-[#E2E8F0]"
                              }`}
                            >
                              {btn.lbl}
                            </button>
                          ))}
                        </div>
                      </div>

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {visibleSemesters.map((sem: any) => (
                          <div
                            key={sem.sem}
                            className="rounded-2xl border border-[#E2E8F0] bg-[#F8FAFC]/70 p-4 space-y-3 flex flex-col justify-between"
                          >
                            <div className="space-y-2.5">
                              <div className="flex items-center justify-between gap-2">
                                <span className="text-[11px] font-mono font-bold px-2.5 py-0.5 rounded-md bg-[#172554] text-white">
                                  SEM {sem.sem}
                                </span>
                                <span className="text-[11px] font-semibold text-[#64748B]">
                                  Year {Math.ceil(sem.sem / 2)}
                                </span>
                              </div>
                              <h4 className="text-xs sm:text-sm font-bold text-[#172554]">
                                {sem.title}
                              </h4>
                              <ul className="space-y-1.5 text-xs text-[#1E293B]">
                                {(sem.subjects || []).map((sub: string) => (
                                  <li key={sub} className="flex items-start gap-2">
                                    <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] mt-1.5 shrink-0" />
                                    <span>{sub}</span>
                                  </li>
                                ))}
                              </ul>
                            </div>

                            {sem.labs?.length > 0 && (
                              <div className="pt-2.5 border-t border-[#E2E8F0]">
                                <div className="text-[10px] font-bold uppercase tracking-wider text-[#64748B] mb-1">
                                  Practical Labs &amp; Studios
                                </div>
                                <div className="flex flex-wrap gap-1.5">
                                  {sem.labs.map((lb: string) => (
                                    <span
                                      key={lb}
                                      className="text-[11px] font-medium px-2 py-0.5 rounded-md bg-white border border-[#E2E8F0] text-[#172554]"
                                    >
                                      {lb}
                                    </span>
                                  ))}
                                </div>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>

                      {/* Official University & AICTE Syllabus Verification Bar */}
                      <div className="pt-3 border-t border-[#E2E8F0] flex flex-wrap items-center justify-between gap-2 text-xs">
                        <span className="text-[#64748B] font-medium">
                          Official Syllabus Portals:
                        </span>
                        <div className="flex flex-wrap gap-3">
                          {[
                            { lbl: "AICTE Model Syllabus", url: curriculumSources.aicte_model_curriculum },
                            { lbl: "SPPU Pune", url: curriculumSources.sppu_syllabus },
                            { lbl: "Mumbai Univ", url: curriculumSources.mumbai_university },
                            { lbl: "DBATU", url: curriculumSources.dbatu_syllabus },
                            { lbl: "NPTEL IIT Lectures", url: curriculumSources.nptel_courses },
                          ]
                            .filter((x) => x.url)
                            .map((x) => (
                              <a
                                key={x.lbl}
                                href={x.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="font-semibold text-[#4F46E5] hover:underline inline-flex items-center gap-1"
                              >
                                {x.lbl} <ExternalLink size={11} />
                              </a>
                            ))}
                        </div>
                      </div>
                    </div>

                    {/* Career Scope, Salaries, Tools, Recruiters & Fit */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-4">
                        <h3 className="text-base font-extrabold text-[#172554] flex items-center gap-2">
                          <Briefcase size={17} className="text-[#4F46E5]" />
                          Careers, CTC Bands &amp; GATE Scope
                        </h3>
                        {activeBranch.salary_bands_india && (
                          <div className="space-y-2 text-xs">
                            <div className="p-3 rounded-xl bg-emerald-50/70 border border-emerald-200">
                              <div className="text-[10px] font-bold uppercase text-emerald-800">
                                Entry Fresher CTC (India)
                              </div>
                              <div className="font-bold text-emerald-950 mt-0.5">
                                {activeBranch.salary_bands_india.entry_lpa}
                              </div>
                            </div>
                            <div className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                              <div className="text-[10px] font-bold uppercase text-[#64748B]">
                                4–7 Yr Mid-Career Range
                              </div>
                              <div className="font-bold text-[#172554] mt-0.5">
                                {activeBranch.salary_bands_india.mid_career_lpa}
                              </div>
                            </div>
                            <div className="p-3 rounded-xl bg-[#EEF2FF]/60 border border-[#4F46E5]/20">
                              <div className="text-[10px] font-bold uppercase text-[#4F46E5]">
                                PSU / Govt &amp; GATE Papers ({(activeBranch.gate_papers || []).join(", ")})
                              </div>
                              <div className="text-[#1E293B] mt-0.5 leading-snug">
                                {activeBranch.salary_bands_india.psu_govt_scope}
                              </div>
                            </div>
                          </div>
                        )}

                        <div className="space-y-1.5">
                          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                            Primary Job Roles
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {(activeBranch.career_roles || []).map((r: string) => (
                              <span
                                key={r}
                                className="text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] text-[#172554]"
                              >
                                {r}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>

                      <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-4">
                        <h3 className="text-base font-extrabold text-[#172554] flex items-center gap-2">
                          <Code2 size={17} className="text-[#4F46E5]" />
                          Tools, Recruiters &amp; Student Fit
                        </h3>
                        <div className="space-y-1.5">
                          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                            Lab Software, Languages &amp; Tools
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {(activeBranch.tools_and_technologies || []).map((t: string) => (
                              <span
                                key={t}
                                className="text-[11px] font-mono font-semibold px-2.5 py-1 rounded-lg bg-[#EEF2FF] text-[#4F46E5]"
                              >
                                {t}
                              </span>
                            ))}
                          </div>
                        </div>

                        <div className="space-y-1.5">
                          <div className="text-[11px] font-bold uppercase tracking-wider text-[#64748B]">
                            Major Campus Recruiters
                          </div>
                          <div className="flex flex-wrap gap-1.5">
                            {(activeBranch.top_recruiters || []).map((rec: string) => (
                              <span
                                key={rec}
                                className="text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] text-[#1E293B]"
                              >
                                {rec}
                              </span>
                            ))}
                          </div>
                        </div>

                        <div className="pt-2 border-t border-[#E2E8F0] space-y-2 text-xs">
                          {(activeBranch.ideal_for || []).map((pt: string) => (
                            <div key={pt} className="flex items-start gap-2 text-[#1E293B]">
                              <CheckCircle2
                                size={14}
                                className="text-emerald-600 shrink-0 mt-0.5"
                              />
                              <span>{pt}</span>
                            </div>
                          ))}
                          {(activeBranch.think_twice_if || []).map((pt: string) => (
                            <div key={pt} className="flex items-start gap-2 text-[#64748B]">
                              <ShieldAlert
                                size={14}
                                className="text-orange-600 shrink-0 mt-0.5"
                              />
                              <span>
                                <strong className="text-[#1E293B]">Caution:</strong> {pt}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>

                    {/* Top Maharashtra Colleges Offering This Branch (with Intake!) */}
                    <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-7 space-y-4 shadow-2xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <h3 className="text-lg font-extrabold text-[#172554] flex items-center gap-2">
                            <Building2 size={18} className="text-[#4F46E5]" />
                            Top Maharashtra Colleges for {activeBranch.short_code}
                          </h3>
                          <p className="text-xs text-[#64748B]">
                            Ranked by latest Open merit cutoff with official 2026–27 sanctioned intake &amp; NIRF median salary.
                          </p>
                        </div>
                      </div>

                      {loadingDetail ? (
                        <div className="py-8 flex justify-center">
                          <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-[#4F46E5]" />
                        </div>
                      ) : (branchDetail?.top_maharashtra_colleges || []).length > 0 ? (
                        <>
                          {/* Desktop Table */}
                          <div className="hidden md:block overflow-x-auto">
                            <table className="w-full text-left border-collapse text-xs">
                              <thead>
                                <tr className="border-b border-[#E2E8F0] text-[11px] uppercase tracking-wider text-[#64748B]">
                                  <th className="py-2.5 pr-3">Institute</th>
                                  <th className="py-2.5 px-3">Open Cutoff</th>
                                  <th className="py-2.5 px-3">Intake (SI)</th>
                                  <th className="py-2.5 px-3">TFWS / ILS</th>
                                  <th className="py-2.5 pl-3 text-right">Median CTC</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-[#E2E8F0]/70">
                                {branchDetail.top_maharashtra_colleges.map((c: any) => (
                                  <tr key={`${c.college_code}-${c.choice_code}`} className="hover:bg-[#F8FAFC]">
                                    <td className="py-3 pr-3">
                                      <Link
                                        href={`/college/${c.college_code}`}
                                        className="font-bold text-[#172554] hover:text-[#4F46E5]"
                                      >
                                        {c.college_name}
                                      </Link>
                                      <div className="text-[11px] text-[#64748B]">
                                        DTE {c.college_code} • {c.city} • {c.branch_name}
                                      </div>
                                    </td>
                                    <td className="py-3 px-3 font-mono">
                                      <div className="font-bold text-[#172554]">
                                        {c.open_cutoff_percentile.toFixed(2)}%
                                      </div>
                                      <div className="text-[11px] text-[#64748B]">
                                        #{Number(c.open_cutoff_rank).toLocaleString()}
                                      </div>
                                    </td>
                                    <td className="py-3 px-3 font-mono font-bold text-[#172554]">
                                      {c.sanctioned_intake ? `${c.sanctioned_intake} seats` : "—"}
                                    </td>
                                    <td className="py-3 px-3 text-[11px] text-[#64748B] font-mono">
                                      TFWS: {c.tfws_seats ?? 0} • ILS: {c.ils_seats ?? 0}
                                    </td>
                                    <td className="py-3 pl-3 text-right font-mono font-bold text-emerald-700">
                                      {c.nirf_median_lpa ? `₹${c.nirf_median_lpa} LPA` : "—"}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>

                          {/* Mobile Cards */}
                          <div className="md:hidden space-y-2.5">
                            {branchDetail.top_maharashtra_colleges.slice(0, 10).map((c: any) => (
                              <Link
                                key={`${c.college_code}-${c.choice_code}`}
                                href={`/college/${c.college_code}`}
                                className="block p-3.5 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2"
                              >
                                <div className="flex items-start justify-between gap-2">
                                  <div className="text-xs font-bold text-[#172554] leading-snug">
                                    {c.college_name}
                                  </div>
                                  <span className="text-xs font-mono font-extrabold text-[#4F46E5] shrink-0">
                                    {c.open_cutoff_percentile.toFixed(2)}%
                                  </span>
                                </div>
                                <div className="flex flex-wrap items-center gap-2 text-[11px] text-[#64748B]">
                                  <span>DTE {c.college_code} • {c.city}</span>
                                  {c.sanctioned_intake && (
                                    <span className="font-mono font-semibold text-[#172554]">
                                      • Intake: {c.sanctioned_intake}
                                    </span>
                                  )}
                                  {c.nirf_median_lpa && (
                                    <span className="font-mono font-semibold text-emerald-700">
                                      • ₹{c.nirf_median_lpa} LPA
                                    </span>
                                  )}
                                </div>
                              </Link>
                            ))}
                          </div>
                        </>
                      ) : (
                        <p className="text-xs text-[#64748B]">
                          Primarily offered at All-India IITs, NITs, SPAs, or specialized central universities — check the{" "}
                          <Link href="/all-india" className="text-[#4F46E5] font-semibold underline">
                            All-India JoSAA Predictor
                          </Link>
                          .
                        </p>
                      )}
                    </div>
                  </motion.div>
                )}
              </div>
            )}
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 2: SIDE-BY-SIDE BRANCH VS BRANCH COMPARATOR                   */}
        {/* ================================================================= */}
        {activeTab === "compare" && leftBranch && rightBranch && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-4 sm:p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-1.5">
                  Branch A
                </label>
                <select
                  value={cmpLeftSlug}
                  onChange={(e) => setCmpLeftSlug(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-bold text-[#172554]"
                >
                  {branches.map((b) => (
                    <option key={b.slug} value={b.slug}>
                      {b.short_code} — {b.title}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-bold uppercase tracking-wider text-[#64748B] mb-1.5">
                  Branch B
                </label>
                <select
                  value={cmpRightSlug}
                  onChange={(e) => setCmpRightSlug(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-bold text-[#172554]"
                >
                  {branches.map((b) => (
                    <option key={b.slug} value={b.slug}>
                      {b.short_code} — {b.title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {[leftBranch, rightBranch].map((b, idx) => (
                <div
                  key={`${b.slug}-${idx}`}
                  className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-4 shadow-2xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-mono font-bold px-2.5 py-1 rounded-lg bg-[#172554] text-white">
                      {b.short_code}
                    </span>
                    <span className="text-xs font-semibold text-[#4F46E5]">
                      {b.difficulty_level}
                    </span>
                  </div>
                  <h3 className="text-lg font-extrabold text-[#172554]">{b.title}</h3>
                  <p className="text-xs text-[#64748B] leading-relaxed">{b.overview}</p>

                  <div className="grid grid-cols-2 gap-2.5 text-xs">
                    <div className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                      <div className="text-[10px] font-bold uppercase text-[#64748B]">
                        Coding / Math Split
                      </div>
                      <div className="font-mono font-bold text-[#172554] mt-0.5">
                        {b.workload_split?.coding_pct}% Code • {b.workload_split?.math_pct}% Math
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                      <div className="text-[10px] font-bold uppercase text-[#64748B]">
                        MH Sanctioned Seats
                      </div>
                      <div className="font-mono font-bold text-[#172554] mt-0.5">
                        {Number(b.intake_stats?.total_sanctioned_intake || 0).toLocaleString()} (
                        {b.intake_stats?.mhtcet_colleges_count || 0} cols)
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-emerald-50/70 border border-emerald-200 col-span-2">
                      <div className="text-[10px] font-bold uppercase text-emerald-800">
                        Entry Fresher CTC
                      </div>
                      <div className="font-bold text-emerald-950 mt-0.5">
                        {b.salary_bands_india?.entry_lpa}
                      </div>
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
                      GATE Papers &amp; PSU Track
                    </div>
                    <p className="text-xs text-[#1E293B]">
                      <strong>{(b.gate_papers || []).join(", ")}</strong> —{" "}
                      {b.salary_bands_india?.psu_govt_scope}
                    </p>
                  </div>

                  <div className="space-y-1.5">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
                      Core Sem 3–6 Differentiating Subjects
                    </div>
                    <ul className="space-y-1 text-xs text-[#1E293B]">
                      {(b.syllabus_semesters || [])
                        .slice(2, 6)
                        .map((s: any) => s.subjects?.[0])
                        .filter(Boolean)
                        .map((sub: string) => (
                          <li key={sub} className="flex items-start gap-2">
                            <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] mt-1.5 shrink-0" />
                            <span>{sub}</span>
                          </li>
                        ))}
                    </ul>
                  </div>

                  <button
                    type="button"
                    onClick={() => {
                      setSelectedSlug(b.slug);
                      setActiveTab("syllabus");
                    }}
                    className="w-full py-2.5 rounded-xl bg-[#EEF2FF] hover:bg-[#4F46E5] text-[#4F46E5] hover:text-white text-xs font-bold transition-colors cursor-pointer"
                  >
                    View Full 8-Semester Syllabus
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ================================================================= */}
        {/* TAB 3: LIVE 2026 SPOT ROUND (ACAP) & 20% ILS SEAT EXPLORER        */}
        {/* ================================================================= */}
        {activeTab === "spot" && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl border border-[#E2E8F0] p-5 sm:p-6 space-y-4 shadow-2xs">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-extrabold text-[#172554]">
                    Official 2026–27 Spot Round (ACAP) Vacancies &amp; 20% ILS Quota Explorer
                  </h2>
                  <p className="text-xs text-[#64748B]">
                    Extracted directly from Official State CET Cell Post-CAP-IV Vacancy &amp; Seat Matrix PDFs. Apply on each college&apos;s website or CET Institute-Level Option Form.
                  </p>
                </div>
                <div className="flex gap-1.5 p-1 bg-[#F8FAFC] rounded-xl border border-[#E2E8F0] w-fit">
                  <button
                    type="button"
                    onClick={() => setSpotMode("acap")}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold cursor-pointer ${
                      spotMode === "acap"
                        ? "bg-[#172554] text-white"
                        : "text-[#64748B] hover:text-[#172554]"
                    }`}
                  >
                    ACAP Spot Vacancies
                  </button>
                  <button
                    type="button"
                    onClick={() => setSpotMode("ils")}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold cursor-pointer ${
                      spotMode === "ils"
                        ? "bg-[#172554] text-white"
                        : "text-[#64748B] hover:text-[#172554]"
                    }`}
                  >
                    20% ILS Quota Seats
                  </button>
                </div>
              </div>

              {/* Filters */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <select
                  value={spotCity}
                  onChange={(e) => setSpotCity(e.target.value)}
                  className="px-3.5 py-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-semibold text-[#172554]"
                >
                  <option value="">All Cities</option>
                  {POPULAR_CITIES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>

                <select
                  value={spotBranchSlug}
                  onChange={(e) => setSpotBranchSlug(e.target.value)}
                  className="px-3.5 py-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-semibold text-[#172554]"
                >
                  <option value="">All Engineering Disciplines</option>
                  {branches.map((b) => (
                    <option key={b.slug} value={b.slug}>
                      {b.short_code} — {b.title}
                    </option>
                  ))}
                </select>

                <div className="relative">
                  <Search
                    size={14}
                    className="absolute left-3 top-1/2 -translate-y-1/2 text-[#64748B]"
                  />
                  <input
                    type="text"
                    value={spotSearch}
                    onChange={(e) => setSpotSearch(e.target.value)}
                    placeholder="Filter by college or DTE code..."
                    className="w-full pl-9 pr-3 py-2.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-xs text-[#1E293B] focus:outline-none focus:border-[#4F46E5]"
                  />
                </div>
              </div>

              {spotData && (
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs pt-1">
                  <span className="text-[#64748B]">
                    Matching courses:{" "}
                    <strong className="text-[#172554]">
                      {Number(spotData.total_matching_courses || 0).toLocaleString()}
                    </strong>{" "}
                    • Total{" "}
                    {spotMode === "ils" ? "20% ILS Seats" : "Post-CAP-IV Vacant Seats"}:{" "}
                    <strong className="text-[#4F46E5] font-mono">
                      {Number(
                        spotMode === "ils"
                          ? spotData.total_ils_seats_in_filter
                          : spotData.total_acap_seats_in_filter
                      ).toLocaleString()}
                    </strong>
                  </span>
                  {spotData.acap_vacancy_pdf_url && (
                    <a
                      href={spotData.acap_vacancy_pdf_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-bold text-[#4F46E5] hover:underline inline-flex items-center gap-1"
                    >
                      Verify Official CET Cell ACAP PDF <ExternalLink size={11} />
                    </a>
                  )}
                </div>
              )}

              {loadingSpot ? (
                <div className="py-10 flex justify-center">
                  <div className="animate-spin rounded-full h-7 w-7 border-b-2 border-[#4F46E5]" />
                </div>
              ) : (
                <>
                  {/* Desktop Table */}
                  <div className="hidden md:block overflow-x-auto">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="border-b border-[#E2E8F0] text-[11px] uppercase tracking-wider text-[#64748B]">
                          <th className="py-2.5 pr-3">College &amp; City</th>
                          <th className="py-2.5 px-3">Branch &amp; Choice Code</th>
                          <th className="py-2.5 px-3">Intake (SI)</th>
                          <th className="py-2.5 px-3">20% ILS Seats</th>
                          <th className="py-2.5 px-3">ACAP Vacant</th>
                          <th className="py-2.5 pl-3 text-right">Apply / Profile</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#E2E8F0]/70">
                        {(spotData?.results || []).map((r: any) => (
                          <tr key={r.choice_code} className="hover:bg-[#F8FAFC]">
                            <td className="py-3 pr-3">
                              <Link
                                href={`/college/${r.college_code}`}
                                className="font-bold text-[#172554] hover:text-[#4F46E5]"
                              >
                                {r.college_name}
                              </Link>
                              <div className="text-[11px] text-[#64748B]">
                                DTE {r.college_code} • {r.city}
                                {r.nirf_median_lpa ? ` • ₹${r.nirf_median_lpa} LPA` : ""}
                              </div>
                            </td>
                            <td className="py-3 px-3">
                              <div className="font-semibold text-[#1E293B]">{r.branch_name}</div>
                              <div className="text-[11px] font-mono text-[#64748B]">
                                Code: {r.choice_code}
                              </div>
                            </td>
                            <td className="py-3 px-3 font-mono font-bold text-[#172554]">
                              {r.sanctioned_intake}
                            </td>
                            <td className="py-3 px-3 font-mono font-semibold text-[#172554]">
                              {r.ils_seats}
                            </td>
                            <td className="py-3 px-3">
                              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-mono font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                                {r.acap_vacant_seats} vacant
                              </span>
                            </td>
                            <td className="py-3 pl-3 text-right">
                              {r.official_website ? (
                                <a
                                  href={r.official_website}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="inline-flex items-center gap-1 font-bold text-[#4F46E5] hover:underline"
                                >
                                  Website <ExternalLink size={11} />
                                </a>
                              ) : (
                                <Link
                                  href={`/college/${r.college_code}`}
                                  className="font-bold text-[#4F46E5] hover:underline"
                                >
                                  Details
                                </Link>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Mobile Cards */}
                  <div className="md:hidden space-y-2.5">
                    {(spotData?.results || []).slice(0, 40).map((r: any) => (
                      <div
                        key={r.choice_code}
                        className="p-3.5 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <Link
                            href={`/college/${r.college_code}`}
                            className="text-xs font-bold text-[#172554] leading-snug"
                          >
                            {r.college_name}
                          </Link>
                          <span className="px-2 py-0.5 rounded-full text-[11px] font-mono font-bold bg-emerald-50 text-emerald-800 border border-emerald-200 shrink-0">
                            {spotMode === "ils"
                              ? `${r.ils_seats} ILS`
                              : `${r.acap_vacant_seats} ACAP`}
                          </span>
                        </div>
                        <div className="text-xs font-semibold text-[#4F46E5]">
                          {r.branch_name}
                        </div>
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#64748B]">
                          <span className="font-mono">
                            DTE {r.college_code} • SI: {r.sanctioned_intake} • ILS: {r.ils_seats}
                          </span>
                          {r.official_website && (
                            <a
                              href={r.official_website}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="font-bold text-[#4F46E5] inline-flex items-center gap-1"
                            >
                              Apply <ExternalLink size={10} />
                            </a>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        <TrustBar
          sources={[
            "AICTE Model Curriculum & SPPU / Mumbai Univ Syllabi",
            "State CET Cell Official 2026–27 Seat Matrix (194,235 Seats)",
            "FE 2026–27 ACAP Vacancy Report (42,842 Spot Seats)",
          ]}
          cutoffYear="2026–27 Academic Curriculum & Seat Matrix"
        />
      </div>
    </div>
  );
}
