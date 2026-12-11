import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MHT-CET Cutoff Analytics — Multi-Year CAP Trends, Branch Inflation & Competition",
  description:
    "Analyze 2023–2026 Maharashtra CAP cutoff inflation, branch popularity shifts across CS/AI/ENTC/Core, and category competition curves.",
  alternates: {
    canonical: "/analytics",
  },
  openGraph: {
    title: "MHT-CET Multi-Year Cutoff Analytics (2023–2026) | CAP Compass",
    description:
      "Historical cutoff trends and branch demand analytics across 198,336+ official Maharashtra CAP records.",
    url: "/analytics",
    type: "website",
  },
};

export default function AnalyticsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
