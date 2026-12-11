import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "MHT-CET CAP Option Form Builder — Auto-Ordered Reach, Target & Safe Choice Codes",
  description:
    "Build and export an official-order MHT-CET CAP 300-choice option form with 9-digit DTE choice codes, TFWS pairs, and strict top-down Safe/Target/Reach sequencing.",
  alternates: {
    canonical: "/option-form",
  },
  openGraph: {
    title: "MHT-CET CAP Option Form Builder | CAP Compass",
    description:
      "Generate a top-down ordered CAP preference list with official 9-digit DTE choice codes and Safe safety-net verification.",
    url: "/option-form",
    type: "website",
  },
};

export default function OptionFormLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
