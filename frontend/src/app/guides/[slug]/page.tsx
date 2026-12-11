import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight, BookOpen, CheckCircle2, ChevronRight, Compass, ShieldCheck } from "lucide-react";
import { SEO_GUIDES, SITE_BASE_URL, getSEOGuideBySlug } from "@/lib/seoGuides";
import { TrustBar } from "@/components/ui/Primitives";

export const dynamicParams = false;

export function generateStaticParams() {
  return SEO_GUIDES.map((g) => ({ slug: g.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const guide = getSEOGuideBySlug(slug);
  if (!guide) {
    return { title: "Guide Not Found" };
  }
  const canonicalUrl = `${SITE_BASE_URL}/guides/${guide.slug}`;
  return {
    title: guide.title,
    description: guide.metaDescription,
    keywords: guide.keywords,
    alternates: {
      canonical: `/guides/${guide.slug}`,
    },
    openGraph: {
      title: `${guide.title} | CAP Compass`,
      description: guide.metaDescription,
      url: canonicalUrl,
      siteName: "CAP Compass",
      type: "article",
    },
    twitter: {
      card: "summary_large_image",
      title: guide.title,
      description: guide.metaDescription,
    },
  };
}

export default async function SEOGuideDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const guide = getSEOGuideBySlug(slug);
  if (!guide) {
    notFound();
  }

  const relatedGuides = SEO_GUIDES.filter((g) => g.slug !== guide.slug).slice(0, 4);
  const pageUrl = `${SITE_BASE_URL}/guides/${guide.slug}`;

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
            name: "Cutoff & Predictor Guides",
            item: `${SITE_BASE_URL}/guides`,
          },
          {
            "@type": "ListItem",
            position: 3,
            name: guide.shortTitle,
            item: pageUrl,
          },
        ],
      },
      {
        "@type": "Article",
        headline: guide.title,
        description: guide.metaDescription,
        author: {
          "@type": "Person",
          name: "Arsh Shaikh",
        },
        publisher: {
          "@type": "Organization",
          name: "CAP Compass",
          url: SITE_BASE_URL,
        },
        mainEntityOfPage: pageUrl,
      },
      {
        "@type": "FAQPage",
        mainEntity: guide.faqs.map((f) => ({
          "@type": "Question",
          name: f.question,
          acceptedAnswer: {
            "@type": "Answer",
            text: f.answer,
          },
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

      <article className="max-w-4xl mx-auto space-y-7">
        {/* Semantic Breadcrumbs */}
        <nav
          aria-label="Breadcrumb"
          className="text-xs text-[#64748B] flex flex-wrap items-center gap-1.5"
        >
          <Link href="/" className="hover:text-[#4F46E5] font-medium">
            Home
          </Link>
          <ChevronRight size={13} className="text-[#CBD5E1]" />
          <Link href="/guides" className="hover:text-[#4F46E5] font-medium">
            Cutoff Guides
          </Link>
          <ChevronRight size={13} className="text-[#CBD5E1]" />
          <span className="font-semibold text-[#172554]">{guide.shortTitle}</span>
        </nav>

        {/* Hero Article Header */}
        <header className="bg-white rounded-2xl border border-[#E2E8F0] p-6 sm:p-8 shadow-2xs space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-0.5 rounded-md bg-[#EEF2FF] text-[#4F46E5] font-mono text-[11px] font-bold uppercase tracking-wider">
              {guide.categoryBadge}
            </span>
            <span className="inline-flex items-center gap-1 text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 rounded-full font-semibold">
              <ShieldCheck size={12} /> {guide.updatedLabel}
            </span>
          </div>

          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-[#172554] leading-tight">
            {guide.title}
          </h1>

          <p className="text-sm sm:text-base text-[#475569] leading-relaxed">
            {guide.heroSummary}
          </p>

          <div className="pt-2 flex flex-wrap items-center gap-3">
            <Link
              href={guide.ctaHref}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-semibold transition-colors shadow-2xs"
            >
              <Compass size={15} /> {guide.ctaLabel} <ArrowRight size={14} />
            </Link>
            <Link
              href="/cap-guide"
              className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-[#F8FAFC] hover:bg-[#EEF2FF] border border-[#E2E8F0] text-xs sm:text-sm font-semibold text-[#172554] transition-colors"
            >
              <BookOpen size={14} className="text-[#4F46E5]" /> CAP Document Checklist
            </Link>
          </div>
        </header>

        {/* Body Sections & Verified Cutoff Tables */}
        {guide.sections.map((sec) => (
          <section
            key={sec.heading}
            className="bg-white rounded-2xl border border-[#E2E8F0] p-6 sm:p-7 shadow-2xs space-y-4"
          >
            <h2 className="text-lg sm:text-xl font-extrabold text-[#172554] tracking-tight">
              {sec.heading}
            </h2>

            {sec.paragraphs.map((p, idx) => (
              <p key={idx} className="text-sm text-[#334155] leading-relaxed">
                {p}
              </p>
            ))}

            {sec.bullets && sec.bullets.length > 0 && (
              <ul className="space-y-2.5 pt-1">
                {sec.bullets.map((b, bIdx) => (
                  <li key={bIdx} className="flex items-start gap-2.5 text-sm text-[#334155]">
                    <CheckCircle2 size={16} className="text-[#4F46E5] shrink-0 mt-0.5" />
                    <span className="leading-relaxed">{b}</span>
                  </li>
                ))}
              </ul>
            )}

            {sec.table && (
              <div className="pt-2 space-y-2">
                <div className="overflow-x-auto rounded-xl border border-[#E2E8F0]">
                  <table className="w-full text-left border-collapse tabular-nums">
                    <caption className="sr-only">{sec.table.caption}</caption>
                    <thead>
                      <tr className="bg-[#F8FAFC] border-b border-[#E2E8F0]">
                        {sec.table.headers.map((h) => (
                          <th
                            key={h}
                            scope="col"
                            className="px-3.5 py-2.5 text-[11px] font-bold uppercase tracking-wider text-[#475569] whitespace-nowrap"
                          >
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#F1F5F9] text-xs sm:text-[13px]">
                      {sec.table.rows.map((row, rIdx) => (
                        <tr
                          key={rIdx}
                          className={
                            rIdx % 2 === 1
                              ? "bg-[#F8FAFC]/60 hover:bg-[#EEF2FF]/35"
                              : "bg-white hover:bg-[#EEF2FF]/35"
                          }
                        >
                          {row.map((cell, cIdx) => (
                            <td
                              key={cIdx}
                              className={`px-3.5 py-2.5 whitespace-nowrap ${
                                cIdx === 0
                                  ? "font-bold text-[#172554]"
                                  : "text-[#334155]"
                              }`}
                            >
                              {cell}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <p className="text-[11px] text-[#64748B] leading-relaxed">
                  {sec.table.sourceNote}
                </p>
              </div>
            )}
          </section>
        ))}

        {/* Structured FAQ Section */}
        <section className="bg-white rounded-2xl border border-[#E2E8F0] p-6 sm:p-7 shadow-2xs space-y-4">
          <h2 className="text-lg sm:text-xl font-extrabold text-[#172554]">
            Frequently Asked Questions
          </h2>
          <div className="divide-y divide-[#F1F5F9]">
            {guide.faqs.map((f) => (
              <div key={f.question} className="py-3.5 first:pt-1 last:pb-0 space-y-1.5">
                <h3 className="text-sm font-bold text-[#172554]">{f.question}</h3>
                <p className="text-xs sm:text-sm text-[#475569] leading-relaxed">{f.answer}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Conversion Banner */}
        <section className="bg-[#172554] text-white rounded-2xl p-6 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <h2 className="text-base sm:text-lg font-bold">
              Check Your Personalized Reachable Colleges Now
            </h2>
            <p className="text-xs sm:text-sm text-slate-300">
              Run live category-calibrated predictions across all 400 Maharashtra CAP &amp; 130 JoSAA institutes.
            </p>
          </div>
          <Link
            href={guide.ctaHref}
            className="inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl bg-[#4F46E5] hover:bg-[#4338CA] text-white text-xs sm:text-sm font-semibold shrink-0 transition-colors"
          >
            {guide.ctaLabel} <ArrowRight size={14} />
          </Link>
        </section>

        {/* Internal Cross-Linking to Related Guides */}
        <nav aria-label="Related admission guides" className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-[#475569]">
              Related Cutoff &amp; Counselling Guides
            </h2>
            <Link href="/guides" className="text-xs font-semibold text-[#4F46E5] hover:underline">
              View All 8 Guides &rarr;
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {relatedGuides.map((rg) => (
              <Link
                key={rg.slug}
                href={`/guides/${rg.slug}`}
                className="p-4 rounded-2xl bg-white border border-[#E2E8F0] hover:border-[#4F46E5]/40 transition-colors space-y-1"
              >
                <div className="text-[10.5px] font-mono font-bold uppercase text-[#4F46E5]">
                  {rg.categoryBadge}
                </div>
                <div className="text-xs sm:text-sm font-bold text-[#172554] line-clamp-2">
                  {rg.title}
                </div>
              </Link>
            ))}
          </div>
        </nav>

        <TrustBar
          sources={[
            "State CET Cell CAP Cutoffs (2023–2026)",
            "MoE NIRF 2025 & Maharashtra FRA Fee Filings",
            "A.Y. 2026–27 Official Seat Matrix",
          ]}
          cutoffYear="Historical Guidance — Not a Guaranteed Allotment"
        />
      </article>
    </div>
  );
}
