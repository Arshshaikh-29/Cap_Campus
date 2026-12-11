import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MHT-CET CAP Counselling Process Guide (2026–27): Documents, Freeze/Float & Quotas",
  description:
    "Step-by-step Maharashtra MHT-CET CAP counselling handbook covering FC verification, CAP Round 1–3 Freeze vs Betterment rules, Home University, TFWS, EWS, and category certificates.",
  alternates: {
    canonical: "/cap-guide",
  },
  openGraph: {
    title: "MHT-CET CAP Counselling Handbook (2026–27) | CAP Compass",
    description:
      "Complete guide to State CET Cell registration, document scrutiny, Freeze vs Betterment, TFWS, and option-form locking.",
    url: "/cap-guide",
    type: "article",
  },
};

export default function CapGuideLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
