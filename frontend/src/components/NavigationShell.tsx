"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import axios from "axios";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Bookmark,
  BookOpen,
  BookOpenCheck,
  Bot,
  Building2,
  Calculator,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Compass,
  CreditCard,
  Crown,
  GitCompare,
  Globe,
  Info,
  Layers,
  LayoutGrid,
  ListOrdered,
  Lock,
  LogIn,
  LogOut,
  MapPin,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Radar,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trash2,
  User,
  Wallet,
  X,
} from "lucide-react";
import BrandLogo from "@/components/BrandLogo";
import UpgradeModal from "@/components/UpgradeModal";
import CommandPalette from "@/components/CommandPalette";
import AIChatbotWidget from "@/components/AIChatbotWidget";
import AuthGate from "@/components/AuthGate";
import { showToast } from "@/components/ui/ToastProvider";
import {
  PlanSession,
  clearStoredPlan,
  getStoredPlan,
  isProActive,
  saveStoredPlan,
} from "@/lib/plan";
import {
  AuthSession,
  clearStoredAuth,
  getStoredAuth,
  installAuthInterceptors,
  logoutFromServer,
  saveStoredAuth,
  syncProfileToCloud,
} from "@/lib/auth";

if (typeof window !== "undefined") {
  installAuthInterceptors();
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

export interface BookmarkedItem {
  key: string;
  college_code: string;
  college_name: string;
  city: string;
  branch: string;
  historical_percentile?: number;
  historical_rank?: number;
  prediction_category?: string;
}

export function getStoredBookmarks(): BookmarkedItem[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem("cap_compass_bookmarks");
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

let _bookmarkSyncTimer: ReturnType<typeof setTimeout> | null = null;

export function saveStoredBookmarks(items: BookmarkedItem[]) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem("cap_compass_bookmarks", JSON.stringify(items));
    window.dispatchEvent(new Event("cap_bookmarks_updated"));

    if (getStoredAuth()?.token) {
      if (_bookmarkSyncTimer) clearTimeout(_bookmarkSyncTimer);
      _bookmarkSyncTimer = setTimeout(() => {
        syncProfileToCloud({ bookmarks: items }).catch(() => undefined);
      }, 650);
    }
  } catch {
    // ignore storage errors
  }
}

interface NavItem {
  href: string;
  label: string;
  desc?: string;
  badge?: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  match: (p: string) => boolean;
}

const NAV_GROUPS: { title: string; items: NavItem[] }[] = [
  {
    title: "Admission Tools",
    items: [
      {
        href: "/pro-command",
        label: "Pro Strategy Lab",
        desc: "R1→R4 sim, Spot sniper & ROI",
        badge: "USP",
        icon: Crown,
        match: (p) => p.startsWith("/pro-command"),
      },
      {
        href: "/ai-chat",
        label: "AI Counsellor",
        desc: "Ask packages, fees, cutoffs & maps",
        badge: "AI",
        icon: Bot,
        match: (p) => p.startsWith("/ai-chat"),
      },
      {
        href: "/all-india",
        label: "All-India (JoSAA)",
        desc: "IIT, NIT, IIIT & NIRF 100",
        badge: "INDIA",
        icon: Globe,
        match: (p) => p.startsWith("/all-india"),
      },
      {
        href: "/",
        label: "MHT-CET Predictor",
        desc: "2023–2026 rank & %ile match",
        icon: Compass,
        match: (p) => p === "/",
      },
      {
        href: "/option-form",
        label: "Option Form",
        desc: "Builder & mistake auditor",
        badge: "PRO",
        icon: ListOrdered,
        match: (p) => p.startsWith("/option-form"),
      },
      {
        href: "/quota-optimizer",
        label: "Quota Unlocker",
        desc: "Home Univ, Ladies & TFWS",
        badge: "PRO",
        icon: Layers,
        match: (p) => p.startsWith("/quota-optimizer"),
      },
      {
        href: "/betterment",
        label: "Betterment Radar",
        desc: "R1 → R4 cutoff drops",
        badge: "PRO",
        icon: Radar,
        match: (p) => p.startsWith("/betterment"),
      },
      {
        href: "/roi-finder",
        label: "ROI & Net Fees",
        desc: "MahaDBT waivers & payback",
        icon: Wallet,
        match: (p) => p.startsWith("/roi-finder"),
      },
      {
        href: "/what-if",
        label: "What-If Simulator",
        desc: "Test ±2 %ile score shifts",
        icon: Activity,
        match: (p) => p.startsWith("/what-if"),
      },
    ],
  },
  {
    title: "Explore & Analytics",
    items: [
      {
        href: "/map",
        label: "College Map",
        desc: "400 interactive campuses",
        icon: MapPin,
        match: (p) => p.startsWith("/map"),
      },
      {
        href: "/explorer",
        label: "College Explorer",
        desc: "400 verified DTE institutes",
        icon: Building2,
        match: (p) => p.startsWith("/explorer") || p.startsWith("/college"),
      },
      {
        href: "/branches",
        label: "Branches & Syllabus",
        desc: "8-sem syllabus, intake & ACAP",
        badge: "NEW",
        icon: BookOpen,
        match: (p) => p.startsWith("/branches"),
      },
      {
        href: "/compare",
        label: "Compare Colleges",
        desc: "Side-by-side up to 4",
        icon: GitCompare,
        match: (p) => p.startsWith("/compare"),
      },
      {
        href: "/analytics",
        label: "Cutoff Analytics",
        desc: "Multi-year trend charts",
        icon: BarChart3,
        match: (p) => p.startsWith("/analytics"),
      },
      {
        href: "/rank-calculator",
        label: "Rank Calculator",
        desc: "Marks & %ile ↔ Rank",
        icon: Calculator,
        match: (p) => p.startsWith("/rank-calculator"),
      },
    ],
  },
  {
    title: "Resources",
    items: [
      {
        href: "/guides",
        label: "Cutoff Guides",
        desc: "CAP R1–R4 & 95%ile guides",
        icon: Layers,
        match: (p) => p.startsWith("/guides"),
      },
      {
        href: "/cap-guide",
        label: "CAP Guide",
        desc: "Documents & CAP steps",
        icon: BookOpenCheck,
        match: (p) => p.startsWith("/cap-guide"),
      },
      {
        href: "/pricing",
        label: "Plans & Pricing",
        desc: "CAP Pro & VIP passes",
        icon: CreditCard,
        match: (p) => p.startsWith("/pricing"),
      },
      {
        href: "/about",
        label: "About Platform",
        desc: "Creator & WhatsApp desk",
        icon: Info,
        match: (p) => p.startsWith("/about"),
      },
    ],
  },
];

function getBreadcrumbLabel(pathname: string): { section: string; page: string } {
  if (!pathname || pathname === "/") return { section: "Admission Tools", page: "MHT-CET Predictor" };
  if (pathname.startsWith("/ai-chat")) return { section: "Admission Tools", page: "CAP Compass AI Counsellor" };
  if (pathname.startsWith("/pro-command")) return { section: "Paid USP Suite", page: "Pro Strategy Lab & VIP Command" };
  if (pathname.startsWith("/all-india")) return { section: "All-India Engineering", page: "JoSAA, CSAB, NIRF & 28 States" };
  if (pathname.startsWith("/option-form")) return { section: "Admission Tools", page: "Option Form & Auditor" };
  if (pathname.startsWith("/quota-optimizer")) return { section: "Admission Tools", page: "Multi-Quota & TFWS Unlocker" };
  if (pathname.startsWith("/betterment")) return { section: "Admission Tools", page: "Betterment Radar" };
  if (pathname.startsWith("/roi-finder")) return { section: "Admission Tools", page: "Scholarship & ROI Finder" };
  if (pathname.startsWith("/what-if")) return { section: "Admission Tools", page: "What-If Simulator" };
  if (pathname.startsWith("/map")) return { section: "Explore & Analytics", page: "Interactive College Map" };
  if (pathname.startsWith("/explorer")) return { section: "Explore & Analytics", page: "College Explorer" };
  if (pathname.startsWith("/branches")) return { section: "Explore & Analytics", page: "Branches, Syllabus & Intake" };
  if (pathname.startsWith("/college/")) {
    const code = pathname.split("/")[2] || "";
    return { section: "College Explorer", page: `Institute DTE ${code}` };
  }
  if (pathname.startsWith("/compare")) return { section: "Explore & Analytics", page: "Compare Colleges" };
  if (pathname.startsWith("/analytics")) return { section: "Explore & Analytics", page: "Cutoff Analytics" };
  if (pathname.startsWith("/rank-calculator")) return { section: "Explore & Analytics", page: "Rank Calculator" };
  if (pathname.startsWith("/guides")) return { section: "Resources", page: "Cutoff & Predictor Guides" };
  if (pathname.startsWith("/cap-guide")) return { section: "Resources", page: "CAP Guide & Checklist" };
  if (pathname.startsWith("/pricing")) return { section: "Resources", page: "Plans & Pricing" };
  if (pathname.startsWith("/about")) return { section: "Resources", page: "About CAP Compass" };
  if (pathname.startsWith("/login")) return { section: "Account", page: "Student Portal" };
  if (pathname.startsWith("/admin")) return { section: "Administration", page: "Executive & Security Console" };
  return { section: "Workspace", page: "CAP Compass" };
}

export default function NavigationShell({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname() || "/";
  const router = useRouter();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [modalType, setModalType] = useState<
    null | "how-it-works" | "shortlist" | "terms" | "privacy" | "disclaimer"
  >(null);
  const [bookmarks, setBookmarks] = useState<BookmarkedItem[]>([]);
  const [planSession, setPlanSession] = useState<PlanSession>({ plan: "free" });
  const [authSession, setAuthSession] = useState<AuthSession | null>(null);
  const [authHydrated, setAuthHydrated] = useState(false);
  const [upgradeOpen, setUpgradeOpen] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [upgradePlan, setUpgradePlan] = useState<"pro" | "vip">("pro");
  const [upgradeReason, setUpgradeReason] = useState<string | undefined>(undefined);

  useEffect(() => {
    try {
      const savedCollapse = window.localStorage.getItem("cap_sidebar_collapsed");
      if (savedCollapse === "1") setSidebarCollapsed(true);
    } catch {
      // ignore
    }

    installAuthInterceptors();
    const sync = () => setBookmarks(getStoredBookmarks());
    const syncPlan = () => setPlanSession(getStoredPlan());
    const syncAuth = () => setAuthSession(getStoredAuth());
    const onOpenUpgrade = (e: Event) => {
      if (!getStoredAuth()?.token) {
        router.push("/login");
        return;
      }
      const custom = e as CustomEvent<{ plan?: "pro" | "vip"; reason?: string }>;
      setUpgradePlan(custom.detail?.plan || "pro");
      setUpgradeReason(custom.detail?.reason);
      setUpgradeOpen(true);
    };
    sync();
    syncPlan();
    syncAuth();
    setAuthHydrated(true);

    const verifyStoredGoogleSession = async () => {
      const curAuth = getStoredAuth();
      if (!curAuth?.token) return;
      try {
        const res = await axios.get(`${API_BASE}/auth/me`, {
          headers: { Authorization: `Bearer ${curAuth.token}` },
        });
        if (res.data?.user) {
          saveStoredAuth({ token: curAuth.token, user: res.data.user });
        }
        if (res.data?.entitlement?.entitlement_token) {
          const ent = res.data.entitlement;
          const ownerEmail = (
            ent.owner_email ||
            res.data?.user?.email ||
            curAuth.user.email ||
            ""
          )
            .trim()
            .toLowerCase();
          saveStoredPlan({
            plan: ent.plan,
            accessKey: ent.access_key,
            entitlementToken: ent.entitlement_token,
            ownerEmail,
            fullName: ent.full_name,
            status: "approved",
            utrNumber: ent.utr_number,
          });
        } else {
          // Signed-in Google user does not own an approved Pro/VIP pass — purge any stale local pass
          clearStoredPlan();
        }
      } catch (err: any) {
        if (err?.response?.status === 401) {
          clearStoredAuth();
        }
      }
    };
    verifyStoredGoogleSession();

    const verifyStoredEntitlement = async () => {
      const current = getStoredPlan();
      const activeAuth = getStoredAuth();
      if (current.plan === "pro" || current.plan === "vip") {
        if (!current.entitlementToken || !current.entitlementToken.startsWith("v1.")) {
          clearStoredPlan();
          return;
        }
        // If signed in with Google and local plan lacks matching ownerEmail, skip until /auth/me resolves
        if (
          activeAuth?.user?.email &&
          (!current.ownerEmail ||
            current.ownerEmail.trim().toLowerCase() !==
              activeAuth.user.email.trim().toLowerCase())
        ) {
          return;
        }
        try {
          const headers: Record<string, string> = {};
          if (activeAuth?.token) {
            headers["Authorization"] = `Bearer ${activeAuth.token}`;
          }
          const res = await axios.post(
            `${API_BASE}/payments/verify-token`,
            {
              entitlement_token: current.entitlementToken,
            },
            { headers }
          );
          if (!res.data?.valid) {
            clearStoredPlan();
          } else if (res.data?.owner_email && current.ownerEmail !== res.data.owner_email) {
            saveStoredPlan({ ...current, ownerEmail: res.data.owner_email });
          }
        } catch {
          // keep current signed session if backend temporarily unavailable
        }
      }
    };
    verifyStoredEntitlement();

    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (getStoredAuth()?.token) {
          setCmdOpen((prev) => !prev);
        }
      }
    };

    window.addEventListener("cap_bookmarks_updated", sync);
    window.addEventListener("cap_plan_updated", syncPlan);
    window.addEventListener("cap_auth_updated", syncAuth);
    window.addEventListener("cap_open_upgrade_modal", onOpenUpgrade);
    window.addEventListener("storage", sync);
    window.addEventListener("storage", syncPlan);
    window.addEventListener("storage", syncAuth);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("cap_bookmarks_updated", sync);
      window.removeEventListener("cap_plan_updated", syncPlan);
      window.removeEventListener("cap_auth_updated", syncAuth);
      window.removeEventListener("cap_open_upgrade_modal", onOpenUpgrade);
      window.removeEventListener("storage", sync);
      window.removeEventListener("storage", syncPlan);
      window.removeEventListener("storage", syncAuth);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, []);

  const toggleSidebar = () => {
    setSidebarCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem("cap_sidebar_collapsed", next ? "1" : "0");
      } catch {
        // ignore
      }
      return next;
    });
  };

  const removeBookmark = (key: string) => {
    const updated = bookmarks.filter((b) => b.key !== key);
    saveStoredBookmarks(updated);
    showToast("Removed from shortlist", "info");
  };

  const compareShortlisted = () => {
    const uniqueCodes = Array.from(
      new Set(bookmarks.map((b) => b.college_code))
    ).slice(0, 4);
    setModalType(null);
    if (uniqueCodes.length > 0) {
      router.push(`/compare?colleges=${uniqueCodes.join(",")}`);
    } else {
      router.push("/compare");
    }
  };

  const handleQuickSignOut = async () => {
    setProfileOpen(false);
    await logoutFromServer();
    showToast("Signed out safely", "success", "Your session token was revoked on the server.");
  };

  const isSignedIn = Boolean(authSession?.token);
  const isPublicCrawlableRoute =
    pathname === "/" ||
    pathname.startsWith("/guides") ||
    pathname.startsWith("/cap-guide") ||
    pathname.startsWith("/pricing") ||
    pathname.startsWith("/about");
  const isPublicRoute =
    pathname.startsWith("/login") || pathname.startsWith("/admin");
  const proActive = isSignedIn && isProActive(planSession);
  const userRole = authSession?.user?.role || "student";
  const isStaffAdmin = userRole === "admin" || userRole === "super_admin";
  const crumb = getBreadcrumbLabel(pathname);

  // Close mobile drawer & profile popover cleanly on route navigation, and lock background scroll when drawer is open
  useEffect(() => {
    setMobileOpen(false);
    setProfileOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (typeof document === "undefined") return;
    if (mobileOpen || modalType) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [mobileOpen, modalType]);

  const tabletQuickLinks = [
    { href: "/pro-command", label: "Pro Lab", match: (p: string) => p.startsWith("/pro-command") },
    { href: "/ai-chat", label: "AI Chat", match: (p: string) => p.startsWith("/ai-chat") },
    { href: "/all-india", label: "All-India", match: (p: string) => p.startsWith("/all-india") },
    { href: "/", label: "MHT-CET", match: (p: string) => p === "/" },
    { href: "/branches", label: "Branches & Syllabus", match: (p: string) => p.startsWith("/branches") },
    { href: "/option-form", label: "Option Form", match: (p: string) => p.startsWith("/option-form") },
    { href: "/quota-optimizer", label: "Quota Unlocker", match: (p: string) => p.startsWith("/quota-optimizer") },
    { href: "/betterment", label: "Betterment", match: (p: string) => p.startsWith("/betterment") },
    { href: "/roi-finder", label: "ROI & Fees", match: (p: string) => p.startsWith("/roi-finder") },
    { href: "/explorer", label: "Explorer", match: (p: string) => p.startsWith("/explorer") || p.startsWith("/college") },
    { href: "/compare", label: "Compare", match: (p: string) => p.startsWith("/compare") },
    { href: "/map", label: "Map", match: (p: string) => p.startsWith("/map") },
  ];

  // Distraction-free full-viewport authentication screen on protected workspace routes when signed out
  if (!pathname.startsWith("/admin") && !isPublicCrawlableRoute) {
    if (!authHydrated) {
      return (
        <div className="min-h-screen hero-mesh-bg flex items-center justify-center">
          <div className="flex items-center gap-2.5 px-4 py-2.5 rounded-full bg-white border border-[#E2E8F0] shadow-2xs text-xs font-semibold text-[#475569]">
            <span className="w-3.5 h-3.5 rounded-full border-2 border-[#4F46E5] border-t-transparent animate-spin" />
            <span>Loading workspace…</span>
          </div>
        </div>
      );
    }
    if (!isSignedIn) {
      return <AuthGate pageName={crumb.page} />;
    }
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#1E293B] flex">
      {/* ENTERPRISE DESKTOP SIDEBAR (lg: >= 1024px) */}
      <aside
        aria-label="Primary Sidebar Navigation"
        className={`hidden lg:flex flex-col fixed inset-y-0 left-0 z-40 bg-white border-r border-[#E2E8F0] shadow-[1px_0_8px_rgba(15,23,42,0.02)] transition-[width] duration-250 ease-[cubic-bezier(0.22,1,0.36,1)] print:hidden ${
          sidebarCollapsed ? "w-[72px]" : "w-[256px]"
        }`}
      >
        {/* Sidebar Header + Brand Logo */}
        <div
          className={`h-14 border-b border-[#E2E8F0] flex items-center shrink-0 ${
            sidebarCollapsed ? "justify-center px-2" : "justify-between px-4"
          }`}
        >
          <Link
            href="/"
            className="flex items-center min-w-0 focus:outline-none"
            aria-label="CAP Compass Home"
          >
            <BrandLogo
              variant={sidebarCollapsed ? "icon" : "compact"}
              theme="light"
              size="sm"
            />
          </Link>
          {!sidebarCollapsed && (
            <button
              type="button"
              onClick={toggleSidebar}
              title="Collapse sidebar"
              aria-label="Collapse sidebar"
              className="p-1.5 rounded-lg text-[#64748B] hover:text-[#172554] hover:bg-[#F8FAFC] transition-colors cursor-pointer"
            >
              <PanelLeftClose size={16} />
            </button>
          )}
        </div>

        {/* Scrollable Navigation Sections */}
        <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-5">
          {sidebarCollapsed && (
            <div className="flex justify-center pb-1">
              <button
                type="button"
                onClick={toggleSidebar}
                title="Expand sidebar"
                aria-label="Expand sidebar"
                className="p-2 rounded-lg text-[#64748B] hover:text-[#172554] hover:bg-[#EEF2FF] transition-colors cursor-pointer"
              >
                <PanelLeftOpen size={17} />
              </button>
            </div>
          )}

          {NAV_GROUPS.map((group) => (
            <div key={group.title} className="space-y-1">
              {!sidebarCollapsed && (
                <div className="px-2.5 pb-1 text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
                  {group.title}
                </div>
              )}
              {group.items.map((item) => {
                const active = item.match(pathname);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    title={sidebarCollapsed ? item.label : undefined}
                    className={`relative group flex items-center rounded-xl transition-colors duration-150 ${
                      sidebarCollapsed
                        ? "justify-center p-2.5"
                        : "justify-between px-2.5 py-2 gap-2.5"
                    } ${
                      active
                        ? "text-[#4F46E5] font-semibold"
                        : "text-[#1E293B] hover:bg-[#F8FAFC] hover:text-[#172554] font-medium"
                    }`}
                  >
                    {active && (
                      <motion.span
                        layoutId="desktop-sidebar-active"
                        transition={{ type: "spring", stiffness: 430, damping: 34 }}
                        className="absolute inset-0 rounded-xl bg-[#EEF2FF] border border-[#4F46E5]/15 -z-10"
                      />
                    )}
                    <span className="flex items-center gap-2.5 min-w-0">
                      <Icon
                        size={17}
                        className={`shrink-0 transition-transform duration-150 group-hover:scale-105 ${
                          active
                            ? "text-[#4F46E5]"
                            : "text-[#64748B] group-hover:text-[#172554]"
                        }`}
                      />
                      {!sidebarCollapsed && (
                        <span className="text-[13px] truncate">{item.label}</span>
                      )}
                    </span>
                    {!sidebarCollapsed && !isSignedIn ? (
                      <Lock size={12} className="text-[#94A3B8] shrink-0" />
                    ) : (
                      !sidebarCollapsed &&
                      item.badge && (
                        <span
                          className={`text-[9px] font-mono font-bold px-1.5 py-0.5 rounded-md ${
                            active
                              ? "bg-[#4F46E5] text-white"
                              : "bg-[#EEF2FF] text-[#4F46E5]"
                          }`}
                        >
                          {item.badge}
                        </span>
                      )
                    )}
                  </Link>
                );
              })}
            </div>
          ))}

          {/* Role-Based Administration Section (Prominently visible to admin / super_admin) */}
          {isStaffAdmin && (
            <div className="space-y-1 pt-2 border-t border-[#E2E8F0]">
              {!sidebarCollapsed && (
                <div className="px-2.5 pb-1 text-[10px] font-bold uppercase tracking-wider text-[#4F46E5]">
                  Administration
                </div>
              )}
              <Link
                href="/admin"
                title={sidebarCollapsed ? "Admin & Security Console" : undefined}
                className={`flex items-center rounded-xl transition-all ${
                  sidebarCollapsed
                    ? "justify-center p-2.5"
                    : "justify-between px-2.5 py-2 gap-2.5"
                } ${
                  pathname.startsWith("/admin")
                    ? "bg-[#172554] text-white font-semibold"
                    : "bg-[#EEF2FF]/70 text-[#172554] hover:bg-[#EEF2FF] font-semibold"
                }`}
              >
                <span className="flex items-center gap-2.5 min-w-0">
                  <ShieldCheck size={17} className="shrink-0" />
                  {!sidebarCollapsed && (
                    <span className="text-[13px] truncate">Admin Console</span>
                  )}
                </span>
                {!sidebarCollapsed && (
                  <span
                    className={`text-[9px] font-mono font-bold uppercase px-1.5 py-0.5 rounded-md ${
                      pathname.startsWith("/admin")
                        ? "bg-[#4F46E5] text-white"
                        : "bg-[#172554] text-white"
                    }`}
                  >
                    {userRole === "super_admin" ? "SUPER" : "ADMIN"}
                  </span>
                )}
              </Link>
            </div>
          )}
        </nav>

        {/* Bottom Sidebar Plan Card */}
        <div className="p-3 border-t border-[#E2E8F0] shrink-0">
          {!isSignedIn ? (
            <Link
              href="/login"
              title="Sign in with Google to access all tools"
              className={`w-full rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors ${
                sidebarCollapsed ? "p-2.5" : "py-2.5 px-3"
              }`}
            >
              <LogIn size={14} />
              {!sidebarCollapsed && <span>Sign In to Unlock</span>}
            </Link>
          ) : sidebarCollapsed ? (
            <button
              type="button"
              onClick={() => {
                setUpgradePlan("pro");
                setUpgradeReason(undefined);
                setUpgradeOpen(true);
              }}
              title={proActive ? `${planSession.plan.toUpperCase()} Pass Active` : "Upgrade to CAP Pro"}
              className={`w-full p-2.5 rounded-xl flex items-center justify-center cursor-pointer transition-colors ${
                proActive
                  ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                  : "bg-[#4F46E5] hover:bg-[#4338CA] text-white"
              }`}
            >
              <Sparkles size={16} />
            </button>
          ) : proActive ? (
            <button
              type="button"
              onClick={() => setUpgradeOpen(true)}
              className="w-full p-3 rounded-xl bg-emerald-50 hover:bg-emerald-100/80 border border-emerald-200 text-left transition-colors cursor-pointer"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-emerald-800">
                  {planSession.plan === "vip" ? "VIP Pass Active" : "CAP Pro Active"}
                </span>
                <CheckCircle2 size={14} className="text-emerald-600" />
              </div>
              <div className="text-[11px] text-emerald-700/80 mt-0.5">
                Full 2026 CAP Season unlocked
              </div>
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setUpgradePlan("pro");
                setUpgradeReason(undefined);
                setUpgradeOpen(true);
              }}
              className="w-full py-2.5 px-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
            >
              <Sparkles size={13} /> Unlock Pro • ₹199
            </button>
          )}
        </div>
      </aside>

      {/* RIGHT WORKSPACE COLUMN */}
      <div
        className={`flex-1 flex flex-col min-w-0 min-h-screen transition-[padding-left] duration-250 ease-[cubic-bezier(0.22,1,0.36,1)] print:pl-0 ${
          sidebarCollapsed ? "lg:pl-[72px]" : "lg:pl-[256px]"
        }`}
      >
        {/* TOP WORKSPACE HEADER */}
        <header className="sticky top-0 z-30 glass-bar border-b border-[#E2E8F0]/90 print:hidden">
          <div className="h-14 px-3 sm:px-5 flex items-center justify-between gap-2 sm:gap-3">
          {/* Left: Mobile/Tablet Menu + Brand OR Breadcrumb */}
          <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen((prev) => !prev)}
              className="lg:hidden inline-flex items-center gap-1.5 px-2.5 py-1.5 -ml-1 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] hover:bg-white text-[#172554] cursor-pointer shrink-0"
              aria-label="Toggle navigation menu"
            >
              {mobileOpen ? <X size={18} /> : <Menu size={18} />}
              <span className="hidden sm:inline text-xs font-semibold">Menu</span>
            </button>
            <Link href="/" className="md:hidden flex items-center shrink-0">
              <BrandLogo variant="compact" theme="light" size="sm" />
            </Link>

            {/* Tablet & Desktop Breadcrumbs */}
            <nav
              aria-label="Breadcrumb"
              className="hidden md:flex items-center gap-1.5 text-xs min-w-0"
            >
              <span className="text-[#64748B] font-medium whitespace-nowrap">
                {crumb.section}
              </span>
              <ChevronRight size={13} className="text-[#CBD5E1] shrink-0" />
              <span className="text-[#172554] font-semibold truncate">
                {crumb.page}
              </span>
            </nav>
          </div>

          {/* Right: Global Search, Shortlist & Profile Menu */}
          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            {/* Global Command Search Trigger (Logged-in users only) */}
            {isSignedIn && (
              <button
                type="button"
                onClick={() => setCmdOpen(true)}
                title="Search colleges or tools (Ctrl+K)"
                className="flex items-center gap-2 px-2.5 sm:px-3 py-1.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] hover:bg-white hover:border-[#CBD5E1] text-[#64748B] hover:text-[#172554] transition-all cursor-pointer"
              >
                <Search size={14} className="text-[#4F46E5] shrink-0" />
                <span className="hidden md:inline text-xs font-medium pr-2">
                  Search...
                </span>
                <kbd className="hidden lg:inline-flex items-center text-[10px] font-mono font-semibold text-[#64748B] bg-white px-1.5 py-0.5 rounded border border-[#E2E8F0]">
                  Ctrl K
                </kbd>
              </button>
            )}

            {/* Shortlist Button (Logged-in users only) */}
            {isSignedIn && (
              <button
                type="button"
                onClick={() => setModalType("shortlist")}
                title="Saved Shortlist"
                aria-label="Open saved shortlist"
                className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border border-[#E2E8F0] bg-white hover:bg-[#F8FAFC] text-[#1E293B] transition-colors cursor-pointer"
              >
                <Bookmark
                  size={15}
                  className={
                    bookmarks.length > 0
                      ? "text-[#4F46E5] fill-[#4F46E5]"
                      : "text-[#64748B]"
                  }
                />
                <span className="hidden xl:inline text-xs font-semibold">
                  Shortlist
                </span>
                <span
                  className={`font-mono text-[11px] font-bold px-1.5 py-0.2 rounded-md ${
                    bookmarks.length > 0
                      ? "bg-[#4F46E5] text-white"
                      : "bg-[#F1F5F9] text-[#64748B]"
                  }`}
                >
                  {bookmarks.length}
                </span>
              </button>
            )}

            {/* Profile Menu / Sign In */}
            {authSession ? (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setProfileOpen((p) => !p)}
                  className="flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-xl border border-[#E2E8F0] bg-white hover:bg-[#F8FAFC] transition-colors cursor-pointer"
                >
                  {authSession.user.avatar_url ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={authSession.user.avatar_url}
                      alt={authSession.user.full_name}
                      referrerPolicy="no-referrer"
                      className="w-6 h-6 rounded-lg object-cover shrink-0"
                    />
                  ) : (
                    <span className="w-6 h-6 rounded-lg bg-[#172554] text-white text-[11px] font-bold flex items-center justify-center shrink-0">
                      {authSession.user.full_name.charAt(0).toUpperCase()}
                    </span>
                  )}
                  <span className="hidden sm:inline text-xs font-semibold text-[#172554] max-w-[84px] truncate">
                    {authSession.user.full_name.split(" ")[0]}
                  </span>
                  <ChevronDown size={13} className="text-[#64748B] hidden sm:inline" />
                </button>

                <AnimatePresence>
                  {profileOpen && (
                    <>
                      <div
                        className="fixed inset-0 z-40"
                        onClick={() => setProfileOpen(false)}
                      />
                      <motion.div
                        initial={{ opacity: 0, scale: 0.96, y: -6 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.96, y: -4 }}
                        transition={{ duration: 0.16, ease: [0.16, 1, 0.3, 1] }}
                        className="absolute right-0 top-11 w-64 bg-white rounded-2xl border border-[#E2E8F0] shadow-xl p-2 z-50 space-y-1 origin-top-right"
                      >
                        <div className="px-3 py-2.5 border-b border-[#E2E8F0]">
                          <div className="text-xs font-bold text-[#172554] truncate">
                            {authSession.user.full_name}
                          </div>
                          <div className="text-[11px] font-mono text-[#64748B] truncate">
                            {authSession.user.email}
                          </div>
                          <div className="flex items-center gap-1.5 mt-1.5">
                            <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-full bg-[#EEF2FF] text-[#4F46E5]">
                              {userRole}
                            </span>
                            <span className="text-[10px] font-mono font-bold uppercase px-2 py-0.5 rounded-full bg-[#F8FAFC] text-[#64748B] border border-[#E2E8F0]">
                              {planSession.plan}
                            </span>
                          </div>
                        </div>
                        <Link
                          href="/login"
                          onClick={() => setProfileOpen(false)}
                          className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-[#1E293B] hover:bg-[#F8FAFC]"
                        >
                          <User size={14} className="text-[#64748B]" /> My Student Portal
                        </Link>
                        {isStaffAdmin && (
                          <Link
                            href="/admin"
                            onClick={() => setProfileOpen(false)}
                            className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-[#4F46E5] bg-[#EEF2FF]/60 hover:bg-[#EEF2FF]"
                          >
                            <ShieldCheck size={14} /> Executive Admin Console
                          </Link>
                        )}
                        <button
                          type="button"
                          onClick={() => {
                            setProfileOpen(false);
                            setUpgradeOpen(true);
                          }}
                          className="w-full flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-[#1E293B] hover:bg-[#F8FAFC] cursor-pointer text-left"
                        >
                          <Sparkles size={14} className="text-[#4F46E5]" />
                          {proActive ? "Manage Pro Pass" : "Upgrade to CAP Pro"}
                        </button>
                        <div className="pt-1 border-t border-[#E2E8F0]">
                          <button
                            type="button"
                            onClick={handleQuickSignOut}
                            className="w-full flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-red-600 hover:bg-red-50 cursor-pointer text-left"
                          >
                            <LogOut size={14} /> Sign Out &amp; Revoke Session
                          </button>
                        </div>
                      </motion.div>
                    </>
                  )}
                </AnimatePresence>
              </div>
            ) : (
              <Link
                href="/login"
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs font-semibold transition-colors whitespace-nowrap shadow-2xs"
              >
                <LogIn size={13} />
                <span>Sign In</span>
              </Link>
            )}
          </div>
          </div>

          {/* DEDICATED TABLET QUICK-SWITCH BAR (768px <= width < 1024px) */}
          <div className="hidden md:flex lg:hidden items-center gap-1.5 px-4 py-2 border-t border-[#E2E8F0]/70 overflow-x-auto no-scrollbar bg-[#F8FAFC]/80">
            {tabletQuickLinks.map((q) => {
              const active = q.match(pathname);
              return (
                <Link
                  key={q.href}
                  href={q.href}
                  className={`relative px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                    active
                      ? "text-white"
                      : "bg-white text-[#64748B] hover:text-[#172554] border border-[#E2E8F0]"
                  }`}
                >
                  {active && (
                    <motion.span
                      layoutId="tablet-quick-pill"
                      transition={{ type: "spring", stiffness: 450, damping: 34 }}
                      className="absolute inset-0 rounded-lg bg-[#172554] shadow-2xs"
                    />
                  )}
                  <span className="relative z-10">{q.label}</span>
                </Link>
              );
            })}
          </div>
        </header>

        {/* MOBILE & TABLET SLIDE-OVER NAVIGATION DRAWER (< 1024px) */}
        <AnimatePresence>
          {mobileOpen && (
            <div className="lg:hidden fixed inset-0 z-50 flex">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.18 }}
                className="fixed inset-0 bg-[#0F172A]/45"
                onClick={() => setMobileOpen(false)}
              />
              <motion.div
                initial={{ x: "-100%" }}
                animate={{ x: 0 }}
                exit={{ x: "-100%" }}
                transition={{ type: "spring", stiffness: 420, damping: 36 }}
                className="relative z-10 w-[86vw] max-w-sm bg-white h-full border-r border-[#E2E8F0] shadow-2xl flex flex-col"
              >
              <div className="h-14 px-4 border-b border-[#E2E8F0] flex items-center justify-between shrink-0">
                <BrandLogo variant="compact" theme="light" size="sm" />
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  className="p-2 rounded-lg text-[#64748B] hover:text-[#172554] hover:bg-[#F8FAFC] cursor-pointer"
                  aria-label="Close navigation menu"
                >
                  <X size={20} />
                </button>
              </div>
              <div className="flex-1 overflow-y-auto p-3.5 space-y-4">
                {NAV_GROUPS.map((group) => (
                  <div key={group.title} className="space-y-1">
                    <div className="px-2.5 text-[10px] font-bold uppercase tracking-wider text-[#64748B]">
                      {group.title}
                    </div>
                    <div className="space-y-0.5">
                      {group.items.map((item) => {
                        const active = item.match(pathname);
                        const Icon = item.icon;
                        return (
                          <Link
                            key={item.href}
                            href={item.href}
                            onClick={() => setMobileOpen(false)}
                            className={`flex items-center justify-between px-3 py-2 rounded-xl transition-colors ${
                              active
                                ? "bg-[#EEF2FF] text-[#4F46E5] font-semibold"
                                : "text-[#1E293B] hover:bg-[#F8FAFC] font-medium"
                            }`}
                          >
                            <span className="flex items-center gap-2.5 min-w-0">
                              <Icon
                                size={17}
                                className={
                                  active ? "text-[#4F46E5]" : "text-[#64748B]"
                                }
                              />
                              <span className="text-[13px] truncate">
                                {item.label}
                              </span>
                            </span>
                            {item.badge && (
                              <span className="text-[9px] font-mono font-bold px-1.5 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5]">
                                {item.badge}
                              </span>
                            )}
                          </Link>
                        );
                      })}
                    </div>
                  </div>
                ))}

                {isStaffAdmin && (
                  <div className="pt-2 border-t border-[#E2E8F0]">
                    <Link
                      href="/admin"
                      onClick={() => setMobileOpen(false)}
                      className="flex items-center justify-between px-3 py-2 rounded-xl bg-[#172554] text-white text-xs font-semibold"
                    >
                      <span className="flex items-center gap-2.5">
                        <ShieldCheck size={16} /> Admin Console
                      </span>
                      <span className="text-[9px] font-mono uppercase bg-[#4F46E5] px-1.5 py-0.5 rounded">
                        {userRole}
                      </span>
                    </Link>
                  </div>
                )}
              </div>

              <div className="p-3.5 border-t border-[#E2E8F0] shrink-0 bg-[#F8FAFC]">
                {isSignedIn ? (
                  <div className="grid grid-cols-2 gap-2">
                    <Link
                      href="/login"
                      onClick={() => setMobileOpen(false)}
                      className="text-center py-2.5 px-2 rounded-xl bg-white border border-[#E2E8F0] text-xs font-semibold text-[#172554] truncate"
                    >
                      {authSession!.user.full_name.split(" ")[0]}
                    </Link>
                    <button
                      type="button"
                      onClick={() => {
                        setMobileOpen(false);
                        setUpgradeOpen(true);
                      }}
                      className="py-2.5 px-2 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-semibold cursor-pointer truncate"
                    >
                      {proActive ? "Pro Active" : "Unlock Pro • ₹199"}
                    </button>
                  </div>
                ) : (
                  <Link
                    href="/login"
                    onClick={() => setMobileOpen(false)}
                    className="w-full py-2.5 px-3 rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs font-semibold flex items-center justify-center gap-1.5"
                  >
                    <LogIn size={14} /> Sign In with Google to Unlock
                  </Link>
                )}
              </div>
              </motion.div>
            </div>
          )}
        </AnimatePresence>

        {/* MAIN PAGE CONTENT WITH SILKY GPU ROUTE ENTRANCE */}
        <motion.main
          key={pathname}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
          className={`flex-1 flex flex-col min-w-0 ${
            pathname.startsWith("/ai-chat") ? "" : "pb-2 md:pb-0"
          }`}
        >
          {children}
        </motion.main>

        {/* COMPACT ENTERPRISE FOOTER (hidden on full-viewport /ai-chat workspace) */}
        {!pathname.startsWith("/ai-chat") && (
        <footer className="bg-white border-t border-[#E2E8F0] py-5 pb-24 md:pb-5 text-xs text-[#64748B] print:hidden">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <BrandLogo variant="compact" theme="light" size="sm" />
              <span className="text-[#CBD5E1]">|</span>
              <span>
                &copy; {new Date().getFullYear()}{" "}
                <Link href="/about" className="font-semibold text-[#172554] hover:text-[#4F46E5]">
                  Arsh Shaikh
                </Link>
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
              <Link href="/guides" className="hover:text-[#4F46E5] font-medium text-[#172554]">
                Cutoff Guides
              </Link>
              <Link href="/pricing" className="hover:text-[#4F46E5] font-semibold text-[#4F46E5]">
                Pricing
              </Link>
              <Link href="/cap-guide" className="hover:text-[#4F46E5]">
                CAP Guide
              </Link>
              <button
                type="button"
                onClick={() => setModalType("privacy")}
                className="hover:text-[#4F46E5] cursor-pointer"
              >
                Privacy
              </button>
              <button
                type="button"
                onClick={() => setModalType("terms")}
                className="hover:text-[#4F46E5] cursor-pointer"
              >
                Terms
              </button>
              <button
                type="button"
                onClick={() => setModalType("disclaimer")}
                className="hover:text-[#4F46E5] cursor-pointer"
              >
                Disclaimer
              </button>
                <Link href="/admin" className="hover:text-[#172554]">
                  Admin
                </Link>
              </div>
            </div>
          </footer>
        )}
      </div>

      {/* INFO & SHORTLIST MODALS */}
      <AnimatePresence>
        {modalType && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.16 }}
            className="fixed inset-0 bg-[#0F172A]/45 z-50 flex items-center justify-center p-3 sm:p-4"
            role="dialog"
            aria-modal="true"
            onClick={() => setModalType(null)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: 10 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.97, y: 6 }}
              transition={{ type: "spring", stiffness: 420, damping: 32 }}
              className="bg-white rounded-2xl border border-[#E2E8F0] shadow-2xl max-w-2xl w-full max-h-[88dvh] overflow-y-auto p-5 sm:p-6 md:p-8"
              onClick={(e) => e.stopPropagation()}
            >
            <div className="flex items-center justify-between mb-6 pb-4 border-b border-[#E2E8F0]">
              <div className="flex items-center gap-2.5">
                {modalType === "shortlist" ? (
                  <Bookmark className="text-[#4F46E5]" size={20} />
                ) : modalType === "disclaimer" ? (
                  <ShieldAlert className="text-orange-600" size={20} />
                ) : (
                  <Info className="text-[#4F46E5]" size={20} />
                )}
                <h3 className="text-lg font-bold text-[#172554]">
                  {modalType === "how-it-works" && "How CAP Compass Works"}
                  {modalType === "shortlist" &&
                    `Saved Option Shortlist (${bookmarks.length})`}
                  {modalType === "terms" && "Terms of Service"}
                  {modalType === "privacy" && "Privacy Policy"}
                  {modalType === "disclaimer" &&
                    "Official CAP Counselling Disclaimer"}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setModalType(null)}
                className="p-1.5 rounded-lg text-[#64748B] hover:text-[#172554] hover:bg-[#F8FAFC] cursor-pointer"
                aria-label="Close modal"
              >
                <X size={18} />
              </button>
            </div>

            {modalType === "how-it-works" && (
              <div className="space-y-5 text-sm text-[#64748B] leading-relaxed">
                <p>
                  <strong className="text-[#172554]">CAP Compass</strong> is an
                  engineering admission decision-support platform built on{" "}
                  <strong className="text-[#172554]">
                    198,336 official MHT-CET CAP cutoff records
                  </strong>{" "}
                  spanning 2023–2026 across CAP Rounds 1, 2, 3, and 4.
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                  <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                    <div className="font-bold text-[#172554] mb-1 flex items-center gap-1.5 text-xs">
                      <CheckCircle2 size={15} className="text-emerald-600" /> 1.
                      Smart Category Calibration
                    </div>
                    <p className="text-xs">
                      When an institute only publishes State-Level seats, CAP
                      Compass calibrates an estimated cutoff for your quota and
                      transparently marks it with an <code>*Est</code> tag.
                    </p>
                  </div>
                  <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0]">
                    <div className="font-bold text-[#172554] mb-1 flex items-center gap-1.5 text-xs">
                      <CheckCircle2 size={15} className="text-[#4F46E5]" /> 2.
                      Three-Band Classification
                    </div>
                    <p className="text-xs">
                      Every course is classified into{" "}
                      <strong>Historically Within Range</strong>,{" "}
                      <strong>Moderate</strong>, or <strong>Ambitious</strong>{" "}
                      using verified rank-scale calibration.
                    </p>
                  </div>
                </div>
                <div className="pt-2 flex justify-end">
                  <Link
                    href="/?start=1"
                    onClick={() => setModalType(null)}
                    className="bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-semibold px-5 py-2.5 rounded-xl inline-flex items-center gap-2"
                  >
                    Launch Predictor <ArrowRight size={15} />
                  </Link>
                </div>
              </div>
            )}

            {modalType === "shortlist" && (
              <div className="space-y-4">
                {bookmarks.length === 0 ? (
                  <div className="text-center py-10 text-[#64748B]">
                    <Bookmark
                      size={32}
                      className="mx-auto mb-3 text-[#CBD5E1]"
                    />
                    <p className="font-semibold text-[#172554] mb-1">
                      Your shortlist is empty
                    </p>
                    <p className="text-xs mb-5">
                      Bookmark colleges in the Predictor, Map, or Explorer to
                      compare and build your CAP Option Form.
                    </p>
                    <Link
                      href="/?start=1"
                      onClick={() => setModalType(null)}
                      className="bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-semibold px-4 py-2.5 rounded-xl inline-flex items-center gap-1.5"
                    >
                      Find Colleges <ArrowRight size={14} />
                    </Link>
                  </div>
                ) : (
                  <>
                    <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                      {bookmarks.map((b, idx) => (
                        <div
                          key={b.key}
                          className="p-3.5 rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] flex items-center justify-between gap-3"
                        >
                          <div className="min-w-0">
                            <div className="flex items-center gap-2 text-xs text-[#64748B] mb-0.5">
                              <span className="font-mono font-bold text-[#172554]">
                                #{idx + 1} • DTE {b.college_code}
                              </span>
                              <span>•</span>
                              <span>{b.city}</span>
                            </div>
                            <Link
                              href={`/college/${b.college_code}`}
                              onClick={() => setModalType(null)}
                              className="font-bold text-sm text-[#172554] hover:text-[#4F46E5] block truncate"
                            >
                              {b.college_name}
                            </Link>
                            <div className="text-xs font-medium text-[#4F46E5]">
                              {b.branch}
                              {b.historical_percentile != null && (
                                <span className="text-[#64748B] ml-2 font-mono">
                                  ({b.historical_percentile.toFixed(2)}%ile)
                                </span>
                              )}
                            </div>
                          </div>
                          <button
                            type="button"
                            onClick={() => removeBookmark(b.key)}
                            className="p-2 text-[#64748B] hover:text-red-600 rounded-lg hover:bg-white cursor-pointer"
                            title="Remove from shortlist"
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      ))}
                    </div>
                    <div className="pt-4 border-t border-[#E2E8F0] flex flex-wrap justify-between items-center gap-3">
                      <button
                        type="button"
                        onClick={() => {
                          saveStoredBookmarks([]);
                          showToast("Shortlist cleared", "info");
                        }}
                        className="text-xs font-semibold text-red-600 hover:underline cursor-pointer"
                      >
                        Clear All
                      </button>
                      <button
                        type="button"
                        onClick={compareShortlisted}
                        className="bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-semibold px-4 py-2.5 rounded-xl cursor-pointer"
                      >
                        Compare Top{" "}
                        {Math.min(
                          4,
                          new Set(bookmarks.map((b) => b.college_code)).size
                        )}{" "}
                        Colleges
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}

            {modalType === "terms" && (
              <div className="space-y-3 text-sm text-[#64748B] leading-relaxed">
                <p>
                  CAP Compass is provided as an educational decision-support
                  utility for engineering aspirants in Maharashtra.
                </p>
                <p>
                  All historical cutoffs, calibrated category estimates, and
                  trend projections are derived from 2023–2026 CAP rounds and do
                  not guarantee future seat allotment.
                </p>
              </div>
            )}

            {modalType === "privacy" && (
              <div className="space-y-3 text-sm text-[#64748B] leading-relaxed">
                <p>
                  CAP Compass respects your privacy. Guest scores and shortlists
                  remain in local browser storage; signed-in Google profiles
                  sync securely over TLS to encrypted PostgreSQL storage with
                  server-side session revocation.
                </p>
                <p>
                  We never sell or share student records with third-party
                  marketers or admission agents.
                </p>
              </div>
            )}

            {modalType === "disclaimer" && (
              <div className="space-y-3 text-sm text-[#64748B] leading-relaxed">
                <p className="font-semibold text-[#172554]">
                  Important Notice Regarding Engineering Admissions:
                </p>
                <p>
                  1. CAP Compass is an independent analytics platform using official public archives from JoSAA, CSAB, MoE NIRF, and State CET Cell, and is{" "}
                  <strong>not affiliated with</strong> any government authority.
                </p>
                <p>
                  2. Admission bands reflect historical cutoff margins (2023–2026), not guaranteed allotment probabilities.
                </p>
              </div>
            )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* MOBILE BOTTOM NAVIGATION BAR (< 768px) */}
      <nav
        aria-label="Mobile quick navigation"
        className="md:hidden fixed bottom-0 inset-x-0 z-40 glass-bar border-t border-[#E2E8F0] shadow-[0_-2px_12px_rgba(15,23,42,0.04)] pb-safe print:hidden"
      >
        <div className="grid grid-cols-5 h-16 px-1">
          {[
            { href: "/", label: "MHT-CET", icon: Compass, active: pathname === "/" },
            {
              href: "/all-india",
              label: "All-India",
              icon: Globe,
              active: pathname.startsWith("/all-india"),
            },
            {
              href: "/pro-command",
              label: "Pro Lab",
              icon: Crown,
              active: pathname.startsWith("/pro-command"),
            },
            {
              href: "/option-form",
              label: "Options",
              icon: ListOrdered,
              active: pathname.startsWith("/option-form"),
            },
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <Link
                key={tab.href}
                href={tab.href}
                onClick={() => setMobileOpen(false)}
                className={`relative flex flex-col items-center justify-center gap-0.5 min-h-[44px] text-[10px] font-semibold transition-colors active:scale-95 ${
                  tab.active ? "text-[#4F46E5]" : "text-[#64748B]"
                }`}
              >
                {tab.active && (
                  <motion.span
                    layoutId="mobile-dock-active"
                    transition={{ type: "spring", stiffness: 450, damping: 34 }}
                    className="absolute top-0 inset-x-3 h-0.5 rounded-b-full bg-[#4F46E5]"
                  />
                )}
                <span
                  className={`p-1.5 rounded-xl transition-colors ${
                    tab.active ? "bg-[#EEF2FF]" : ""
                  }`}
                >
                  <Icon size={17} />
                </span>
                <span className="whitespace-nowrap leading-none">{tab.label}</span>
              </Link>
            );
          })}

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className={`flex flex-col items-center justify-center gap-0.5 min-h-[44px] text-[10px] font-semibold transition-colors cursor-pointer ${
              mobileOpen ? "text-[#4F46E5]" : "text-[#64748B]"
            }`}
          >
            <span
              className={`p-1.5 rounded-xl transition-colors ${
                mobileOpen ? "bg-[#EEF2FF]" : ""
              }`}
            >
              <LayoutGrid size={17} />
            </span>
            <span className="whitespace-nowrap leading-none">More</span>
          </button>
        </div>
      </nav>

      {isSignedIn && (
        <>
          <UpgradeModal
            open={upgradeOpen}
            onClose={() => setUpgradeOpen(false)}
            initialPlan={upgradePlan}
            reason={upgradeReason}
          />
          <CommandPalette open={cmdOpen} onClose={() => setCmdOpen(false)} />
          <AIChatbotWidget />
        </>
      )}
    </div>
  );
}
