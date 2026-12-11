import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Engineering ROI & Net Fee Calculator — MahaDBT Scholarships, TFWS & Payback Period",
  description:
    "Calculate net 4-year B.Tech tuition after FRA fee regulation, TFWS, EBC Rajarshi Shahu Maharaj scheme, OBC/SC/ST scholarships, and median placement ROI.",
  alternates: {
    canonical: "/roi-finder",
  },
  openGraph: {
    title: "B.Tech ROI & Net Scholarship Fee Calculator | CAP Compass",
    description:
      "Compare 4-year net engineering fees after MahaDBT/TFWS waivers against median CTC across Maharashtra colleges.",
    url: "/roi-finder",
    type: "website",
  },
};

export default function RoiFinderLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
