"use client";

import React, { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Database,
  HelpCircle,
  Info,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  className = "",
  children,
  disabled,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "navy" | "secondary" | "soft" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
}) {
  const variants = {
    primary:
      "bg-[#4F46E5] hover:bg-[#4338CA] text-white border border-transparent shadow-xs",
    navy: "bg-[#172554] hover:bg-[#1E3A8A] text-white border border-transparent shadow-xs",
    secondary:
      "bg-white hover:bg-[#F8FAFC] text-[#1E293B] border border-[#E2E8F0] shadow-2xs",
    soft: "bg-[#EEF2FF] hover:bg-[#E0E7FF] text-[#4F46E5] border border-[#4F46E5]/15",
    ghost:
      "bg-transparent hover:bg-[#F1F5F9] text-[#64748B] hover:text-[#172554]",
    danger:
      "bg-red-50 hover:bg-red-100 text-red-700 border border-red-200",
  };
  const sizes = {
    sm: "min-h-[36px] px-3 py-1.5 text-xs rounded-lg gap-1.5",
    md: "min-h-[42px] px-4 py-2 text-xs sm:text-sm rounded-xl gap-2",
    lg: "min-h-[46px] px-5 py-2.5 text-sm rounded-xl gap-2",
  };
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center font-semibold transition-all cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {loading && <RefreshCw size={14} className="animate-spin shrink-0" />}
      {children}
    </button>
  );
}

export function Card({
  className = "",
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={`bg-white rounded-2xl border border-[#E2E8F0] shadow-[0_1px_2px_rgba(15,23,42,0.03)] ${className}`}
    >
      {children}
    </div>
  );
}

export function Badge({
  tone = "indigo",
  className = "",
  children,
}: {
  tone?: "indigo" | "navy" | "neutral" | "success" | "warning" | "danger";
  className?: string;
  children: React.ReactNode;
}) {
  const tones = {
    indigo: "bg-[#EEF2FF] text-[#4F46E5] border-[#4F46E5]/20",
    navy: "bg-[#172554] text-white border-[#172554]",
    neutral: "bg-[#F8FAFC] text-[#64748B] border-[#E2E8F0]",
    success: "bg-emerald-50 text-emerald-700 border-emerald-200",
    warning: "bg-orange-50 text-orange-700 border-orange-200",
    danger: "bg-red-50 text-red-700 border-red-200",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function StatCard({
  label,
  value,
  sublabel,
  icon,
  accent = "indigo",
}: {
  label: string;
  value: React.ReactNode;
  sublabel?: string;
  icon?: React.ReactNode;
  accent?: "indigo" | "navy" | "success" | "warning" | "danger";
}) {
  const iconStyles = {
    indigo: "bg-[#EEF2FF] text-[#4F46E5]",
    navy: "bg-[#172554]/8 text-[#172554]",
    success: "bg-emerald-50 text-emerald-700",
    warning: "bg-orange-50 text-orange-600",
    danger: "bg-red-50 text-red-600",
  };
  return (
    <Card className="p-5 hover:border-[#CBD5E1] transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B]">
            {label}
          </div>
          <div className="text-2xl sm:text-3xl font-extrabold font-mono tabular-nums text-[#172554] mt-1.5 tracking-tight">
            {value}
          </div>
          {sublabel && (
            <div className="text-xs text-[#64748B] mt-1 truncate">{sublabel}</div>
          )}
        </div>
        {icon && (
          <div
            className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ${iconStyles[accent]}`}
          >
            {icon}
          </div>
        )}
      </div>
    </Card>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: React.ReactNode;
  title: string;
  description?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
      <div className="space-y-1.5 max-w-2xl">
        {eyebrow && (
          <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#EEF2FF] text-[#4F46E5] border border-[#4F46E5]/15 text-[11px] font-semibold">
            {eyebrow}
          </div>
        )}
        <h1 className="text-2xl sm:text-3xl font-extrabold text-[#172554] tracking-tight">
          {title}
        </h1>
        {description && (
          <p className="text-sm text-[#64748B] leading-relaxed">{description}</p>
        )}
      </div>
      {actions && (
        <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>
      )}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="py-12 px-6 text-center flex flex-col items-center justify-center space-y-3">
      <div className="w-12 h-12 rounded-2xl bg-[#EEF2FF] text-[#4F46E5] flex items-center justify-center">
        {icon}
      </div>
      <div className="space-y-1 max-w-sm">
        <h3 className="text-sm font-bold text-[#172554]">{title}</h3>
        <p className="text-xs text-[#64748B] leading-relaxed">{description}</p>
      </div>
      {action && <div className="pt-1">{action}</div>}
    </div>
  );
}

export function TableSkeleton({ rows = 5 }: { rows?: number }) {
  return (
    <div className="p-5 space-y-3" aria-busy="true" aria-label="Loading data">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-11 rounded-xl skeleton-shimmer w-full" />
      ))}
    </div>
  );
}

export function CardSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div
      className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
      aria-busy="true"
      aria-label="Loading content"
    >
      {Array.from({ length: count }).map((_, i) => (
        <Card key={i} className="p-5 space-y-3">
          <div className="h-4 w-24 rounded-md skeleton-shimmer" />
          <div className="h-6 w-3/4 rounded-md skeleton-shimmer" />
          <div className="h-10 w-full rounded-lg skeleton-shimmer" />
        </Card>
      ))}
    </div>
  );
}

export function AlertBanner({
  tone = "info",
  title,
  children,
  action,
  className = "",
}: {
  tone?: "info" | "success" | "warning" | "danger";
  title?: string;
  children: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}) {
  const styles = {
    info: "bg-[#EEF2FF]/70 border-[#4F46E5]/20 text-[#1E293B]",
    success: "bg-emerald-50 border-emerald-200 text-emerald-950",
    warning: "bg-orange-50 border-orange-200 text-orange-950",
    danger: "bg-red-50 border-red-200 text-red-950",
  };
  const icons = {
    info: <Info size={16} className="text-[#4F46E5] shrink-0 mt-0.5" />,
    success: <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />,
    warning: <AlertCircle size={16} className="text-orange-600 shrink-0 mt-0.5" />,
    danger: <AlertCircle size={16} className="text-red-600 shrink-0 mt-0.5" />,
  };
  return (
    <div
      className={`rounded-xl border p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${styles[tone]} ${className}`}
    >
      <div className="flex items-start gap-2.5 text-xs leading-relaxed min-w-0">
        {icons[tone]}
        <div className="min-w-0 space-y-0.5">
          {title && <div className="font-bold text-[#172554]">{title}</div>}
          <div>{children}</div>
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function InfoTooltip({
  label,
  content,
}: {
  label: string;
  content: string;
}) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex items-center">
      <button
        type="button"
        onClick={() => setOpen((p) => !p)}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onBlur={() => setOpen(false)}
        aria-label={label}
        className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#64748B] hover:text-[#4F46E5] cursor-pointer"
      >
        <span>{label}</span>
        <HelpCircle size={12} />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute left-0 bottom-full mb-1.5 z-40 w-60 p-2.5 rounded-xl bg-[#172554] text-white text-[11px] font-normal leading-relaxed shadow-lg"
        >
          {content}
        </span>
      )}
    </span>
  );
}

export function TrustBar({
  sources = [
    "State CET Cell CAP (2023–2026)",
    "JoSAA / CSAB (2023–2025)",
    "MoE NIRF 2025",
    "Maharashtra FRA & 2026–27 Seat Matrix",
  ],
  cutoffYear = "2023–2026 Official Archives",
  verifiedLabel = "*Est badges denote category-calibrated cutoffs",
  disclaimer = "Historical cutoff analytics and probability estimates are for admission guidance only and do not guarantee seat allotment.",
  className = "",
}: {
  sources?: string[];
  cutoffYear?: string;
  verifiedLabel?: string;
  disclaimer?: string;
  className?: string;
}) {
  return (
    <section
      aria-label="Data Verification and Counselling Disclaimer"
      className={`rounded-2xl bg-white border border-[#E2E8F0] px-4 py-3.5 sm:px-5 sm:py-4 text-[11px] sm:text-xs text-[#64748B] space-y-2 print:border-slate-300 ${className}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 font-bold text-[#172554]">
            <ShieldCheck size={14} className="text-[#4F46E5] shrink-0" />
            Verified Data Provenance
          </span>
          <span className="hidden sm:inline text-[#CBD5E1]">•</span>
          <span className="inline-flex items-center gap-1 font-mono text-[11px] text-[#4F46E5] bg-[#EEF2FF] px-2 py-0.5 rounded-md font-semibold">
            <Database size={11} />
            {cutoffYear}
          </span>
        </div>
        <span className="text-[11px] font-medium text-[#64748B]">
          {verifiedLabel}
        </span>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {sources.map((src) => (
          <span
            key={src}
            className="px-2 py-0.5 rounded-md bg-[#F8FAFC] border border-[#E2E8F0] text-[10px] sm:text-[11px] font-medium text-[#334155]"
          >
            {src}
          </span>
        ))}
      </div>
      <p className="text-[11px] leading-relaxed text-[#64748B] border-t border-[#F1F5F9] pt-2">
        <strong className="text-[#172554]">Disclaimer:</strong> {disclaimer}
      </p>
    </section>
  );
}
