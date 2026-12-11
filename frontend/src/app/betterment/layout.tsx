import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "CAP Betterment Radar — Freeze vs Float Decision & Round 1 to Round 3 Drop Analyzer",
  description:
    "Evaluate whether to Freeze or select Betterment after MHT-CET CAP Round 1 using historical Round 1-to-Round 3 cutoff relaxation across 402 Maharashtra colleges.",
  alternates: {
    canonical: "/betterment",
  },
  openGraph: {
    title: "CAP Betterment Radar — Freeze vs Float Upgrade Probabilities | CAP Compass",
    description:
      "Data-backed Round 1 to Round 3 cutoff drop analysis to guide your CAP Freeze vs Betterment decision.",
    url: "/betterment",
    type: "website",
  },
};

export default function BettermentLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
