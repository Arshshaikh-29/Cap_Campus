import type { Metadata } from "next";
import CollegeDetailClient from "./CollegeDetailClient";
import { COLLEGE_CODES } from "@/lib/collegeCodes";

export const dynamicParams = false;

export function generateStaticParams() {
  return COLLEGE_CODES.map((id) => ({ id }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  return {
    title: `DTE ${id} Engineering Cutoffs, Fees, Seat Matrix & CAP Rounds`,
    description: `Explore official MHT-CET CAP Round 1, Round 2 & Round 3 cutoffs, category-wise closing ranks, FRA tuition fees, and branch seat matrix for Maharashtra DTE Institute Code ${id}.`,
    alternates: {
      canonical: `/college/${id}`,
    },
    openGraph: {
      title: `DTE ${id} MHT-CET Cutoffs, FRA Fees & Branch Analytics | CAP Compass`,
      description: `Official State CET Cell CAP cutoff history, category closing percentiles, and FRA fee profile for DTE Institute Code ${id}.`,
      url: `/college/${id}`,
      type: "website",
    },
  };
}

export default async function CollegeDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <CollegeDetailClient id={id} />;
}
