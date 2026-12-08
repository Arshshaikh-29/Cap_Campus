"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import axios from "axios";
import {
  ArrowDown,
  ArrowUp,
  ArrowUpRight,
  Bot,
  Briefcase,
  Building2,
  Check,
  Compass,
  Copy,
  Crown,
  History,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Pencil,
  Plus,
  Radar,
  RotateCw,
  Search,
  ShieldCheck,
  Sparkles,
  Square,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  UserCheck,
  X,
} from "lucide-react";
import {
  AIEntityCard,
  AIFollowUpChips,
  AIQuotaInfo,
  AISourcesAccordion,
  AITokenQuotaBar,
  ChatMessage,
  SafeMarkdown,
} from "@/components/AIChatRenderer";
import { getEntitlementHeaders, openUpgradeModal } from "@/lib/plan";
import { getStoredAuth } from "@/lib/auth";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const THREADS_KEY = "cap_compass_ai_threads_v2";
const LEGACY_SESSION_KEY = "cap_compass_ai_chat_v1";
const MAX_THREADS = 25;

interface KBStats {
  maharashtra_colleges: number;
  maharashtra_cutoff_records: number;
  verified_placement_fee_profiles: number;
  verified_recruiters_indexed?: number;
  seat_matrix_courses_2026: number;
  seat_matrix_total_intake_2026?: number;
  seat_matrix_total_acap_2026?: number;
  josaa_central_institutes: number;
  josaa_cutoff_records: number;
  nirf_2025_rankings: number;
  state_counselling_portals: number;
  branch_syllabi: number;
  platform_tools: number;
}

interface ChatThread {
  id: string;
  title: string;
  updatedAt: number;
  messages: ChatMessage[];
}

type FocusModeId = "auto" | "college" | "predictor" | "strategy" | "recruiters";

const FOCUS_MODES: {
  id: FocusModeId;
  label: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  placeholder: string;
  starters: { tag: string; prompt: string }[];
}[] = [
  {
    id: "auto",
    label: "Smart Auto",
    icon: Sparkles,
    placeholder:
      "Ask anything — college fees & packages, your percentile/marks chances, Freeze vs Float, or JoSAA vs CAP…",
    starters: [
      {
        tag: "Campus Deep-Dive",
        prompt: "Tell me everything about COEP Pune (packages, net fees, 2026 seats & cutoffs)",
      },
      {
        tag: "Score Predictor",
        prompt: "What colleges can I get at 97.8 percentile GOBCS in Pune for Computer or IT?",
      },
      {
        tag: "Freeze vs Float",
        prompt: "Should I freeze or float PCCOE Pune at 97.8 percentile GOPENS?",
      },
      {
        tag: "Recruiter Intelligence",
        prompt: "Which colleges in Pune and Mumbai have Goldman Sachs and PhonePe placements?",
      },
    ],
  },
  {
    id: "college",
    label: "College Deep-Dive",
    icon: Building2,
    placeholder: "Enter any college name or DTE code (e.g. VJTI, SPIT vs PICT, VNIT vs COEP)…",
    starters: [
      {
        tag: "Head-to-Head",
        prompt: "Compare VJTI vs SPIT vs PICT placements, fees, ROI & CS cutoffs",
      },
      {
        tag: "JoSAA vs CAP",
        prompt: "Compare VNIT Nagpur vs COEP Pune fees, MoE/MahaDBT waivers & NIRF rank",
      },
      {
        tag: "Personalized Net Fee",
        prompt: "Tell me about SPIT Mumbai fees and cutoffs for an OBC girl candidate",
      },
      {
        tag: "All-India IIT / NIT",
        prompt: "Tell me about IIT Bombay closing ranks, NIRF 2025 score & tuition waivers",
      },
    ],
  },
  {
    id: "predictor",
    label: "Score & Marks",
    icon: Compass,
    placeholder: "Paste your MHT-CET percentile, PCM marks out of 200, or JEE Main rank…",
    starters: [
      {
        tag: "Marks → Colleges",
        prompt: "What colleges can I get with 145 marks in MHT-CET for CS in Pune?",
      },
      {
        tag: "Mumbai OBC Target",
        prompt: "95.4 percentile GOBCS Computer or AI & DS colleges in Mumbai",
      },
      {
        tag: "JEE Main All-India",
        prompt: "What NITs or IIITs can I get at 98.6 percentile JEE Main?",
      },
      {
        tag: "Rank Conversion",
        prompt: "Convert 98.5 percentile to 2026 MHT-CET State Merit Rank",
      },
    ],
  },
  {
    id: "strategy",
    label: "Freeze/Float & Spot",
    icon: Radar,
    placeholder: "Ask whether to Freeze or Float your R1 seat, or check ACAP/ILS Spot odds…",
    starters: [
      {
        tag: "R1 → R4 Advisor",
        prompt: "I got allotted VIT Pune at 98.1 percentile GOPENS — should I freeze or float?",
      },
      {
        tag: "ACAP / ILS Sniper",
        prompt: "What are my ACAP spot round chances at 98.1 percentile GOBCS in Pune?",
      },
      {
        tag: "2026 Spot Vacancies",
        prompt: "Show 2026 ACAP spot round vacant seats across top Pune colleges",
      },
      {
        tag: "CAP Rules",
        prompt: "Explain Auto-Freeze on Preference #1, Betterment fee & DTE Choice Code suffixes",
      },
    ],
  },
  {
    id: "recruiters",
    label: "Recruiters & Waivers",
    icon: Briefcase,
    placeholder: "Search by company (Google, Microsoft, Morgan Stanley) or MahaDBT fee waiver…",
    starters: [
      {
        tag: "Big Tech & FinTech",
        prompt: "Which Maharashtra engineering colleges have Microsoft and Morgan Stanley placements?",
      },
      {
        tag: "Best ROI Campuses",
        prompt: "Show best ROI engineering colleges in Maharashtra with lowest payback period",
      },
      {
        tag: "Fee Waivers & Docs",
        prompt: "Explain Maharashtra Girls 100% fee waiver, OBC 50% waiver, TFWS & documents",
      },
      {
        tag: "8-Sem Curriculum",
        prompt: "Compare Computer Engineering vs Information Technology vs AI & DS syllabus",
      },
    ],
  },
];

function deriveThreadTitle(text: string): string {
  const clean = text.replace(/\s+/g, " ").trim();
  if (clean.length <= 42) return clean || "New Conversation";
  const sliced = clean.slice(0, 42);
  const lastSpace = sliced.lastIndexOf(" ");
  return `${lastSpace > 20 ? sliced.slice(0, lastSpace) : sliced}…`;
}

function formatRelativeTime(ts: number): string {
  const diffMin = Math.floor((Date.now() - ts) / 60000);
  if (diffMin < 1) return "Just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDay = Math.floor(diffHr / 24);
  return diffDay === 1 ? "Yesterday" : `${diffDay}d ago`;
}

function loadThreadsFromStorage(): ChatThread[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(THREADS_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed) && parsed.length > 0) {
        return parsed.slice(0, MAX_THREADS);
      }
    }
    // Migrate legacy single-session messages if present
    const legacyRaw = window.sessionStorage.getItem(LEGACY_SESSION_KEY);
    if (legacyRaw) {
      const legacyMsgs = JSON.parse(legacyRaw);
      if (Array.isArray(legacyMsgs) && legacyMsgs.length > 0) {
        const firstUser = legacyMsgs.find((m: ChatMessage) => m.role === "user");
        const migrated: ChatThread = {
          id: `th-${Date.now()}`,
          title: firstUser ? deriveThreadTitle(firstUser.content) : "Previous Session",
          updatedAt: Date.now(),
          messages: legacyMsgs.slice(-40),
        };
        window.localStorage.setItem(THREADS_KEY, JSON.stringify([migrated]));
        return [migrated];
      }
    }
  } catch {
    // ignore storage errors
  }
  return [];
}

function persistThreads(threads: ChatThread[], activeId: string | null) {
  if (typeof window === "undefined") return;
  try {
    const trimmed = threads.slice(0, MAX_THREADS);
    window.localStorage.setItem(THREADS_KEY, JSON.stringify(trimmed));
    const active = trimmed.find((t) => t.id === activeId);
    window.sessionStorage.setItem(
      LEGACY_SESSION_KEY,
      JSON.stringify(active ? active.messages.slice(-30) : [])
    );
  } catch {
    // ignore storage quota errors
  }
}

export default function AIChatPage() {
  const [threads, setThreads] = useState<ChatThread[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<string | null>(null);
  const [threadSearch, setThreadSearch] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);

  const [focusMode, setFocusMode] = useState<FocusModeId>("auto");
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [editingMsgId, setEditingMsgId] = useState<string | null>(null);
  const [editingText, setEditingText] = useState("");

  // Smooth streaming reveal state for newly generated replies
  const [streamingMsgId, setStreamingMsgId] = useState<string | null>(null);
  const [streamingFullText, setStreamingFullText] = useState("");
  const [streamingChars, setStreamingChars] = useState(0);

  const [kb, setKb] = useState<KBStats | null>(null);
  const [modeLabel, setModeLabel] = useState<string>("Verified Live RAG");
  const [quotaInfo, setQuotaInfo] = useState<AIQuotaInfo | null>(null);
  const [userFirstName, setUserFirstName] = useState<string | null>(null);
  const [savedProfileBadge, setSavedProfileBadge] = useState<string | null>(null);
  const [showScrollBtn, setShowScrollBtn] = useState(false);

  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const activeThread = useMemo(
    () => threads.find((t) => t.id === activeThreadId) || null,
    [threads, activeThreadId]
  );
  const messages = useMemo(() => activeThread?.messages ?? [], [activeThread]);

  const activeFocusConfig = useMemo(
    () => FOCUS_MODES.find((f) => f.id === focusMode) || FOCUS_MODES[0],
    [focusMode]
  );

  const filteredThreads = useMemo(() => {
    const q = threadSearch.trim().toLowerCase();
    if (!q) return threads;
    return threads.filter(
      (t) =>
        t.title.toLowerCase().includes(q) ||
        t.messages.some((m) => m.content.toLowerCase().includes(q))
    );
  }, [threads, threadSearch]);

  const syncUserContext = useCallback(() => {
    const auth = getStoredAuth();
    const rawName = auth?.user?.full_name?.trim();
    if (rawName) {
      setUserFirstName(rawName.split(/\s+/)[0]);
    } else {
      setUserFirstName(null);
    }
    const sc = auth?.user?.saved_score;
    const cat = auth?.user?.saved_category;
    const itype = auth?.user?.saved_input_type;
    if (sc) {
      const scoreTxt = itype === "rank" ? `Rank #${sc}` : `${sc}%ile`;
      setSavedProfileBadge(`${scoreTxt} • ${cat || "GOPENS"}`);
    } else if (cat) {
      setSavedProfileBadge(`Category: ${cat}`);
    } else {
      setSavedProfileBadge(null);
    }
  }, []);

  const fetchStatus = useCallback(() => {
    axios
      .get(`${API_BASE}/ai/status`, { headers: getEntitlementHeaders() })
      .then((res) => {
        if (res.data?.knowledge_base) setKb(res.data.knowledge_base);
        if (res.data?.quota) setQuotaInfo(res.data.quota);
        if (res.data?.mode === "hybrid_llm") {
          setModeLabel(`Hybrid LLM (${res.data.llm_provider})`);
        } else {
          setModeLabel("Verified Live RAG");
        }
      })
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    const loaded = loadThreadsFromStorage();
    setThreads(loaded);
    if (loaded.length > 0) {
      setActiveThreadId(loaded[0].id);
    }
    syncUserContext();
    fetchStatus();

    const onUpdate = () => {
      syncUserContext();
      fetchStatus();
    };
    window.addEventListener("cap_plan_updated", onUpdate);
    window.addEventListener("cap_auth_updated", onUpdate);
    return () => {
      window.removeEventListener("cap_plan_updated", onUpdate);
      window.removeEventListener("cap_auth_updated", onUpdate);
    };
  }, [fetchStatus, syncUserContext]);

  // Auto-resize textarea height smoothly
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(156, Math.max(26, el.scrollHeight))}px`;
  }, [input]);

  // Chunked streaming reveal loop
  useEffect(() => {
    if (!streamingMsgId || !streamingFullText) return;
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      setStreamingMsgId(null);
      return;
    }

    const step = Math.max(38, Math.ceil(streamingFullText.length / 42));
    const timer = window.setInterval(() => {
      setStreamingChars((prev) => {
        const next = prev + step;
        if (next >= streamingFullText.length) {
          window.clearInterval(timer);
          setStreamingMsgId(null);
          return streamingFullText.length;
        }
        return next;
      });
    }, 18);

    return () => window.clearInterval(timer);
  }, [streamingMsgId, streamingFullText]);

  const scrollToBottom = useCallback((behavior: ScrollBehavior = "smooth") => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior });
  }, []);

  useEffect(() => {
    scrollToBottom(streamingMsgId ? "auto" : "smooth");
  }, [messages.length, loading, streamingChars, streamingMsgId, scrollToBottom]);

  // Keyboard shortcut Alt+N for New Chat
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey && e.key.toLowerCase() === "n") {
        e.preventDefault();
        startNewChat();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [threads]);

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    setShowScrollBtn(distFromBottom > 180);
  };

  const updateThreadMessages = (
    threadId: string,
    nextMessages: ChatMessage[],
    titleHint?: string
  ) => {
    setThreads((prev) => {
      const exists = prev.some((t) => t.id === threadId);
      let updated: ChatThread[];
      if (exists) {
        updated = prev.map((t) =>
          t.id === threadId
            ? {
                ...t,
                title:
                  t.messages.length === 0 && titleHint
                    ? deriveThreadTitle(titleHint)
                    : t.title,
                updatedAt: Date.now(),
                messages: nextMessages.slice(-50),
              }
            : t
        );
      } else {
        updated = [
          {
            id: threadId,
            title: deriveThreadTitle(titleHint || "New Conversation"),
            updatedAt: Date.now(),
            messages: nextMessages.slice(-50),
          },
          ...prev,
        ];
      }
      updated.sort((a, b) => b.updatedAt - a.updatedAt);
      persistThreads(updated, threadId);
      return updated;
    });
  };

  const startNewChat = () => {
    if (loading || streamingMsgId) stopGeneration();
    setActiveThreadId(null);
    setEditingMsgId(null);
    setInput("");
    setMobileDrawerOpen(false);
    setTimeout(() => inputRef.current?.focus(), 50);
  };

  const selectThread = (id: string) => {
    if (loading || streamingMsgId) stopGeneration();
    setActiveThreadId(id);
    setEditingMsgId(null);
    setMobileDrawerOpen(false);
  };

  const deleteThread = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setThreads((prev) => {
      const next = prev.filter((t) => t.id !== id);
      const nextActive =
        activeThreadId === id ? (next[0]?.id ?? null) : activeThreadId;
      setActiveThreadId(nextActive);
      persistThreads(next, nextActive);
      return next;
    });
  };

  const stopGeneration = () => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
    }
    setLoading(false);
    if (streamingMsgId && activeThreadId) {
      const partial = streamingFullText.slice(0, Math.max(80, streamingChars));
      setThreads((prev) => {
        const updated = prev.map((t) =>
          t.id === activeThreadId
            ? {
                ...t,
                messages: t.messages.map((m) =>
                  m.id === streamingMsgId ? { ...m, content: partial } : m
                ),
              }
            : t
        );
        persistThreads(updated, activeThreadId);
        return updated;
      });
    }
    setStreamingMsgId(null);
  };

  const sendMessage = async (
    textOverride?: string,
    baseHistoryOverride?: ChatMessage[]
  ) => {
    const query = (textOverride ?? input).trim();
    if (!query || loading) return;

    if (streamingMsgId) {
      setStreamingMsgId(null);
    }

    const targetThreadId = activeThreadId || `th-${Date.now()}`;
    if (!activeThreadId) {
      setActiveThreadId(targetThreadId);
    }

    const baseMessages = baseHistoryOverride ?? messages;
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: query,
      timestamp: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    const nextMsgs = [...baseMessages, userMsg];
    updateThreadMessages(targetThreadId, nextMsgs, query);
    if (!textOverride) setInput("");
    setEditingMsgId(null);
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const auth = getStoredAuth();
      const historyPayload = nextMsgs.slice(-12, -1).map((m) => ({
        role: m.role,
        content: m.content.slice(0, 1400),
      }));

      const res = await axios.post(
        `${API_BASE}/ai/chat`,
        {
          message: query,
          history: historyPayload,
          context: {
            current_page: "/ai-chat",
            saved_score: auth?.user?.saved_score ?? null,
            saved_input_type: auth?.user?.saved_input_type ?? null,
            saved_category: auth?.user?.saved_category ?? "GOPENS",
          },
        },
        {
          headers: getEntitlementHeaders(),
          signal: controller.signal,
        }
      );

      const data = res.data;
      if (data?.quota) setQuotaInfo(data.quota);

      const replyText =
        data.reply || "I couldn't generate a response. Please try rephrasing.";
      const botId = `a-${Date.now()}`;
      const botMsg: ChatMessage = {
        id: botId,
        role: "assistant",
        content: replyText,
        intent: data.intent,
        mode: data.mode,
        tokensUsed: data?.quota?.last_message_tokens,
        cards: data.cards || [],
        links: data.links || [],
        follow_ups: data.follow_ups || [],
        sources: data.sources || [],
        latencyMs: data.latency_ms,
        confidence: data.confidence,
        feedback: null,
        timestamp: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };

      const updated = [...nextMsgs, botMsg];
      updateThreadMessages(targetThreadId, updated);
      setStreamingFullText(replyText);
      setStreamingChars(Math.min(48, replyText.length));
      setStreamingMsgId(botId);
    } catch (err: any) {
      if (axios.isCancel(err) || err?.name === "CanceledError") {
        return;
      }
      const respData = err?.response?.data;
      if (respData?.quota) setQuotaInfo(respData.quota);
      const isLimit =
        err?.response?.status === 429 && respData?.code === "ai_token_limit_reached";
      const detail =
        respData?.detail ||
        "Could not reach the CAP Compass AI engine. Please verify the API server is online and try again.";
      const errMsg: ChatMessage = {
        id: `e-${Date.now()}`,
        role: "assistant",
        content: `**${isLimit ? "Daily Token Limit Reached" : "Connection Notice"}:** ${detail}`,
        isLimitError: isLimit && !respData?.is_pro,
        timestamp: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };
      updateThreadMessages(targetThreadId, [...nextMsgs, errMsg]);
    } finally {
      abortRef.current = null;
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 60);
    }
  };

  const handleRegenerateLast = () => {
    if (loading || messages.length === 0) return;
    let lastUserIdx = -1;
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].role === "user") {
        lastUserIdx = i;
        break;
      }
    }
    if (lastUserIdx < 0) return;
    const promptToReplay = messages[lastUserIdx].content;
    const priorHistory = messages.slice(0, lastUserIdx);
    sendMessage(promptToReplay, priorHistory);
  };

  const handleSaveEditedPrompt = (msgIndex: number) => {
    const trimmed = editingText.trim();
    if (!trimmed || loading) return;
    const priorHistory = messages.slice(0, msgIndex);
    sendMessage(trimmed, priorHistory);
  };

  const toggleFeedback = (msgId: string, val: "up" | "down") => {
    if (!activeThreadId) return;
    setThreads((prev) => {
      const updated = prev.map((t) =>
        t.id === activeThreadId
          ? {
              ...t,
              messages: t.messages.map((m) =>
                m.id === msgId
                  ? { ...m, feedback: m.feedback === val ? null : val }
                  : m
              ),
            }
          : t
      );
      persistThreads(updated, activeThreadId);
      return updated;
    });
  };

  const copyMessage = (id: string, content: string) => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(content).catch(() => undefined);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1600);
    }
  };

  const totalCombinedCutoffs =
    (kb?.maharashtra_cutoff_records ?? 198336) + (kb?.josaa_cutoff_records ?? 67442);
  const totalInstitutes =
    (kb?.maharashtra_colleges ?? 400) + (kb?.josaa_central_institutes ?? 130);

  const maxChars = quotaInfo?.max_input_chars ?? 400;
  const isExhausted =
    quotaInfo != null &&
    (quotaInfo.tokens_remaining <= 0 || quotaInfo.messages_remaining <= 0);
  const isGenerating = loading || streamingMsgId !== null;

  const renderSidebarContent = (isMobile = false) => (
    <div className="flex flex-col h-full bg-white">
      {/* Sidebar Top Action Row */}
      <div className="p-3 border-b border-[#F1F5F9] space-y-2.5 shrink-0">
        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={startNewChat}
            className="flex-1 h-9 px-3 rounded-xl bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition-colors cursor-pointer shadow-2xs"
          >
            <Plus size={14} />
            <span>New Chat</span>
            <span className="hidden xl:inline text-[10px] font-mono text-indigo-200/80 ml-1">
              Alt+N
            </span>
          </button>
          {isMobile ? (
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(false)}
              aria-label="Close chat history"
              className="w-9 h-9 rounded-xl border border-[#E2E8F0] text-[#475569] hover:text-[#172554] hover:bg-[#F8FAFC] flex items-center justify-center cursor-pointer"
            >
              <X size={16} />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setSidebarOpen(false)}
              title="Collapse history sidebar"
              aria-label="Collapse history sidebar"
              className="w-9 h-9 rounded-xl border border-[#E2E8F0] text-[#475569] hover:text-[#172554] hover:bg-[#F8FAFC] flex items-center justify-center cursor-pointer"
            >
              <PanelLeftClose size={15} />
            </button>
          )}
        </div>

        {/* Thread Search */}
        {threads.length > 0 && (
          <div className="relative">
            <Search
              size={13}
              className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[#94A3B8]"
            />
            <input
              type="text"
              value={threadSearch}
              onChange={(e) => setThreadSearch(e.target.value)}
              placeholder="Search conversations…"
              className="w-full h-8 pl-8 pr-3 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] focus:border-[#4F46E5] focus:bg-white text-xs text-[#172554] placeholder:text-[#94A3B8] focus:outline-none transition-colors"
            />
          </div>
        )}
      </div>

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto px-2.5 py-2.5 space-y-1">
        <div className="px-2 pb-1 flex items-center justify-between">
          <span className="text-[10px] font-bold uppercase tracking-wider text-[#94A3B8]">
            Recent Chats ({threads.length})
          </span>
        </div>

        {filteredThreads.length === 0 ? (
          <div className="px-3 py-8 text-center">
            <MessageSquare size={18} className="mx-auto text-[#CBD5E1] mb-1.5" />
            <p className="text-xs text-[#64748B] font-medium">
              {threads.length === 0
                ? "Your counselling threads appear here automatically."
                : "No conversations match your search."}
            </p>
          </div>
        ) : (
          filteredThreads.map((th) => {
            const isActive = th.id === activeThreadId;
            return (
              <div
                key={th.id}
                role="button"
                tabIndex={0}
                onClick={() => selectThread(th.id)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    selectThread(th.id);
                  }
                }}
                className={`group flex items-center justify-between gap-2 px-2.5 py-2 rounded-xl text-left transition-colors cursor-pointer ${
                  isActive
                    ? "bg-[#EEF2FF] text-[#172554] border border-[#4F46E5]/20"
                    : "hover:bg-[#F8FAFC] text-[#334155] border border-transparent"
                }`}
              >
                <div className="min-w-0 flex-1">
                  <div
                    className={`text-xs truncate ${
                      isActive ? "font-bold text-[#172554]" : "font-medium"
                    }`}
                  >
                    {th.title}
                  </div>
                  <div className="text-[10px] text-[#94A3B8] mt-0.5 flex items-center gap-1.5">
                    <span>{formatRelativeTime(th.updatedAt)}</span>
                    <span>•</span>
                    <span>{th.messages.length} msgs</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={(e) => deleteThread(th.id, e)}
                  title="Delete conversation"
                  aria-label="Delete conversation"
                  className={`p-1 rounded-md text-[#94A3B8] hover:text-red-600 hover:bg-red-50 transition-opacity cursor-pointer ${
                    isActive ? "opacity-100" : "opacity-0 group-hover:opacity-100"
                  }`}
                >
                  <Trash2 size={12} />
                </button>
              </div>
            );
          })
        )}
      </div>

      {/* Anchored Quota & Pro Lab Footer */}
      <div className="p-2.5 border-t border-[#F1F5F9] space-y-2 shrink-0 bg-[#F8FAFC]/50">
        <AITokenQuotaBar quota={quotaInfo} compact sidebar />
        <Link
          href="/pro-command"
          onClick={() => setMobileDrawerOpen(false)}
          className="flex items-center justify-between px-3 py-2 rounded-xl bg-white hover:bg-[#EEF2FF]/60 border border-[#E2E8F0] text-xs font-semibold text-[#172554] transition-colors"
        >
          <span className="inline-flex items-center gap-1.5">
            <Crown size={13} className="text-[#4F46E5]" />
            Pro Strategy Lab
          </span>
          <ArrowUpRight size={13} className="text-[#4F46E5]" />
        </Link>
      </div>
    </div>
  );

  return (
    <div className="h-[calc(100dvh-7.5rem)] md:h-[calc(100dvh-3.5rem)] flex bg-[#F8FAFC] overflow-hidden relative">
      {/* DESKTOP CONVERSATION SIDEBAR */}
      {sidebarOpen && (
        <aside
          aria-label="Conversation history"
          className="hidden lg:flex w-[268px] shrink-0 border-r border-[#E2E8F0] flex-col"
        >
          {renderSidebarContent(false)}
        </aside>
      )}

      {/* MOBILE / TABLET SLIDE-OVER HISTORY DRAWER */}
      {mobileDrawerOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div
            className="fixed inset-0 bg-[#0F172A]/35 backdrop-blur-[1px]"
            onClick={() => setMobileDrawerOpen(false)}
          />
          <aside className="relative z-10 w-[284px] max-w-[84vw] h-full shadow-xl border-r border-[#E2E8F0]">
            {renderSidebarContent(true)}
          </aside>
        </div>
      )}

      {/* MAIN CHAT WORKSPACE */}
      <div className="flex-1 flex flex-col min-w-0 h-full relative">
        {/* Minimalist ChatGPT / Gemini Top Bar */}
        <header className="h-12 px-3 sm:px-5 bg-white/90 backdrop-blur-md border-b border-[#E2E8F0] flex items-center justify-between gap-2 shrink-0 z-10">
          <div className="flex items-center gap-2 min-w-0">
            {!sidebarOpen && (
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                title="Open history sidebar"
                aria-label="Open history sidebar"
                className="hidden lg:inline-flex w-8 h-8 rounded-lg hover:bg-[#F1F5F9] text-[#475569] hover:text-[#172554] items-center justify-center cursor-pointer transition-colors"
              >
                <PanelLeftOpen size={16} />
              </button>
            )}
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(true)}
              aria-label="Open conversation history"
              className="lg:hidden inline-flex items-center gap-1.5 h-8 px-2.5 rounded-lg border border-[#E2E8F0] bg-white hover:bg-[#F8FAFC] text-xs font-semibold text-[#172554] cursor-pointer"
            >
              <History size={14} className="text-[#4F46E5]" />
              <span className="hidden xs:inline">Chats</span>
              {threads.length > 0 && (
                <span className="font-mono text-[10px] px-1.5 py-0.2 rounded-full bg-[#EEF2FF] text-[#4F46E5]">
                  {threads.length}
                </span>
              )}
            </button>

            <div className="flex items-center gap-2 min-w-0">
              <div className="w-6 h-6 rounded-md bg-[#172554] text-white flex items-center justify-center shrink-0">
                <Bot size={13} />
              </div>
              <span className="text-sm font-extrabold text-[#172554] tracking-tight truncate">
                CAP Compass AI
              </span>
              <span className="inline-flex items-center gap-1 text-[10px] font-mono font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                {modeLabel}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#F8FAFC] border border-[#E2E8F0] text-[11px] font-medium text-[#475569]">
              <ShieldCheck size={12} className="text-[#4F46E5]" />
              <span className="font-mono font-semibold text-[#172554]">
                {totalCombinedCutoffs.toLocaleString()}
              </span>{" "}
              cutoffs •{" "}
              <span className="font-mono font-semibold text-[#172554]">
                {totalInstitutes}
              </span>{" "}
              institutes
            </span>

            {quotaInfo && !quotaInfo.is_pro && (
              <button
                type="button"
                onClick={() =>
                  openUpgradeModal(
                    "pro",
                    "Upgrade to CAP Pro (₹199) for 75,000 daily AI tokens (25× more than Starter Free) & 1,500-char prompts!"
                  )
                }
                className="inline-flex items-center gap-1 h-8 px-2.5 rounded-lg bg-[#EEF2FF] hover:bg-[#4F46E5] text-[#4338CA] hover:text-white border border-[#4F46E5]/20 text-[11px] font-bold transition-colors cursor-pointer"
              >
                <Crown size={12} />
                <span className="hidden sm:inline">Pro 75K/day</span>
                <span className="sm:hidden">Pro</span>
              </button>
            )}

            <button
              type="button"
              onClick={startNewChat}
              title="Start new chat (Alt+N)"
              className="inline-flex items-center gap-1 h-8 px-2.5 rounded-lg bg-white hover:bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-semibold text-[#172554] cursor-pointer transition-colors"
            >
              <Plus size={14} />
              <span className="hidden sm:inline">New</span>
            </button>
          </div>
        </header>

        {/* Scrollable Centered Reading Canvas */}
        <div
          ref={scrollRef}
          onScroll={handleScroll}
          className="flex-1 overflow-y-auto px-4 sm:px-6"
        >
          {messages.length === 0 ? (
            /* GEMINI / CHATGPT CLEAN WELCOME CANVAS */
            <div className="max-w-3xl mx-auto min-h-full flex flex-col justify-center py-6 sm:py-10">
              <div className="space-y-6">
                {/* Editorial Greeting */}
                <div className="space-y-2">
                  <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white border border-[#E2E8F0] text-[11px] font-semibold text-[#475569] shadow-2xs">
                    <Sparkles size={12} className="text-[#4F46E5]" />
                    <span>
                      Live 2026–27 Seat Matrix ({(kb?.seat_matrix_total_intake_2026 ?? 194235).toLocaleString()} seats) • NIRF 2025 •{" "}
                      {kb?.verified_recruiters_indexed ?? 45}+ Verified Recruiters
                    </span>
                  </div>
                  <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#172554]">
                    {userFirstName ? `Hello, ${userFirstName}.` : "CAP Compass AI Counsellor."}
                  </h1>
                  <p className="text-sm sm:text-base text-[#475569] max-w-2xl leading-relaxed">
                    Ask in plain English about any Maharashtra CAP or All-India JoSAA college,
                    personalized net fees, R1→R4 Freeze vs Float odds, or ACAP Spot break-even.
                  </p>
                </div>

                {/* 5 Interactive Focus Mode Pills */}
                <div
                  role="tablist"
                  aria-label="Counselling focus modes"
                  className="flex items-center gap-1.5 overflow-x-auto pb-1 no-scrollbar"
                >
                  {FOCUS_MODES.map((mode) => {
                    const Icon = mode.icon;
                    const active = focusMode === mode.id;
                    return (
                      <button
                        key={mode.id}
                        type="button"
                        role="tab"
                        aria-selected={active}
                        onClick={() => {
                          setFocusMode(mode.id);
                          inputRef.current?.focus();
                        }}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-colors cursor-pointer border ${
                          active
                            ? "bg-[#172554] text-white border-[#172554] shadow-2xs"
                            : "bg-white hover:bg-[#EEF2FF]/60 text-[#475569] hover:text-[#172554] border-[#E2E8F0]"
                        }`}
                      >
                        <Icon
                          size={13}
                          className={active ? "text-[#C7D2FE]" : "text-[#4F46E5]"}
                        />
                        {mode.label}
                      </button>
                    );
                  })}
                </div>

                {/* 4 Dynamic Concise Starter Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  {activeFocusConfig.starters.map((item) => (
                    <button
                      key={item.prompt}
                      type="button"
                      onClick={() => sendMessage(item.prompt)}
                      className="group text-left p-3.5 rounded-2xl bg-white hover:bg-[#EEF2FF]/45 border border-[#E2E8F0] hover:border-[#4F46E5]/40 shadow-2xs transition-all cursor-pointer flex flex-col justify-between gap-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-[10.5px] font-bold uppercase tracking-wider text-[#4F46E5]">
                          {item.tag}
                        </span>
                        <ArrowUpRight
                          size={14}
                          className="text-[#94A3B8] group-hover:text-[#4F46E5] transition-colors shrink-0"
                        />
                      </div>
                      <p className="text-[13px] font-medium text-[#1E293B] group-hover:text-[#172554] leading-snug">
                        {item.prompt}
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            /* EDITORIAL CONVERSATION STREAM */
            <div className="max-w-3xl mx-auto py-6 space-y-6">
              {messages.map((msg, idx) => {
                const isUser = msg.role === "user";
                const isLatestBot = !isUser && idx === messages.length - 1;
                const isStreamingThis = streamingMsgId === msg.id;
                const displayContent = isStreamingThis
                  ? streamingFullText.slice(0, streamingChars)
                  : msg.content;

                if (isUser) {
                  const isEditing = editingMsgId === msg.id;
                  return (
                    <div key={msg.id} className="group flex flex-col items-end">
                      {isEditing ? (
                        <div className="w-full max-w-xl rounded-2xl bg-white border border-[#4F46E5] p-3 shadow-xs space-y-2.5">
                          <textarea
                            rows={2}
                            value={editingText}
                            onChange={(e) => setEditingText(e.target.value)}
                            className="w-full text-sm text-[#172554] focus:outline-none resize-none leading-relaxed"
                          />
                          <div className="flex items-center justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => setEditingMsgId(null)}
                              className="px-3 py-1 rounded-lg border border-[#E2E8F0] text-xs font-semibold text-[#475569] hover:bg-[#F8FAFC] cursor-pointer"
                            >
                              Cancel
                            </button>
                            <button
                              type="button"
                              onClick={() => handleSaveEditedPrompt(idx)}
                              disabled={!editingText.trim() || loading}
                              className="px-3 py-1 rounded-lg bg-[#172554] hover:bg-[#4F46E5] text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
                            >
                              Save &amp; Submit
                            </button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="max-w-[88%] sm:max-w-[76%] rounded-2xl rounded-tr-sm bg-[#EEF2FF] border border-[#4F46E5]/15 px-4 py-2.5 text-[#172554]">
                            <p className="text-[14.5px] leading-relaxed whitespace-pre-wrap font-medium">
                              {msg.content}
                            </p>
                          </div>
                          <div className="mt-1 flex items-center gap-2 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity text-[11px] text-[#94A3B8]">
                            <span>{msg.timestamp}</span>
                            <button
                              type="button"
                              disabled={isGenerating}
                              onClick={() => {
                                setEditingMsgId(msg.id);
                                setEditingText(msg.content);
                              }}
                              title="Edit and resend prompt"
                              className="inline-flex items-center gap-1 hover:text-[#4F46E5] cursor-pointer disabled:opacity-40"
                            >
                              <Pencil size={11} /> Edit
                            </button>
                          </div>
                        </>
                      )}
                    </div>
                  );
                }

                return (
                  <article key={msg.id} className="flex items-start gap-3 sm:gap-3.5">
                    <div className="w-7 h-7 rounded-lg bg-[#172554] text-white flex items-center justify-center shrink-0 mt-0.5 shadow-2xs">
                      <Bot size={14} />
                    </div>

                    <div className="flex-1 min-w-0 space-y-3">
                      {/* Grounding & Provenance Pill */}
                      <AISourcesAccordion
                        sources={msg.sources}
                        latencyMs={msg.latencyMs}
                        mode={msg.mode}
                      />

                      {/* Editorial Markdown Body */}
                      <div className="min-w-0">
                        <SafeMarkdown content={displayContent} />
                        {isStreamingThis && (
                          <span className="inline-block w-1.5 h-4 ml-0.5 align-middle bg-[#4F46E5] animate-pulse rounded-xs" />
                        )}
                      </div>

                      {/* Entity Cards & Action Bar appear once streaming completes */}
                      {!isStreamingThis && (
                        <>
                          {msg.cards && msg.cards.length > 0 && (
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-1">
                              {msg.cards.map((card, cIdx) => (
                                <AIEntityCard key={`${card.code}-${cIdx}`} card={card} />
                              ))}
                            </div>
                          )}

                          {msg.links && msg.links.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 pt-1">
                              {msg.links.map((l, lIdx) => (
                                <Link
                                  key={lIdx}
                                  href={l.href}
                                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-white hover:bg-[#EEF2FF] text-[#172554] hover:text-[#4F46E5] border border-[#E2E8F0] text-xs font-semibold transition-colors shadow-2xs"
                                >
                                  {l.label} <ArrowUpRight size={12} />
                                </Link>
                              ))}
                            </div>
                          )}

                          {msg.isLimitError && (
                            <div className="pt-1">
                              <button
                                type="button"
                                onClick={() =>
                                  openUpgradeModal(
                                    "pro",
                                    "Upgrade to CAP Pro (₹199) for 75,000 daily AI tokens (25× larger budget than Starter Free)!"
                                  )
                                }
                                className="px-4 py-2 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold inline-flex items-center gap-1.5 transition-colors cursor-pointer shadow-2xs"
                              >
                                <Crown size={13} /> Unlock CAP Pro (75,000 Tokens/Day) • ₹199
                              </button>
                            </div>
                          )}

                          {/* ChatGPT / Gemini Action Bar */}
                          <div className="flex items-center justify-between flex-wrap gap-2 pt-1 text-[11px] text-[#64748B]">
                            <div className="flex items-center gap-1">
                              <button
                                type="button"
                                onClick={() => copyMessage(msg.id, msg.content)}
                                title="Copy response"
                                className="inline-flex items-center gap-1 px-2 py-1 rounded-lg hover:bg-white hover:text-[#172554] transition-colors cursor-pointer"
                              >
                                {copiedId === msg.id ? (
                                  <>
                                    <Check size={13} className="text-emerald-600" />
                                    <span className="text-emerald-700 font-semibold">Copied</span>
                                  </>
                                ) : (
                                  <>
                                    <Copy size={13} />
                                    <span>Copy</span>
                                  </>
                                )}
                              </button>

                              {isLatestBot && (
                                <button
                                  type="button"
                                  onClick={handleRegenerateLast}
                                  disabled={isGenerating}
                                  title="Regenerate response"
                                  className="inline-flex items-center gap-1 px-2 py-1 rounded-lg hover:bg-white hover:text-[#172554] transition-colors cursor-pointer disabled:opacity-40"
                                >
                                  <RotateCw size={13} />
                                  <span>Regenerate</span>
                                </button>
                              )}

                              <button
                                type="button"
                                onClick={() => toggleFeedback(msg.id, "up")}
                                title="Helpful response"
                                aria-label="Helpful response"
                                className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                                  msg.feedback === "up"
                                    ? "bg-emerald-50 text-emerald-700"
                                    : "hover:bg-white hover:text-[#172554]"
                                }`}
                              >
                                <ThumbsUp size={13} />
                              </button>

                              <button
                                type="button"
                                onClick={() => toggleFeedback(msg.id, "down")}
                                title="Needs improvement"
                                aria-label="Needs improvement"
                                className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                                  msg.feedback === "down"
                                    ? "bg-red-50 text-red-600"
                                    : "hover:bg-white hover:text-[#172554]"
                                }`}
                              >
                                <ThumbsDown size={13} />
                              </button>
                            </div>

                            <div className="flex items-center gap-2 text-[10.5px] text-[#94A3B8] font-mono">
                              {msg.tokensUsed != null && (
                                <span>{msg.tokensUsed.toLocaleString()} tok</span>
                              )}
                              <span>{msg.timestamp}</span>
                            </div>
                          </div>

                          {isLatestBot && msg.follow_ups && msg.follow_ups.length > 0 && (
                            <AIFollowUpChips
                              followUps={msg.follow_ups}
                              onSelect={(q) => sendMessage(q)}
                              disabled={isGenerating}
                            />
                          )}
                        </>
                      )}
                    </div>
                  </article>
                );
              })}

              {loading && (
                <div className="flex items-start gap-3.5">
                  <div className="w-7 h-7 rounded-lg bg-[#172554] text-white flex items-center justify-center shrink-0 mt-0.5">
                    <Bot size={14} />
                  </div>
                  <div className="py-1.5 flex items-center gap-2.5 text-xs font-medium text-[#64748B]">
                    <span className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:0ms]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:140ms]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:280ms]" />
                    </span>
                    <span>Retrieving verified cutoffs, fees &amp; seat matrix…</span>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Floating Scroll-to-Bottom Pill */}
        {showScrollBtn && messages.length > 0 && (
          <button
            type="button"
            onClick={() => scrollToBottom("smooth")}
            aria-label="Scroll to latest message"
            className="absolute bottom-28 left-1/2 -translate-x-1/2 z-20 inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-white border border-[#CBD5E1] shadow-md text-xs font-semibold text-[#172554] hover:border-[#4F46E5] cursor-pointer"
          >
            <ArrowDown size={13} className="text-[#4F46E5]" />
            Latest
          </button>
        )}

        {/* FLOATING ROUNDED-2XL COMPOSER */}
        <div className="px-3 sm:px-6 pt-2 pb-2.5 bg-[#F8FAFC] shrink-0">
          <div className="max-w-3xl mx-auto">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (isGenerating) {
                  stopGeneration();
                } else {
                  sendMessage();
                }
              }}
              className={`rounded-2xl border transition-all px-3.5 sm:px-4 pt-2.5 pb-2 shadow-[0_6px_24px_-8px_rgba(15,23,42,0.10)] ${
                isExhausted
                  ? "bg-red-50/70 border-red-200"
                  : "bg-white border-[#CBD5E1] focus-within:border-[#4F46E5] focus-within:shadow-[0_8px_28px_-8px_rgba(79,70,229,0.16)]"
              }`}
            >
              <textarea
                ref={inputRef}
                rows={1}
                maxLength={maxChars}
                disabled={isExhausted}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    if (!isGenerating) sendMessage();
                  }
                }}
                placeholder={
                  isExhausted
                    ? "Daily Free token limit reached — upgrade to CAP Pro for 75,000 tokens/day"
                    : activeFocusConfig.placeholder
                }
                className="w-full bg-transparent text-[14.5px] text-[#172554] placeholder:text-[#94A3B8] focus:outline-none resize-none max-h-[156px] leading-relaxed disabled:cursor-not-allowed"
              />

              <div className="flex items-center justify-between gap-2 pt-1.5">
                <div className="flex items-center gap-2 min-w-0 flex-wrap">
                  {savedProfileBadge && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#F8FAFC] border border-[#E2E8F0] text-[10.5px] font-semibold text-[#475569] truncate">
                      <UserCheck size={11} className="text-[#4F46E5] shrink-0" />
                      {savedProfileBadge}
                    </span>
                  )}
                  <span className="font-mono text-[10.5px] text-[#94A3B8]">
                    {input.length}/{maxChars}
                  </span>
                  {quotaInfo && (
                    <span className="hidden sm:inline font-mono text-[10.5px] text-[#64748B]">
                      • {quotaInfo.tokens_remaining.toLocaleString()} tok left
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {isGenerating ? (
                    <button
                      type="button"
                      onClick={stopGeneration}
                      aria-label="Stop generating"
                      title="Stop generating"
                      className="h-8 px-3 rounded-full bg-[#172554] hover:bg-[#1E3A8A] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer transition-colors"
                    >
                      <Square size={11} className="fill-current" />
                      <span>Stop</span>
                    </button>
                  ) : (
                    <button
                      type="submit"
                      disabled={!input.trim() || isExhausted}
                      aria-label="Send message"
                      className="w-8 h-8 rounded-full bg-[#172554] hover:bg-[#4F46E5] disabled:bg-[#E2E8F0] text-white disabled:text-[#94A3B8] flex items-center justify-center transition-colors cursor-pointer disabled:cursor-not-allowed"
                    >
                      <ArrowUp size={16} />
                    </button>
                  )}
                </div>
              </div>
            </form>

            <p className="text-center text-[10.5px] text-[#94A3B8] mt-1.5 px-2 truncate">
              Grounded in official CET Cell, JoSAA, MoE NIRF 2025 &amp; FRA filings. Historical
              cutoffs guide strategy and do not guarantee allotment.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
