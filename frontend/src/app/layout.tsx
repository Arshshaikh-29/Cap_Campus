import type { Metadata, Viewport } from "next";
import { Plus_Jakarta_Sans, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import NavigationShell from "@/components/NavigationShell";
import ToastProvider from "@/components/ui/ToastProvider";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#172554",
};

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL || "https://cap-campus.vercel.app";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default:
      "CAP Compass | MHT-CET & JoSAA Engineering College Predictor (2026–27)",
    template: "%s | CAP Compass",
  },
  description:
    "Predict MHT-CET Maharashtra CAP Round 1–3 colleges and All-India JoSAA/CSAB (IITs, NITs, IIITs, GFTIs) using 198,336+ official State CET Cell cutoffs, FRA fees, and MoE NIRF 2025 rankings.",
  alternates: {
    canonical: "/",
  },
  authors: [{ name: "Arsh Shaikh" }],
  creator: "Arsh Shaikh",
  publisher: "CAP Compass",
  applicationName: "CAP Compass",
  icons: {
    icon: [
      { url: "/brand/logo-icon.svg", type: "image/svg+xml" },
      { url: "/favicon.ico", sizes: "any" },
    ],
    apple: [{ url: "/brand/app-icon-192.png", sizes: "192x192" }],
  },
  keywords: [
    "MHT-CET college predictor",
    "MHT CET college predictor 2027",
    "Maharashtra engineering college cutoffs",
    "CAP Round 1 cutoffs",
    "CAP Round 2 cutoffs",
    "CAP Round 3 cutoffs",
    "JoSAA college predictor",
    "JEE Main college predictor",
    "IIT NIT IIIT cutoffs",
    "NIRF 2025 engineering rankings",
    "CAP Compass",
    "Arsh Shaikh",
  ],
  openGraph: {
    title:
      "CAP Compass — Smarter MHT-CET & JoSAA Engineering Admission Companion",
    description:
      "Official Maharashtra State CET Cell CAP Round 1–4 cutoffs (402 colleges, 198,336+ records), JoSAA/CSAB IIT-NIT-IIIT predictor, FRA fees & option-form builder.",
    url: SITE_URL,
    siteName: "CAP Compass",
    locale: "en_IN",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title:
      "CAP Compass | MHT-CET & JoSAA Engineering College Predictor (2026–27)",
    description:
      "Explore 198,336+ official MHT-CET CAP & JoSAA cutoffs, FRA fees, category quotas, and Safe/Target/Reach admission bands.",
  },
};

const globalJsonLd = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": `${SITE_URL}/#organization`,
      name: "CAP Compass",
      url: SITE_URL,
      logo: `${SITE_URL}/brand/logo-icon.svg`,
      founder: {
        "@type": "Person",
        name: "Arsh Shaikh",
      },
      description:
        "Engineering admission guidance platform for MHT-CET Maharashtra CAP counselling and All-India JoSAA/CSAB admissions.",
    },
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      url: SITE_URL,
      name: "CAP Compass",
      publisher: { "@id": `${SITE_URL}/#organization` },
      inLanguage: "en-IN",
    },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${plusJakarta.variable} ${jetbrainsMono.variable}`}
    >
      <body
        className={`${plusJakarta.className} bg-[#F8FAFC] text-[#1E293B] min-h-screen antialiased selection:bg-[#4F46E5]/15 selection:text-[#172554]`}
      >
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(globalJsonLd) }}
        />
        <NavigationShell>{children}</NavigationShell>
        <ToastProvider />
      </body>
    </html>
  );
}
