import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Engineering College Comparison — Side-by-Side Cutoffs, FRA Fees & Placements",
  description:
    "Compare Maharashtra MHT-CET engineering colleges side-by-side across CAP Round 1–3 cutoffs, approved FRA tuition fees, median CTC, autonomy status, and seat intake.",
  alternates: {
    canonical: "/compare",
  },
  openGraph: {
    title: "Engineering College Comparison Tool | CAP Compass",
    description:
      "Side-by-side comparison of official CAP closing percentiles, 4-year FRA fees, and placement benchmarks across 402 Maharashtra colleges.",
    url: "/compare",
    type: "website",
  },
};

export default function CompareLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
