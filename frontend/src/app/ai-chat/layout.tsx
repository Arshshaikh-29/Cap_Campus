import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "AI Admission Counsellor Workspace",
  description: "Private AI counselling workspace grounded in official MHT-CET CAP and JoSAA cutoff records.",
  robots: {
    index: false,
    follow: false,
    nocache: true,
  },
};

export default function AIChatLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
