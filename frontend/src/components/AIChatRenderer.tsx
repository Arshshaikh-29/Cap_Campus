"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowUpRight,
  BookOpen,
  Building2,
  Crown,
  ExternalLink,
  Globe,
  Lock,
  MapPin,
  Sparkles,
  Zap,
} from "lucide-react";
import { openUpgradeModal } from "@/lib/plan";

export interface AIQuotaInfo {
  date: string;
  resets_at?: string;
  tier: "free" | "pro" | "vip" | string;
  tier_label?: string;
  is_pro: boolean;
  messages_used: number;
  messages_limit: number;
  messages_remaining: number;
  tokens_used: number;
  tokens_limit: number;
  tokens_remaining: number;
  tokens_percent_used: number;
  max_input_chars: number;
  max_output_tokens: number;
  max_history_turns?: number;
  last_message_tokens?: number;
  pro_tokens_limit?: number;
  vip_tokens_limit?: number;
  free_tokens_limit?: number;
}

export interface AICardMetric {
  label: string;
  value: string;
}

export interface AICardData {
  type: "college" | "josaa_institute" | "branch" | string;
  code: string;
  title: string;
  subtitle?: string;
  href?: string;
  google_maps_url?: string | null;
  official_website?: string | null;
  metrics?: AICardMetric[];
}

export interface AINavLink {
  label: string;
  href: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  intent?: string;
  mode?: string;
  tokensUsed?: number;
  isLimitError?: boolean;
  cards?: AICardData[];
  links?: AINavLink[];
  follow_ups?: string[];
  timestamp: string;
}

function isSafeHref(url: string): boolean {
  const u = (url || "").trim();
  return u.startsWith("/") || u.startsWith("https://") || u.startsWith("http://");
}

function renderInline(text: string, onNavigate?: () => void): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  // Matches: [label](url) | **bold** | `code` | *italic*
  const pattern =
    /\[([^\]]+)\]\(([^)\s]+)\)|\*\*([^*]+)\*\*|`([^`]+)`|\*([^*]+)\*/g;
  let lastIndex = 0;
  let m: RegExpExecArray | null;
  let keyIdx = 0;

  while ((m = pattern.exec(text)) !== null) {
    if (m.index > lastIndex) {
      nodes.push(text.slice(lastIndex, m.index));
    }
    if (m[1] !== undefined && m[2] !== undefined) {
      const label = m[1];
      const href = m[2];
      if (isSafeHref(href)) {
        if (href.startsWith("/")) {
          nodes.push(
            <Link
              key={`lnk-${keyIdx++}`}
              href={href}
              onClick={onNavigate}
              className="font-semibold text-[#4F46E5] hover:text-[#4338CA] underline decoration-[#4F46E5]/30 underline-offset-2"
            >
              {label}
            </Link>
          );
        } else {
          nodes.push(
            <a
              key={`ext-${keyIdx++}`}
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-[#4F46E5] hover:text-[#4338CA] underline decoration-[#4F46E5]/30 underline-offset-2 inline-flex items-center gap-0.5"
            >
              {label}
              <ExternalLink size={10} className="inline shrink-0" />
            </a>
          );
        }
      } else {
        nodes.push(label);
      }
    } else if (m[3] !== undefined) {
      nodes.push(
        <strong key={`b-${keyIdx++}`} className="font-bold text-[#172554]">
          {m[3]}
        </strong>
      );
    } else if (m[4] !== undefined) {
      nodes.push(
        <code
          key={`c-${keyIdx++}`}
          className="px-1.5 py-0.5 rounded-md bg-[#EEF2FF] text-[#4338CA] font-mono text-[11px] font-semibold"
        >
          {m[4]}
        </code>
      );
    } else if (m[5] !== undefined) {
      nodes.push(
        <em key={`i-${keyIdx++}`} className="italic text-[#475569]">
          {m[5]}
        </em>
      );
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }
  return nodes;
}

function parseTableCells(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((c) => c.trim());
}

function isTableSeparator(line: string): boolean {
  const trimmed = line.trim();
  return /^\|?[\s:]*-{2,}[\s:]*(\|[\s:]*-{2,}[\s:]*)*\|?$/.test(trimmed);
}

export function SafeMarkdown({
  content,
  onNavigate,
  compact = false,
}: {
  content: string;
  onNavigate?: () => void;
  compact?: boolean;
}) {
  const lines = (content || "").split(/\r?\n/);
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let blkKey = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i++;
      continue;
    }

    // Markdown Table
    if (
      trimmed.includes("|") &&
      i + 1 < lines.length &&
      isTableSeparator(lines[i + 1])
    ) {
      const headers = parseTableCells(lines[i]);
      i += 2;
      const bodyRows: string[][] = [];
      while (i < lines.length && lines[i].trim().includes("|")) {
        bodyRows.push(parseTableCells(lines[i]));
        i++;
      }
      blocks.push(
        <div
          key={`tbl-${blkKey++}`}
          className="my-2 overflow-x-auto rounded-xl border border-[#E2E8F0] bg-white"
        >
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-[#F8FAFC] border-b border-[#E2E8F0]">
                {headers.map((h, hIdx) => (
                  <th
                    key={hIdx}
                    className={`${
                      compact ? "px-2 py-1.5 text-[10px]" : "px-3 py-2 text-[11px]"
                    } font-bold uppercase tracking-wider text-[#475569] whitespace-nowrap`}
                  >
                    {renderInline(h, onNavigate)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {bodyRows.map((row, rIdx) => (
                <tr
                  key={rIdx}
                  className={rIdx % 2 === 1 ? "bg-[#F8FAFC]/50" : "bg-white"}
                >
                  {row.map((cell, cIdx) => (
                    <td
                      key={cIdx}
                      className={`${
                        compact ? "px-2 py-1.5 text-[11px]" : "px-3 py-2 text-xs"
                      } text-[#1E293B] align-top whitespace-nowrap`}
                    >
                      {renderInline(cell, onNavigate)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // Headings
    if (trimmed.startsWith("### ")) {
      blocks.push(
        <h3
          key={`h3-${blkKey++}`}
          className={`${
            compact ? "text-[13px]" : "text-sm sm:text-[15px]"
          } font-extrabold text-[#172554] mt-2 first:mt-0 mb-1 tracking-tight`}
        >
          {renderInline(trimmed.slice(4), onNavigate)}
        </h3>
      );
      i++;
      continue;
    }
    if (trimmed.startsWith("#### ")) {
      blocks.push(
        <h4
          key={`h4-${blkKey++}`}
          className={`${
            compact ? "text-[11px]" : "text-xs"
          } font-bold uppercase tracking-wider text-[#4F46E5] mt-2.5 mb-1`}
        >
          {renderInline(trimmed.slice(5), onNavigate)}
        </h4>
      );
      i++;
      continue;
    }

    // Bullet list
    if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      const items: string[] = [];
      while (
        i < lines.length &&
        (lines[i].trim().startsWith("- ") || lines[i].trim().startsWith("* "))
      ) {
        items.push(lines[i].trim().slice(2));
        i++;
      }
      blocks.push(
        <ul key={`ul-${blkKey++}`} className="space-y-1 my-1 pl-3.5 list-disc marker:text-[#4F46E5]">
          {items.map((it, idx) => (
            <li
              key={idx}
              className={`${
                compact ? "text-[12px]" : "text-[13px]"
              } leading-relaxed text-[#334155]`}
            >
              {renderInline(it, onNavigate)}
            </li>
          ))}
        </ul>
      );
      continue;
    }

    // Regular paragraph
    blocks.push(
      <p
        key={`p-${blkKey++}`}
        className={`${
          compact ? "text-[12px]" : "text-[13px]"
        } leading-relaxed text-[#334155] my-1`}
      >
        {renderInline(trimmed, onNavigate)}
      </p>
    );
    i++;
  }

  return <div className="space-y-1">{blocks}</div>;
}

export function AIEntityCard({
  card,
  onNavigate,
  compact = false,
}: {
  card: AICardData;
  onNavigate?: () => void;
  compact?: boolean;
}) {
  const Icon =
    card.type === "josaa_institute"
      ? Globe
      : card.type === "branch"
      ? BookOpen
      : Building2;

  return (
    <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] hover:border-[#4F46E5]/40 transition-colors p-3 space-y-2">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2 min-w-0">
          <div className="w-7 h-7 rounded-lg bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center shrink-0 mt-0.5">
            <Icon size={14} />
          </div>
          <div className="min-w-0">
            <div
              className={`${
                compact ? "text-xs" : "text-[13px]"
              } font-bold text-[#172554] leading-snug line-clamp-2`}
            >
              {card.title}
            </div>
            {card.subtitle && (
              <div className="text-[10px] font-medium text-[#64748B] truncate mt-0.5">
                {card.subtitle}
              </div>
            )}
          </div>
        </div>
        <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-white border border-[#E2E8F0] text-[#172554] shrink-0">
          {card.code}
        </span>
      </div>

      {card.metrics && card.metrics.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-1.5">
          {card.metrics.slice(0, 6).map((m, idx) => (
            <div
              key={idx}
              className="rounded-lg bg-white border border-[#E2E8F0]/80 px-2 py-1"
            >
              <div className="text-[9px] font-semibold uppercase tracking-wider text-[#64748B] truncate">
                {m.label}
              </div>
              <div className="text-[11px] font-mono font-bold text-[#172554] truncate">
                {m.value}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-1.5 pt-0.5">
        {card.href && isSafeHref(card.href) && (
          <Link
            href={card.href}
            onClick={onNavigate}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#4F46E5] hover:bg-[#4338CA] text-white text-[10px] font-semibold transition-colors"
          >
            Full Profile <ArrowUpRight size={11} />
          </Link>
        )}
        {card.google_maps_url && isSafeHref(card.google_maps_url) && (
          <a
            href={card.google_maps_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-white hover:bg-[#EEF2FF] text-[#172554] border border-[#E2E8F0] text-[10px] font-semibold transition-colors"
          >
            <MapPin size={10} className="text-[#4F46E5]" /> Maps
          </a>
        )}
        {card.official_website && isSafeHref(card.official_website) && (
          <a
            href={card.official_website}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-white hover:bg-[#EEF2FF] text-[#172554] border border-[#E2E8F0] text-[10px] font-semibold transition-colors"
          >
            <ExternalLink size={10} className="text-[#4F46E5]" /> Official Site
          </a>
        )}
      </div>
    </div>
  );
}

export function AIFollowUpChips({
  followUps,
  onSelect,
  disabled,
}: {
  followUps: string[];
  onSelect: (q: string) => void;
  disabled?: boolean;
}) {
  if (!followUps || followUps.length === 0) return null;
  return (
    <div className="flex flex-wrap gap-1.5 pt-1.5">
      {followUps.map((q, idx) => (
        <button
          key={idx}
          type="button"
          disabled={disabled}
          onClick={() => onSelect(q)}
          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#EEF2FF]/80 hover:bg-[#4F46E5] text-[#4338CA] hover:text-white border border-[#4F46E5]/20 text-[11px] font-medium transition-colors cursor-pointer disabled:opacity-50 text-left"
        >
          <Sparkles size={10} className="shrink-0" />
          <span className="line-clamp-1">{q}</span>
        </button>
      ))}
    </div>
  );
}

export function formatTokenCount(n: number): string {
  if (n >= 1000) {
    const k = n / 1000;
    return Number.isInteger(k) ? `${k}K` : `${k.toFixed(1)}K`;
  }
  return String(n);
}

export function AITokenQuotaBar({
  quota,
  compact = false,
}: {
  quota: AIQuotaInfo | null;
  compact?: boolean;
}) {
  if (!quota) return null;

  const isPro = quota.is_pro || quota.tier === "pro" || quota.tier === "vip";
  const isVip = quota.tier === "vip";
  const pct = Math.min(100, Math.max(0, quota.tokens_percent_used ?? 0));
  const isExhausted = quota.tokens_remaining <= 0 || quota.messages_remaining <= 0;
  const isLow = !isExhausted && pct >= 75;

  const barColor = isExhausted
    ? "bg-red-500"
    : isLow
    ? "bg-orange-500"
    : isPro
    ? "bg-emerald-500"
    : "bg-[#4F46E5]";

  const proCap = formatTokenCount(quota.pro_tokens_limit ?? 75000);

  return (
    <div
      className={`${
        compact ? "px-3.5 py-2" : "px-4 py-2.5 rounded-2xl border"
      } ${
        isExhausted
          ? "bg-red-50/90 border-red-200"
          : isPro
          ? "bg-emerald-50/60 border-emerald-200/80"
          : "bg-[#F8FAFC] border-[#E2E8F0]"
      } border-b shrink-0`}
    >
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <div className="flex items-center gap-1.5 min-w-0">
          {isPro ? (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-600 text-white text-[10px] font-mono font-bold uppercase tracking-wide shrink-0">
              <Crown size={10} />
              {isVip ? "VIP • 200K/day" : `PRO • ${proCap}/day`}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#E2E8F0] text-[#475569] text-[10px] font-mono font-bold uppercase tracking-wide shrink-0">
              <Zap size={10} className="text-[#4F46E5]" />
              FREE TIER
            </span>
          )}
          <span
            className={`${
              compact ? "text-[10.5px]" : "text-xs"
            } font-mono font-semibold ${
              isExhausted ? "text-red-700" : "text-[#172554]"
            } truncate`}
          >
            {quota.tokens_used.toLocaleString()} / {quota.tokens_limit.toLocaleString()} tokens
          </span>
          {!compact && (
            <span className="text-[11px] text-[#64748B] font-mono hidden sm:inline">
              • {quota.messages_remaining}/{quota.messages_limit} msgs left • resets {quota.resets_at || "00:00 IST"}
            </span>
          )}
        </div>

        {!isPro ? (
          <button
            type="button"
            onClick={() =>
              openUpgradeModal(
                "pro",
                `Upgrade to CAP Pro (₹199) for ${proCap} daily AI tokens (25× more than Starter Free's ${formatTokenCount(
                  quota.tokens_limit
                )} tokens/day) plus longer 1,500-char prompts!`
              )
            }
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#4F46E5] hover:bg-[#4338CA] text-white text-[10px] font-bold transition-colors cursor-pointer shrink-0 shadow-2xs"
          >
            <Crown size={10} />
            {isExhausted ? `Unlock ${proCap} Tokens • ₹199` : `Pro: ${proCap}/day`}
          </button>
        ) : (
          <span className="text-[10px] font-mono font-bold text-emerald-700 shrink-0">
            {quota.tokens_remaining.toLocaleString()} tokens left
          </span>
        )}
      </div>

      {/* Token Progress Bar */}
      <div className="mt-1.5 h-1.5 w-full rounded-full bg-[#E2E8F0] overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-300 ${barColor}`}
          style={{ width: `${Math.max(pct, quota.tokens_used > 0 ? 3 : 0)}%` }}
        />
      </div>

      {isExhausted && !isPro && (
        <div className="mt-1.5 flex items-center gap-1.5 text-[10.5px] font-medium text-red-700">
          <Lock size={11} className="shrink-0" />
          <span>
            Free daily token limit reached. Upgrade to CAP Pro for{" "}
            <strong>75,000 tokens/day (25× more)</strong> or return after 00:00 IST.
          </span>
        </div>
      )}
    </div>
  );
}
