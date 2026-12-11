import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Maharashtra Engineering College Map — Geospatial Campus & Cutoff Explorer",
  description:
    "Explore Maharashtra DTE engineering campuses on an interactive regional map across Mumbai, Pune, Nagpur, Nashik, Chhatrapati Sambhajinagar, and Kolhapur.",
  alternates: {
    canonical: "/map",
  },
  openGraph: {
    title: "Interactive Maharashtra Engineering College Map | CAP Compass",
    description:
      "Locate engineering colleges across Maharashtra regions with instant access to CAP cutoffs and FRA fees.",
    url: "/map",
    type: "website",
  },
};

export default function MapLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
