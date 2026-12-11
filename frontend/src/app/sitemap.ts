import type { MetadataRoute } from "next";
import { SEO_GUIDES } from "@/lib/seoGuides";

export default function sitemap(): MetadataRoute.Sitemap {
  const baseUrl =
    process.env.NEXT_PUBLIC_SITE_URL || "https://cap-campus.vercel.app";
  const now = new Date();

  const coreRoutes: Array<{
    path: string;
    priority: number;
    changeFrequency: "daily" | "weekly" | "monthly";
  }> = [
    { path: "", priority: 1.0, changeFrequency: "weekly" },
    { path: "/guides", priority: 0.96, changeFrequency: "weekly" },
    ...SEO_GUIDES.map((guide) => ({
      path: `/guides/${guide.slug}`,
      priority: 0.94,
      changeFrequency: "weekly" as const,
    })),
    { path: "/cap-guide", priority: 0.9, changeFrequency: "weekly" },
    { path: "/all-india", priority: 0.9, changeFrequency: "weekly" },
    { path: "/compare", priority: 0.88, changeFrequency: "weekly" },
    { path: "/explorer", priority: 0.88, changeFrequency: "weekly" },
    { path: "/branches", priority: 0.86, changeFrequency: "monthly" },
    { path: "/rank-calculator", priority: 0.86, changeFrequency: "monthly" },
    { path: "/option-form", priority: 0.85, changeFrequency: "weekly" },
    { path: "/quota-optimizer", priority: 0.84, changeFrequency: "weekly" },
    { path: "/betterment", priority: 0.84, changeFrequency: "weekly" },
    { path: "/roi-finder", priority: 0.84, changeFrequency: "weekly" },
    { path: "/what-if", priority: 0.82, changeFrequency: "weekly" },
    { path: "/map", priority: 0.82, changeFrequency: "monthly" },
    { path: "/analytics", priority: 0.82, changeFrequency: "weekly" },
    { path: "/pro-command", priority: 0.85, changeFrequency: "weekly" },
    { path: "/pricing", priority: 0.82, changeFrequency: "monthly" },
    { path: "/about", priority: 0.72, changeFrequency: "monthly" },
  ];

  return coreRoutes.map((r) => ({
    url: `${baseUrl}${r.path}`,
    lastModified: now,
    changeFrequency: r.changeFrequency,
    priority: r.priority,
  }));
}
