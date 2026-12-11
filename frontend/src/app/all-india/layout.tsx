import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "All-India JoSAA & CSAB College Predictor — IIT, NIT, IIIT & NIRF 2025 Cutoffs",
  description:
    "Predict IITs, NITs, IIITs, and GFTIs from your JEE Main or JEE Advanced CRL/Category rank using official JoSAA & CSAB closing ranks and MoE NIRF 2025 rankings.",
  alternates: {
    canonical: "/all-india",
  },
  openGraph: {
    title: "All-India JoSAA/CSAB Predictor (IIT, NIT, IIIT) | CAP Compass",
    description:
      "Official JoSAA Round 5 & CSAB closing ranks across 119 institutes, MoE NIRF 2025 Top-100 engineering profiles, and 28 State counselling portals.",
    url: "/all-india",
    type: "website",
  },
};

export default function AllIndiaLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
