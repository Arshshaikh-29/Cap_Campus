import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const baseUrl =
    process.env.NEXT_PUBLIC_SITE_URL || "https://cap-campus.vercel.app";
  const now = new Date();
  const routes = [
    { path: "", priority: 1.0 },
    { path: "/pro-command", priority: 0.96 },
    { path: "/ai-chat", priority: 0.95 },
    { path: "/all-india", priority: 0.95 },
    { path: "/branches", priority: 0.92 },
    { path: "/quota-optimizer", priority: 0.9 },
    { path: "/option-form", priority: 0.9 },
    { path: "/betterment", priority: 0.9 },
    { path: "/roi-finder", priority: 0.9 },
    { path: "/what-if", priority: 0.9 },
    { path: "/cap-guide", priority: 0.85 },
    { path: "/rank-calculator", priority: 0.85 },
    { path: "/explorer", priority: 0.85 },
    { path: "/map", priority: 0.9 },
    { path: "/compare", priority: 0.8 },
    { path: "/analytics", priority: 0.8 },
    { path: "/pricing", priority: 0.8 },
    { path: "/login", priority: 0.8 },
    { path: "/about", priority: 0.7 },
  ];

  return routes.map((r) => ({
    url: `${baseUrl}${r.path}`,
    lastModified: now,
    changeFrequency: "weekly",
    priority: r.priority,
  }));
}
