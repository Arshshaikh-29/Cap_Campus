"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import axios from "axios";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowUpRight,
  Bot,
  Check,
  Copy,
  Crown,
  Maximize2,
  RotateCcw,
  Send,
  Sparkles,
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
const SESSION_KEY = "cap_compass_ai_chat_v1";

const DEFAULT_STARTERS = [
  "Tell me everything about COEP Pune (package, fees, location, cutoffs)",
  "What colleges can I get at 97.5 percentile GOPENS in Pune CS?",
  "Should I freeze or float PCCOE at 97.8 percentile GOPENS?",
  "Which colleges in Pune have Goldman Sachs and PhonePe placements?",
  "Compare VNIT Nagpur vs COEP Pune fees, NIRF rank & placements",
  "Explain Girls 100% fee waiver, TFWS & CAP documents",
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

export default function AIChatbotWidget() {
  const pathname = usePathname() || "/";
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [quota, setQuota] = useState<AIQuotaInfo | null>(null);
  const [isSignedIn, setIsSignedIn] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const fetchQuota = () => {
    if (!getStoredAuth()?.token) return;
    axios
      .get(`${API_BASE}/ai/quota`, { headers: getEntitlementHeaders() })
      .then((res) => {
        if (res.data?.quota) setQuota(res.data.quota);
      })
      .catch(() => undefined);
  };

  const currentCollegeCode = useMemo(() => {
    const m = pathname.match(/^\/college\/([0-9]{4,6})/);
    return m ? m[1] : null;
  }, [pathname]);

  // Hide floating widget on the dedicated full-screen /ai-chat, /map, and /admin console routes
  const isFullPage =
    pathname.startsWith("/ai-chat") ||
    pathname.startsWith("/map") ||
    pathname.startsWith("/admin");

  useEffect(() => {
    setMessages(loadSavedMessages());
    const syncAuthAndQuota = () => {
      const signed = Boolean(getStoredAuth()?.token);
      setIsSignedIn(signed);
      if (signed) {
        fetchQuota();
      } else {
        setOpen(false);
        setQuota(null);
      }
    };
    syncAuthAndQuota();
    window.addEventListener("cap_plan_updated", syncAuthAndQuota);
    window.addEventListener("cap_auth_updated", syncAuthAndQuota);
    return () => {
      window.removeEventListener("cap_plan_updated", syncAuthAndQuota);
      window.removeEventListener("cap_auth_updated", syncAuthAndQuota);
    };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey && e.key.toLowerCase() === "a") {
        e.preventDefault();
        setOpen((prev) => !prev);
      } else if (e.key === "Escape" && open) {
        setOpen(false);
      }
    };
    const onOpenChat = (e: Event) => {
      const custom = e as CustomEvent<{ prompt?: string }>;
      setOpen(true);
      if (custom.detail?.prompt) {
        setTimeout(() => sendMessage(custom.detail.prompt!), 120);
      }
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("cap_open_ai_chat", onOpenChat);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("cap_open_ai_chat", onOpenChat);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  useEffect(() => {
    if (open) {
      fetchQuota();
      setTimeout(() => {
        inputRef.current?.focus();
        scrollToBottom();
      }, 80);
    }
  }, [open]);

  useEffect(() => {
    scrollToBottom();
  }, [messages.length, loading]);

  const scrollToBottom = () => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  };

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
            current_page: pathname,
            college_code: currentCollegeCode,
            saved_score: auth?.user?.saved_score ?? null,
            saved_input_type: auth?.user?.saved_input_type ?? null,
            saved_category: auth?.user?.saved_category ?? "GOPENS",
          },
        },
        { headers: getEntitlementHeaders() }
      );

      const data = res.data;
      if (data?.quota) {
        setQuota(data.quota);
      }

      const botMsg: ChatMessage = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content: data.reply || "I couldn't generate a response. Please try rephrasing.",
        intent: data.intent,
        mode: data.mode,
        tokensUsed: data?.quota?.last_message_tokens,
        cards: data.cards || [],
        links: data.links || [],
        follow_ups: data.follow_ups || [],
        sources: data.sources || [],
        latencyMs: data.latency_ms,
        confidence: data.confidence,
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
      if (respData?.quota) {
        setQuota(respData.quota);
      }
      const isLimit =
        err?.response?.status === 429 && respData?.code === "ai_token_limit_reached";
      const detail =
        respData?.detail ||
        "Could not reach the CAP Compass AI backend right now. Please make sure the API server is running and try again.";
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
    }
  };

  const clearChat = () => {
    setMessages([]);
    saveMessages([]);
  };

  const copyMessage = (id: string, content: string) => {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(content).catch(() => undefined);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1600);
    }
  };

  if (isFullPage || !isSignedIn) return null;

  return (
    <div className="print:hidden">
      {/* FLOATING CHAT DRAWER */}
      <AnimatePresence>
        {open && (
          <motion.section
            role="dialog"
            aria-label="CAP Compass AI Counsellor"
            initial={{ opacity: 0, y: 18, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 14, scale: 0.96 }}
            transition={{ type: "spring", stiffness: 420, damping: 32 }}
            className="fixed bottom-[calc(4.75rem+env(safe-area-inset-bottom,0px))] md:bottom-20 right-3 sm:right-5 z-[60] w-[calc(100vw-24px)] sm:w-[440px] h-[min(76dvh,640px)] bg-white rounded-2xl border border-[#E2E8F0] shadow-[0_20px_50px_-12px_rgba(15,23,42,0.24)] flex flex-col overflow-hidden"
          >
            {/* Header */}
            <div className="bg-[#172554] text-white px-4 py-3 flex items-center justify-between gap-2 shrink-0 border-b border-white/10">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-8 h-8 rounded-xl bg-white/15 border border-white/20 flex items-center justify-center shrink-0">
                  <Bot size={17} className="text-white" />
                </div>
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <h2 className="text-sm font-extrabold tracking-tight truncate">
                      CAP Compass AI
                    </h2>
                    <span className="inline-flex items-center gap-1 text-[9px] font-mono font-bold uppercase px-1.5 py-0.5 rounded-full bg-emerald-400/20 text-emerald-200 border border-emerald-300/30">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-300 animate-pulse" />
                      Live DB
                    </span>
                  </div>
                  <p className="text-[10px] text-indigo-100/90 truncate">
                    400 MH Colleges • 130 JoSAA • NIRF • Packages &amp; Maps
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-1 shrink-0">
                <Link
                  href="/ai-chat"
                  onClick={() => setOpen(false)}
                  title="Open full-screen AI Counsellor"
                  className="p-1.5 rounded-lg text-indigo-100 hover:text-white hover:bg-white/15 transition-colors"
                >
                  <Maximize2 size={14} />
                </Link>
                {messages.length > 0 && (
                  <button
                    type="button"
                    onClick={clearChat}
                    title="Clear conversation"
                    className="p-1.5 rounded-lg text-indigo-100 hover:text-white hover:bg-white/15 transition-colors cursor-pointer"
                  >
                    <RotateCcw size={14} />
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  title="Close AI Counsellor"
                  aria-label="Close AI Counsellor"
                  className="p-1.5 rounded-lg text-indigo-100 hover:text-white hover:bg-white/15 transition-colors cursor-pointer"
                >
                  <X size={16} />
                </button>
              </div>
            </div>

            {/* Live Pro vs Free Token Budget Meter */}
            <AITokenQuotaBar quota={quota} compact />

            {/* Page-Aware College Context Strip */}
            {currentCollegeCode && (
              <div className="px-3.5 py-2 bg-[#EEF2FF] border-b border-[#4F46E5]/15 flex items-center justify-between gap-2 shrink-0">
                <span className="text-[11px] font-semibold text-[#172554] truncate">
                  Viewing <span className="font-mono text-[#4F46E5]">DTE {currentCollegeCode}</span>
                </span>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    type="button"
                    onClick={() =>
                      sendMessage(
                        `Tell me full details, packages, fees, location and cutoffs for DTE ${currentCollegeCode}`
                      )
                    }
                    className="px-2 py-0.5 rounded-md bg-white hover:bg-[#4F46E5] text-[#4F46E5] hover:text-white border border-[#4F46E5]/20 text-[10px] font-bold transition-colors cursor-pointer"
                  >
                    Full Summary
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      sendMessage(`Show 2026 seat matrix and ACAP vacancies for ${currentCollegeCode}`)
                    }
                    className="px-2 py-0.5 rounded-md bg-white hover:bg-[#4F46E5] text-[#4F46E5] hover:text-white border border-[#4F46E5]/20 text-[10px] font-bold transition-colors cursor-pointer"
                  >
                    Seats
                  </button>
                </div>
              </div>
            )}

            {/* Messages Timeline */}
            <div
              ref={scrollRef}
              className="flex-1 overflow-y-auto px-3.5 py-3.5 space-y-3.5 bg-[#F8FAFC]"
            >
              {messages.length === 0 ? (
                <div className="space-y-3">
                  <div className="bg-white rounded-2xl border border-[#E2E8F0] p-3.5 space-y-2 shadow-2xs">
                    <div className="flex items-center gap-2 text-xs font-extrabold text-[#172554]">
                      <Sparkles size={14} className="text-[#4F46E5]" />
                      Ask Anything on CAP Compass
                    </div>
                    <p className="text-[12px] text-[#475569] leading-relaxed">
                      I have live access to every college&apos;s{" "}
                      <strong className="text-[#172554]">
                        packages, fees, ROI, GPS location, official website, 2023–2026 cutoffs,
                        2026–27 seat matrix, JoSAA IIT/NIT/IIIT &amp; NIRF Top-100 data, 8-sem
                        syllabi, scholarships, and CAP rules
                      </strong>
                      .
                    </p>
                  </div>

                  <div className="space-y-1.5">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-[#64748B] px-1">
                      Popular Questions
                    </div>
                    <div className="grid grid-cols-1 gap-1.5">
                      {DEFAULT_STARTERS.map((q) => (
                        <button
                          key={q}
                          type="button"
                          onClick={() => sendMessage(q)}
                          className="w-full text-left px-3 py-2 rounded-xl bg-white hover:bg-[#EEF2FF]/70 border border-[#E2E8F0] hover:border-[#4F46E5]/35 text-[12px] font-medium text-[#1E293B] hover:text-[#172554] transition-all flex items-center justify-between gap-2 cursor-pointer"
                        >
                          <span className="line-clamp-1">{q}</span>
                          <ArrowUpRight size={13} className="text-[#4F46E5] shrink-0" />
                        </button>
                      ))}
                    </div>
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
                        className={`max-w-[94%] rounded-2xl px-3.5 py-2.5 ${
                          isUser
                            ? "bg-[#4F46E5] text-white rounded-br-md shadow-xs"
                            : "bg-white border border-[#E2E8F0] text-[#1E293B] rounded-bl-md shadow-2xs w-full"
                        }`}
                      >
                        {isUser ? (
                          <p className="text-[12.5px] leading-relaxed whitespace-pre-wrap">
                            {msg.content}
                          </p>
                        ) : (
                          <div className="space-y-2.5">
                            <AISourcesAccordion
                              sources={msg.sources}
                              latencyMs={msg.latencyMs}
                              mode={msg.mode}
                              compact
                            />
                            <SafeMarkdown
                              content={msg.content}
                              compact
                              onNavigate={() => setOpen(false)}
                            />

                            {/* Interactive Entity Cards */}
                            {msg.cards && msg.cards.length > 0 && (
                              <div className="space-y-2 pt-1">
                                {msg.cards.map((card, cIdx) => (
                                  <AIEntityCard
                                    key={`${card.code}-${cIdx}`}
                                    card={card}
                                    compact
                                    onNavigate={() => setOpen(false)}
                                  />
                                ))}
                              </div>
                            )}

                            {/* Internal Quick Links */}
                            {msg.links && msg.links.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 pt-1 border-t border-[#F1F5F9]">
                                {msg.links.map((l, lIdx) => (
                                  <Link
                                    key={lIdx}
                                    href={l.href}
                                    onClick={() => setOpen(false)}
                                    className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-[#F8FAFC] hover:bg-[#EEF2FF] text-[#172554] hover:text-[#4F46E5] border border-[#E2E8F0] text-[10px] font-semibold transition-colors"
                                  >
                                    {l.label} <ArrowUpRight size={10} />
                                  </Link>
                                ))}
                              </div>
                            )}

                            {msg.isLimitError && (
                              <button
                                type="button"
                                onClick={() =>
                                  openUpgradeModal(
                                    "pro",
                                    "Upgrade to CAP Pro (₹199) for 75,000 daily AI tokens (25× more than Starter Free)!"
                                  )
                                }
                                className="w-full py-2 px-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs font-bold flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
                              >
                                <Crown size={13} /> Unlock CAP Pro (75,000 Tokens/Day) • ₹199
                              </button>
                            )}

                            {/* Message Footer */}
                            <div className="flex items-center justify-between pt-0.5 text-[10px] text-[#94A3B8]">
                              <div className="flex items-center gap-1.5">
                                <span>{msg.timestamp}</span>
                                {msg.tokensUsed != null && (
                                  <span className="font-mono text-[9.5px] px-1.5 py-0.5 rounded bg-[#F1F5F9] text-[#64748B]">
                                    {msg.tokensUsed} tok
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
                                    <Check size={11} className="text-emerald-600" /> Copied
                                  </>
                                ) : (
                                  <>
                                    <Copy size={11} /> Copy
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
                <div className="flex items-start">
                  <div className="bg-white border border-[#E2E8F0] rounded-2xl rounded-bl-md px-3.5 py-2.5 shadow-2xs flex items-center gap-2 text-xs text-[#64748B]">
                    <span className="flex gap-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:0ms]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:140ms]" />
                      <span className="w-1.5 h-1.5 rounded-full bg-[#4F46E5] animate-bounce [animation-delay:280ms]" />
                    </span>
                    <span>Searching live college &amp; cutoff database…</span>
                  </div>
                </div>
              )}
            </div>

            {/* Composer */}
            {(() => {
              const maxChars = quota?.max_input_chars ?? 400;
              const isExhausted =
                quota != null &&
                (quota.tokens_remaining <= 0 || quota.messages_remaining <= 0);
              return (
                <div className="p-2.5 bg-white border-t border-[#E2E8F0] shrink-0">
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      sendMessage();
                    }}
                    className={`flex items-end gap-2 border rounded-xl px-3 py-2 transition-colors ${
                      isExhausted
                        ? "bg-red-50/50 border-red-200"
                        : "bg-[#F8FAFC] border-[#E2E8F0] focus-within:border-[#4F46E5] focus-within:bg-white"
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
                          ? "Daily token limit reached — upgrade to Pro for 75,000 tokens/day"
                          : "Ask about any college, package, fees, location, cutoff…"
                      }
                      className="flex-1 bg-transparent text-xs text-[#172554] placeholder:text-[#94A3B8] focus:outline-none resize-none max-h-24 leading-relaxed disabled:cursor-not-allowed"
                    />
                    <button
                      type="submit"
                      disabled={!input.trim() || loading || isExhausted}
                      aria-label="Send message"
                      className="w-8 h-8 rounded-lg bg-[#4F46E5] hover:bg-[#4338CA] disabled:bg-[#CBD5E1] text-white flex items-center justify-center shrink-0 transition-colors cursor-pointer disabled:cursor-not-allowed"
                    >
                      <Send size={14} />
                    </button>
                  </form>
                  <div className="flex items-center justify-between px-1 pt-1.5 text-[10px] text-[#94A3B8]">
                    <span className="font-mono">
                      {input.length}/{maxChars} chars •{" "}
                      {quota?.is_pro ? "Pro Priority" : "Free (3K tok/day)"}
                    </span>
                    <Link
                      href="/ai-chat"
                      onClick={() => setOpen(false)}
                      className="text-[#4F46E5] font-semibold hover:underline"
                    >
                      Full Screen
                    </Link>
                  </div>
                </div>
              );
            })()}
          </motion.section>
        )}
      </AnimatePresence>

      {/* FLOATING ACTION BUTTON (FAB) */}
      <motion.button
        type="button"
        onClick={() => setOpen((p) => !p)}
        whileHover={{ scale: 1.02 }}
        whileTap={{ scale: 0.97 }}
        title="CAP Compass AI Counsellor (Alt+A)"
        aria-label={open ? "Close AI Counsellor" : "Open AI Counsellor"}
        className="fixed bottom-[calc(4.75rem+env(safe-area-inset-bottom,0px))] md:bottom-5 right-3.5 sm:right-5 z-[45] h-11 px-3.5 sm:px-4 rounded-full bg-[#172554] hover:bg-[#1E3A8A] text-white shadow-[0_8px_24px_-6px_rgba(15,23,42,0.28)] border border-white/15 flex items-center gap-2 cursor-pointer"
      >
        <span className="relative flex items-center justify-center">
          {open ? <X size={17} /> : <Sparkles size={16} className="text-[#C7D2FE]" />}
          {!open && (
            <span className="absolute -top-1 -right-1 w-2 h-2 rounded-full bg-emerald-400 ring-2 ring-[#172554]" />
          )}
        </span>
        <span className="text-xs font-semibold tracking-tight">
          {open ? "Close" : "Ask AI"}
        </span>
      </motion.button>
    </div>
  );
}
