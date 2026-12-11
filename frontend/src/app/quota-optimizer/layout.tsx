import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MHT-CET Quota Unlocker — Home University, TFWS, EWS, Ladies & Minority Seat Finder",
  description:
    "Compare every eligible Maharashtra CAP seat bucket (GOPENS, LOPENS, TFWS, EWS, Home vs Other University, Linguistic & Religious Minority) for your MHT-CET percentile.",
  alternates: {
    canonical: "/quota-optimizer",
  },
  openGraph: {
    title: "MHT-CET Quota Unlocker — TFWS, HU/OHU, Ladies & Minority Quotas | CAP Compass",
    description:
      "Discover higher-tier Maharashtra engineering branches unlocked by TFWS, Home University, Ladies, or Minority quotas.",
    url: "/quota-optimizer",
    type: "website",
  },
};

export default function QuotaOptimizerLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
