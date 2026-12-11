import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MHT-CET What-If Percentile Simulator — Margin Sensitivity & Next-Tier Targets",
  description:
    "Simulate +0.5 to +2.0 MHT-CET percentile improvements or category/TFWS changes to inspect newly unlocked Maharashtra engineering colleges and branches.",
  alternates: {
    canonical: "/what-if",
  },
  openGraph: {
    title: "MHT-CET What-If Percentile & Quota Simulator | CAP Compass",
    description:
      "Test sensitivity across small percentile shifts and category quotas on official Maharashtra CAP cutoffs.",
    url: "/what-if",
    type: "website",
  },
};

export default function WhatIfLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
