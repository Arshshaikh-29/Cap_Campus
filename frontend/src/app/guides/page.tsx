import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, BookOpenCheck, ChevronRight, Compass, Globe, ShieldCheck } from "lucide-react";
import { SEO_GUIDES, SITE_BASE_URL } from "@/lib/seoGuides";
import { TrustBar } from "@/components/ui/Primitives";

export const metadata: Metadata = {
  title: "MHT-CET & Maharashtra CAP Engineering Cutoff Guides (2026–2027)",
  description:
    "Data-verified guides on MHT-CET College Predictor methodology, 2027 target marks, 95 percentile colleges in Pune & Mumbai, CAP Round 1–4 cutoffs, quota rules, and COEP vs VJTI vs SPIT vs PICT comparisons.",
  alternates: {
    canonical: "/guides",
  },
  openGraph: {
    title: "MHT-CET & Maharashtra Engineering Cutoff Guides | CAP Compass",
    description:
      "Official State CET Cell cutoff breakdowns, CAP Round 1–4 betterment strategies, percentile-to-college benchmarks, and top campus comparisons.",
    url: `${SITE_BASE_URL}/guides`,
    type: "website",
  },
};

export default function GuidesHubPage() {
  const jsonLd = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          {
            "@type": "ListItem",
            position: 1,
            name: "Home",
            item: SITE_BASE_URL,
          },
          {
            "@type": "ListItem",
            position: 2,
            name: "Admission & Cutoff Guides",
            item: `${SITE_BASE_URL}/guides`,
          },
        ],
      },
      {
        "@type": "CollectionPage",
        name: "CAP Compass Engineering Admission & Cutoff Guides",
        url: `${SITE_BASE_URL}/guides`,
        description:
          "Verified MHT-CET and Maharashtra CAP engineering cutoff analysis, round-wise strategies, and college comparisons.",
        hasPart: SEO_GUIDES.map((g) => ({
          "@type": "Article",
          headline: g.title,
          url: `${SITE_BASE_URL}/guides/${g.slug}`,
        })),
      },
    ],
  };

  return (
    <div className="flex-1 bg-[#F8FAFC] py-8 sm:py-10 px-4 sm:px-6">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <div className="max-w-6xl mx-auto space-y-8">
        {/* Breadcrumb Navigation */}
        <nav aria-label="Breadcrumb" className="text-xs text-[#64748B] flex items-center gap-1.5">
          <Link href="/" className="hover:text-[#4F46E5] font-medium">
            Home
          </Link>
          <ChevronRight size={13} className="text-[#CBD5E1]" />
          <span className="font-semibold text-[#172554]">Cutoff &amp; Predictor Guides</span>
        </nav>

        {/* Semantic Header */}
        <header className="bg-white rounded-2xl border border-[#E2E8F0] p-6 sm:p-8 shadow-2xs space-y-4">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#EEF2FF] text-[#4F46E5] text-xs font-semibold">
            <ShieldCheck size={14} />
            <span>Verified on 198,336 State CET Cell &amp; 67,442 JoSAA Records</span>
          </div>
          <h1 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold tracking-tight text-[#172554]">
            Engineering Admission, CAP Round &amp; Cutoff Guides
          </h1>
          <p className="text-sm sm:text-base text-[#475569] max-w-3xl leading-relaxed">
            In-depth, data-verified reference guides covering Maharashtra MHT-CET CAP Rounds 1–4,
            category &amp; TFWS fee-waiver rules, score-to-college benchmarks, and head-to-head
            autonomous campus comparisons.
          </p>
          <div className="flex flex-wrap gap-3 pt-1">
            <Link
              href="/?start=1"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-semibold transition-colors"
            >
              <Compass size={15} /> Open MHT-CET College Predictor <ArrowRight size={14} />
            </Link>
            <Link
              href="/cap-guide"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#F8FAFC] hover:bg-[#EEF2FF] border border-[#E2E8F0] text-[#172554] text-xs sm:text-sm font-semibold transition-colors"
            >
              <BookOpenCheck size={15} className="text-[#4F46E5]" /> Document Checklist &amp; CAP Steps
            </Link>
          </div>
        </header>

        {/* 8 Non-Thin Authority Guides Grid */}
        <section aria-label="All Admission Guides" className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {SEO_GUIDES.map((g) => (
            <Link
              key={g.slug}
              href={`/guides/${g.slug}`}
              className="group bg-white rounded-2xl border border-[#E2E8F0] hover:border-[#4F46E5]/45 p-5 sm:p-6 shadow-2xs transition-all flex flex-col justify-between gap-4"
            >
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-mono font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5]">
                    {g.categoryBadge}
                  </span>
                  <span className="text-[11px] text-[#64748B] truncate">{g.updatedLabel}</span>
                </div>
                <h2 className="text-base sm:text-lg font-extrabold text-[#172554] group-hover:text-[#4F46E5] transition-colors leading-snug">
                  {g.title}
                </h2>
                <p className="text-xs sm:text-sm text-[#475569] leading-relaxed">
                  {g.heroSummary}
                </p>
              </div>
              <div className="pt-3 border-t border-[#F1F5F9] flex items-center justify-between text-xs font-bold text-[#4F46E5]">
                <span>Read Verified Guide &amp; Cutoff Table</span>
                <ArrowRight size={14} className="group-hover:translate-x-0.5 transition-transform" />
              </div>
            </Link>
          ))}
        </section>

        {/* Cross-Board JoSAA Callout */}
        <section className="bg-[#172554] text-white rounded-2xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <h2 className="text-base sm:text-lg font-bold">
              Also Appearing for JEE Main or JEE Advanced?
            </h2>
            <p className="text-xs sm:text-sm text-slate-300">
              Explore 130 IITs, NITs, IIITs &amp; GFTIs, MoE NIRF 2025 Top-100 rankings, and 28 State counselling portals.
            </p>
          </div>
          <Link
            href="/all-india"
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-semibold shrink-0 transition-colors"
          >
            <Globe size={15} /> All-India JoSAA Hub
          </Link>
        </section>

        <TrustBar
          sources={[
            "State CET Cell Maharashtra CAP Archives (2023–2026)",
            "A.Y. 2026–27 Official Seat Matrix & ACAP Vacancy PDF",
            "MoE NIRF 2025 & Maharashtra FRA Filings",
          ]}
          cutoffYear="Public Admission Research Library"
        />
      </div>
    </div>
  );
}
