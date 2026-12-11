import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MHT-CET Percentile to State Merit Rank Calculator (2023–2026 Calibrated Scale)",
  description:
    "Convert MHT-CET PCM percentile to Maharashtra State General Merit Rank (and rank back to percentile) using official CAP counselling rank-density tables.",
  alternates: {
    canonical: "/rank-calculator",
  },
  openGraph: {
    title: "MHT-CET Percentile ↔ State Merit Rank Calculator | CAP Compass",
    description:
      "Accurate empirical MHT-CET percentile-to-rank conversion calibrated on official State CET Cell CAP merit distributions.",
    url: "/rank-calculator",
    type: "website",
  },
};

export default function RankCalculatorLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
