import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Maharashtra Engineering College Directory — 402 DTE Institutes, Fees & Cutoffs",
  description:
    "Search and filter 402 AICTE/DTE-approved engineering colleges in Maharashtra by city, university, autonomy status, FRA tuition fees, and CAP closing percentiles.",
  alternates: {
    canonical: "/explorer",
  },
  openGraph: {
    title: "Maharashtra Engineering College Explorer (402 Institutes) | CAP Compass",
    description:
      "Filter 402 DTE Maharashtra engineering colleges by region, university, FRA fees, NAAC grade, and official CAP cutoffs.",
    url: "/explorer",
    type: "website",
  },
};

export default function ExplorerLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
