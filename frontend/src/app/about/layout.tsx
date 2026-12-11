import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "About CAP Compass — Data Sources, Prediction Methodology & Trust Standards",
  description:
    "Learn how CAP Compass verifies 198,336+ Maharashtra State CET Cell CAP cutoffs, JoSAA/CSAB closing ranks, FRA tuition fees, and MoE NIRF 2025 benchmarks.",
  alternates: {
    canonical: "/about",
  },
  openGraph: {
    title: "About CAP Compass — Official Cutoff Data & Methodology",
    description:
      "Verified MHT-CET CAP, JoSAA/CSAB, FRA fee, and NIRF 2025 data provenance built for transparent engineering counselling.",
    url: "/about",
    type: "website",
  },
};

export default function AboutLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
