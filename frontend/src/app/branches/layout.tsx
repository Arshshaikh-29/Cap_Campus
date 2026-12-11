import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Engineering Branches & 4-Year B.Tech Syllabus Explorer — CSE, AI&DS, ECE & Core",
  description:
    "Compare Computer Engineering, IT, AI & Data Science, ENTC, Mechanical, Electrical, Civil, and Chemical B.Tech curricula, career tracks, and Maharashtra seat availability.",
  alternates: {
    canonical: "/branches",
  },
  openGraph: {
    title: "Engineering Branches & B.Tech Curriculum Guide | CAP Compass",
    description:
      "Explore semester subjects, industry roles, and Maharashtra CAP college distribution across core and emerging B.Tech branches.",
    url: "/branches",
    type: "website",
  },
};

export default function BranchesLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
