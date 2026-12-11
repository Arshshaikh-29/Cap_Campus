import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Plans & Pricing — Free, Pro Strategy (₹199) & Personal Counselling (₹499)",
  description:
    "Compare CAP Compass Free, Pro (₹199), and 1-on-1 Counselling (₹499) plans for MHT-CET Maharashtra CAP and All-India JoSAA admission tools.",
  alternates: {
    canonical: "/pricing",
  },
  openGraph: {
    title: "CAP Compass Pricing — Free, Pro (₹199) & Counselling (₹499)",
    description:
      "Transparent one-time season pricing for MHT-CET & JoSAA option-form strategy, AI counselling, and 1-on-1 choice-filling review.",
    url: "/pricing",
    type: "website",
  },
};

export default function PricingLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
