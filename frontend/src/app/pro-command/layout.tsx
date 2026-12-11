import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Pro Strategy Lab — CAP Round 1–4 Trajectory Simulator, Choice Audit & Seat Matrix",
  description:
    "Simulate MHT-CET CAP Round 1 to Round 4 cutoff shifts, audit your 300-choice preference list for ordering errors, and inspect live institutional/ACAP seat matrices.",
  alternates: {
    canonical: "/pro-command",
  },
  openGraph: {
    title: "Pro Strategy Lab — CAP Round Simulator & Choice List Audit | CAP Compass",
    description:
      "Multi-round CAP trajectory modeling, preference-order risk auditing, and institutional/spot vacancy intelligence.",
    url: "/pro-command",
    type: "website",
  },
};

export default function ProCommandLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
