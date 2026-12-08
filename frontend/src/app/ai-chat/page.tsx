"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import axios from "axios";
import {
  ArrowUpRight,
  BookOpen,
  Bot,
  Building2,
  Check,
  Compass,
  Copy,
  Crown,
  Database,
  GitCompare,
  Globe,
  MapPin,
  RotateCcw,
  Send,
  Sparkles,
  Wallet,
} from "lucide-react";
import {
  AIEntityCard,
  AIFollowUpChips,
  AIQuotaInfo,
  AITokenQuotaBar,
  ChatMessage,
  SafeMarkdown,
} from "@/components/AIChatRenderer";
import { getEntitlementHeaders, openUpgradeModal } from "@/lib/plan";
import { getStoredAuth } from "@/lib/auth";
import { TrustBar } from "@/components/ui/Primitives";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
const SESSION_KEY = "cap_compass_ai_chat_v1";

interface KBStats {
  maharashtra_colleges: number;
  maharashtra_cutoff_records: number;
  verified_placement_fee_profiles: number;
  seat_matrix_courses_2026: number;
  josaa_central_institutes: number;
  josaa_cutoff_records: number;
  nirf_2025_rankings: number;
  state_counselling_portals: number;
  branch_syllabi: number;
  platform_tools: number;
}

const PROMPT_CATEGORIES = [
  {
    title: "College Details, Packages & Location",
    icon: Building2,
    prompts: [
      "Tell me everything about COEP Pune (fees, package, location, seats, cutoffs)",
      "VJTI Mumbai highest package, median salary, fees and Google Maps location",
      "SPIT Mumbai vs PICT Pune vs VIT Pune comparison",
      "Highest package engineering colleges in Maharashtra",
    ],
  },
  {
    title: "Score Predictor & Chances",
    icon: Compass,
    prompts: [
      "What colleges can I get at 97.5 percentile GOPENS in Pune for CS?",
      "94 percentile OBC Computer or IT colleges in Mumbai",
      "Can I get COEP or PICT with 99.3 percentile GOPENS?",
      "What State Merit Rank is 98.5 percentile in MHT-CET 2026?",
    ],
  },
  {
    title: "All-India IIT / NIT / NIRF",
    icon: Globe,
    prompts: [
      "Tell me about IIT Bombay cutoffs, NIRF rank and tuition waivers",
      "VNIT Nagpur closing ranks, location and MoE fee remission",
      "What NITs or IIITs can I get at 98.5 percentile JEE Main Maharashtra?",
      "Show MoE NIRF 2025 Top 15 Engineering Colleges in India",
    ],
  },
  {
    title: "Location, ROI & Spot Seats",
    icon: MapPin,
    prompts: [
      "Best ROI engineering colleges in Maharashtra with lowest fees",
      "Engineering colleges near Akurdi and Pimpri Chinchwad",
      "Women-only engineering colleges in Maharashtra with packages",
      "Show 2026 ACAP spot round vacant seats in Pune",
    ],
  },
  {
    title: "Branches & 8-Sem Syllabus",
    icon: BookOpen,
    prompts: [
      "Compare Computer Engineering vs Information Technology vs AI & DS",
      "Show 8-semester syllabus, salary & recruiters for AI & Data Science",
      "Tell me about VLSI Design branch scope, GATE paper & intake",
      "List all 25 engineering branches and 2026 Maharashtra seat intake",
    ],
  },
  {
    title: "Scholarships, CAP Guide & Pricing",
    icon: Wallet,
    prompts: [
      "Explain Maharashtra Girls 100% fee waiver, OBC 50% waiver & TFWS",
      "What documents are required for OBC, EWS and TFWS in CAP?",
      "Explain Freeze vs Betterment (Not Freeze) and DTE Choice Code suffixes",
      "What are CAP Compass tools, pricing plans and Pro Pass benefits?",
    ],
  },
];

function loadSavedMessages(): ChatMessage[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.sessionStorage.getItem(SESSION_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.slice(-30) : [];
  } catch {
    return [];
  }
}

function saveMessages(msgs: ChatMessage[]) {
  if (typeof window === "undefined") return;
  try {
    window.sessionStorage.setItem(SESSION_KEY, JSON.stringify(msgs.slice(-30)));
  } catch {
    // ignore storage errors
  }
}

export default function AIChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [kb, setKb] = useState<KBStats | null>(null);
  const [modeLabel, setModeLabel] = useState<string>("Live Grounded RAG");
  const [quotaInfo, setQuotaInfo] = useState<AIQuotaInfo | null>(null);

  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const fetchStatus = () => {
    axios
      .get(`${API_BASE}/ai/status`, { headers: getEntitlementHeaders() })
      .then((res) => {
        if (res.data?.knowledge_base) setKb(res.data.knowledge_base);
        if (res.data?.quota) setQuotaInfo(res.data.quota);
        if (res.data?.mode === "hybrid_llm") {
          setModeLabel(`Hybrid LLM (${res.data.llm_provider}) + Live DB`);
        }
      })
      .catch(() => undefined);
  };

  useEffect(() => {
    setMessages(loadSavedMessages());
    fetchStatus();
    const onPlanOrAuth = () => fetchStatus();
    window.addEventListener("cap_plan_updated", onPlanOrAuth);
    window.addEventListener("cap_auth_updated", onPlanOrAuth);
    return () => {
      window.removeEventListener("cap_plan_updated", onPlanOrAuth);
      window.removeEventListener("cap_auth_updated", onPlanOrAuth);
    };
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length, loading]);

  const sendMessage = async (textOverride?: string) => {
    const query = (textOverride ?? input).trim();
    if (!query || loading) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: query,
      timestamp: new Date().toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    const nextMsgs = [...messages, userMsg];
    setMessages(nextMsgs);
    saveMessages(nextMsgs);
    if (!textOverride) setInput("");
    setLoading(true);

    try {
      const auth = getStoredAuth();
      const historyPayload = nextMsgs.slice(-10, -1).map((m) => ({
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
        { headers: getEntitlementHeaders() }
      );

      const data = res.data;
      if (data?.quota) setQuotaInfo(data.quota);

      const botMsg: ChatMessage = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content: data.reply || "I couldn't generate a response. Please try again.",
        intent: data.intent,
        mode: data.mode,
        tokensUsed: data?.quota?.last_message_tokens,
        cards: data.cards || [],
        links: data.links || [],
        follow_ups: data.follow_ups || [],
        timestamp: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };
      const updated = [...nextMsgs, botMsg];
      setMessages(updated);
      saveMessages(updated);
    } catch (err: any) {
      const respData = err?.response?.data;
      if (respData?.quota) setQuotaInfo(respData.quota);
      const isLimit =
        err?.response?.status === 429 && respData?.code === "ai_token_limit_reached";
      const detail =
        respData?.detail ||
        "Could not reach the CAP Compass AI API. Please verify the backend is running.";
      const errMsg: ChatMessage = {
        id: `e-${Date.now()}`,
        role: "assistant",
        content: `**${isLimit ? "Daily Token Limit Reached" : "Notice"}:** ${detail}`,
        isLimitError: isLimit && !respData?.is_pro,
        timestamp: new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
      };
      const updated = [...nextMsgs, errMsg];
      setMessages(updated);
      saveMessages(updated);
    } finally {
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 60);
    }
  };

  const clearChat = () => {
    setMessages([]);
    saveMessages([]);
    inputRef.current?.focus();
  };

  const copyMessage = (id: string, content: string) => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(content).catch(() => undefined);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1600);
    }
  };

  return (
    <div className="flex-1 flex flex-col bg-[#F8FAFC] min-h-[calc(100vh-3.5rem)]">
      {/* Top Knowledge & Status Banner */}
      <div className="bg-white border-b border-[#E2E8F0] px-4 sm:px-6 py-4">
        <div className="max-w-5xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#172554] text-white flex items-center justify-center shrink-0 shadow-xs">
              <Bot size={20} />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-lg sm:text-xl font-extrabold text-[#172554] tracking-tight">
                  CAP Compass AI Counsellor
                </h1>
                <span className="inline-flex items-center gap-1 text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  {modeLabel}
                </span>
              </div>
              <p className="text-xs text-[#64748B] mt-0.5">
                Instant answers grounded in every college&apos;s packages, fees, GPS location,
                cutoffs, 2026–27 seat matrix, JoSAA IIT/NIT/NIRF &amp; 8-semester syllabi.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {quotaInfo && !quotaInfo.is_pro && (
              <button
                type="button"
                onClick={() =>
                  openUpgradeModal(
                    "pro",
                    "Upgrade to CAP Pro (₹199) for 75,000 daily AI tokens (25× more than Starter Free's 3,000 tokens/day)!"
                  )
                }
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold cursor-pointer shadow-2xs"
              >
                <Crown size={13} /> Pro: 75K Tokens/Day • ₹199
              </button>
            )}
            {messages.length > 0 && (
              <button
                type="button"
                onClick={clearChat}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white hover:bg-[#F8FAFC] border border-[#E2E8F0] text-xs font-semibold text-[#172554] cursor-pointer"
              >
                <RotateCcw size={13} /> New Chat
              </button>
            )}
          </div>
        </div>

        {/* Live Tier & Daily Token Budget Bar */}
        {quotaInfo && (
          <div className="max-w-5xl mx-auto mt-3">
            <AITokenQuotaBar quota={quotaInfo} />
          </div>
        )}

        {/* Live Indexed Website Coverage Strip */}
        <div className="max-w-5xl mx-auto mt-3 flex flex-wrap gap-1.5">
          {[
            {
              label: `${kb?.maharashtra_colleges ?? 400} MH Colleges`,
              icon: Building2,
            },
            {
              label: `${(kb?.maharashtra_cutoff_records ?? 198336).toLocaleString()} CAP Cutoffs`,
              icon: Database,
            },
            {
              label: `${kb?.verified_placement_fee_profiles ?? 65} Verified Package & Fee Profiles`,
              icon: Wallet,
            },
            {
              label: `${kb?.josaa_central_institutes ?? 130} IIT/NIT/IIIT & ${kb?.nirf_2025_rankings ?? 100} NIRF`,
              icon: Globe,
            },
            {
              label: `${kb?.seat_matrix_courses_2026 ?? 2339} Courses (2026–27 Intake)`,
              icon: GitCompare,
            },
            {
              label: `${kb?.branch_syllabi ?? 25} Branch Syllabi & 28 States`,
              icon: BookOpen,
            },
          ].map((stat) => (
            <span
              key={stat.label}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] text-[11px] font-semibold text-[#475569]"
            >
              <stat.icon size={12} className="text-[#4F46E5]" />
              {stat.label}
            </span>
          ))}
        </div>
      </div>

      {/* Main Conversation Stream */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-4 sm:px-6 py-6"
      >
        <div className="max-w-5xl mx-auto space-y-5">
          {messages.length === 0 ? (
            <div className="space-y-5">
              <div className="bg-[#172554] border border-[#1E3A8A] text-white rounded-2xl p-5 sm:p-6 shadow-xs">
                <div className="flex items-center gap-2 text-xs font-mono font-bold uppercase tracking-wider text-indigo-200 mb-1.5">
                  <Sparkles size={14} /> Complete Website Knowledge Assistant
                </div>
                <h2 className="text-lg sm:text-xl font-extrabold tracking-tight">
                  Ask about ANY college, package, fee, location, cutoff, rank, syllabus, or CAP rule
                </h2>
                <p className="text-xs sm:text-sm text-indigo-100/90 mt-1.5 max-w-3xl leading-relaxed">
                  Type a college name or DTE code (like <strong className="text-white">COEP</strong>,{" "}
                  <strong className="text-white">VJTI</strong>,{" "}
                  <strong className="text-white">SPIT</strong>,{" "}
                  <strong className="text-white">PICT</strong>,{" "}
                  <strong className="text-white">IIT Bombay</strong>,{" "}
                  <strong className="text-white">VNIT Nagpur</strong>), paste your MHT-CET or JEE
                  percentile/rank, compare up to 4 colleges, or ask about scholarships &amp; 2026
                  ACAP spot vacancies.
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
                {PROMPT_CATEGORIES.map((cat) => (
                  <div
                    key={cat.title}
                    className="bg-white rounded-2xl border border-[#E2E8F0] p-4 space-y-2.5 shadow-2xs"
                  >
                    <div className="flex items-center gap-2 text-xs font-extrabold text-[#172554]">
                      <div className="w-7 h-7 rounded-lg bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center shrink-0">
                        <cat.icon size={14} />
                      </div>
                      <span>{cat.title}</span>
                    </div>
                    <div className="space-y-1.5">
                      {cat.prompts.map((p) => (
                        <button
                          key={p}
                          type="button"
                          onClick={() => sendMessage(p)}
                          className="w-full text-left px-2.5 py-2 rounded-xl bg-[#F8FAFC] hover:bg-[#EEF2FF] border border-[#E2E8F0]/80 hover:border-[#4F46E5]/35 text-[11.5px] font-medium text-[#334155] hover:text-[#172554] transition-all flex items-start justify-between gap-2 cursor-pointer"
                        >
                          <span className="leading-snug">{p}</span>
                          <ArrowUpRight size={13} className="text-[#4F46E5] shrink-0 mt-0.5" />
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg, idx) => {
              const isUser = msg.role === "user";
              const isLatestBot = !isUser && idx === messages.length - 1;
              return (
                <div
                  key={msg.id}
                  className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`rounded-2xl px-4 sm:px-5 py-3.5 ${
                      isUser
                        ? "bg-[#4F46E5] text-white rounded-br-md shadow-xs max-w-[85%] sm:max-w-[70%]"
                        : "bg-white border border-[#E2E8F0] text-[#1E293B] rounded-bl-md shadow-2xs w-full"
                    }`}
                  >
                    {isUser ? (
                      <p className="text-sm leading-relaxed whitespace-pre-wrap">
                        {msg.content}
                      </p>
                    ) : (
                      <div className="space-y-3.5">
                        <SafeMarkdown content={msg.content} />

                        {msg.cards && msg.cards.length > 0 && (
                          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5 pt-1">
                            {msg.cards.map((card, cIdx) => (
                              <AIEntityCard key={`${card.code}-${cIdx}`} card={card} />
                            ))}
                          </div>
                        )}

                        {msg.links && msg.links.length > 0 && (
                          <div className="flex flex-wrap gap-2 pt-2 border-t border-[#F1F5F9]">
                            {msg.links.map((l, lIdx) => (
                              <Link
                                key={lIdx}
                                href={l.href}
                                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-[#F8FAFC] hover:bg-[#EEF2FF] text-[#172554] hover:text-[#4F46E5] border border-[#E2E8F0] text-xs font-semibold transition-colors"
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
                              className="px-4 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold inline-flex items-center gap-2 transition-colors cursor-pointer shadow-xs"
                            >
                              <Crown size={14} /> Unlock CAP Pro (75,000 Tokens/Day) • ₹199
                            </button>
                          </div>
                        )}

                        <div className="flex items-center justify-between pt-1 text-[11px] text-[#94A3B8]">
                          <div className="flex items-center gap-2">
                            <span>{msg.timestamp}</span>
                            {msg.tokensUsed != null && (
                              <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[#EEF2FF] text-[#4338CA] font-semibold">
                                {msg.tokensUsed.toLocaleString()} tokens
                              </span>
                            )}
                            {msg.intent && (
                              <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[#F1F5F9] text-[#64748B]">
                                {msg.intent}
                              </span>
                            )}
                          </div>
                          <button
                            type="button"
                            onClick={() => copyMessage(msg.id, msg.content)}
                            className="inline-flex items-center gap-1 hover:text-[#4F46E5] cursor-pointer"
                          >
                            {copiedId === msg.id ? (
                              <>
                                <Check size={12} className="text-emerald-600" /> Copied
                              </>
                            ) : (
                              <>
                                <Copy size={12} /> Copy Answer
                              </>
                            )}
                          </button>
                        </div>
                      </div>
                    )}
                  </div>

                  {isLatestBot && msg.follow_ups && msg.follow_ups.length > 0 && (
                    <AIFollowUpChips
                      followUps={msg.follow_ups}
                      onSelect={(q) => sendMessage(q)}
                      disabled={loading}
                    />
                  )}
                </div>
              );
            })
          )}

          {loading && (
            <div className="bg-white border border-[#E2E8F0] rounded-2xl rounded-bl-md px-4 py-3 shadow-2xs inline-flex items-center gap-2.5 text-xs text-[#64748B]">
              <span className="flex gap-1">
                <span className="w-2 h-2 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:0ms]" />
                <span className="w-2 h-2 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:140ms]" />
                <span className="w-2 h-2 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:280ms]" />
              </span>
              <span>Querying live CAP Compass college, package, cutoff &amp; NIRF databases…</span>
            </div>
          )}
        </div>
      </div>

      {/* Sticky Bottom Composer */}
      {(() => {
        const maxChars = quotaInfo?.max_input_chars ?? 400;
        const isExhausted =
          quotaInfo != null &&
          (quotaInfo.tokens_remaining <= 0 || quotaInfo.messages_remaining <= 0);
        return (
          <div className="sticky bottom-16 md:bottom-0 bg-white/95 backdrop-blur-md border-t border-[#E2E8F0] px-4 sm:px-6 py-3 z-20">
            <div className="max-w-5xl mx-auto">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  sendMessage();
                }}
                className={`flex items-end gap-2.5 border rounded-2xl px-4 py-2.5 shadow-2xs transition-colors ${
                  isExhausted
                    ? "bg-red-50/50 border-red-200"
                    : "bg-[#F8FAFC] border-[#CBD5E1] focus-within:border-[#4F46E5] focus-within:bg-white"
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
                      sendMessage();
                    }
                  }}
                  placeholder={
                    isExhausted
                      ? "Daily Free token limit reached — upgrade to CAP Pro for 75,000 tokens/day!"
                      : "Ask anything — e.g. 'COEP fees, package, location & CS cutoff', '97.5%ile OBC Pune CS', 'Compare VJTI vs SPIT', 'IIT Bombay cutoffs'…"
                  }
                  className="flex-1 bg-transparent text-sm text-[#172554] placeholder:text-[#94A3B8] focus:outline-none resize-none max-h-32 leading-relaxed disabled:cursor-not-allowed"
                />
                <button
                  type="submit"
                  disabled={!input.trim() || loading || isExhausted}
                  aria-label="Send message"
                  className="px-4 h-9 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] disabled:bg-[#CBD5E1] text-white text-xs font-bold inline-flex items-center gap-1.5 shrink-0 transition-colors cursor-pointer disabled:cursor-not-allowed"
                >
                  <Send size={14} />
                  <span className="hidden sm:inline">Ask AI</span>
                </button>
              </form>
              <div className="flex items-center justify-between px-1 pt-1.5 text-[11px] text-[#64748B]">
                <span className="font-mono">
                  {input.length}/{maxChars} chars •{" "}
                  {quotaInfo?.is_pro
                    ? `${quotaInfo.tier_label} (${quotaInfo.tokens_remaining.toLocaleString()} tokens left)`
                    : "Starter Free: 3,000 tokens/day (Pro: 75,000 • VIP: 200,000)"}
                </span>
                {quotaInfo && !quotaInfo.is_pro && (
                  <button
                    type="button"
                    onClick={() =>
                      openUpgradeModal(
                        "pro",
                        "Unlock 75,000 daily AI tokens (25× more than Free) and 1,500-char prompts with CAP Pro!"
                      )
                    }
                    className="text-[#4F46E5] font-bold hover:underline cursor-pointer"
                  >
                    Upgrade for 25× More Tokens →
                  </button>
                )}
                <TrustBar
                  sources={[
                    "198,336 MH CAP Cutoffs (2023–2026)",
                    "67,442 JoSAA Cutoffs",
                    "MoE NIRF 2025 & Maharashtra FRA",
                  ]}
                  cutoffYear="Live Verified Database Index"
                  disclaimer="AI responses summarize verified CAP Compass historical cutoff, fee, and seat matrix archives for guidance only; verify critical round choices on official DTE/JoSAA portals."
                />
              </div>
            </div>
          </div>
        );
      })()}
    </div>
  );
}
