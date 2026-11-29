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

export const metadata: Metadata = {
  title: "CAP Compass | All-India JoSAA, NIRF & State Engineering Admission Platform",
  description:
    "Predict IITs, NITs, IIITs, GFTIs, and 400+ State engineering colleges across India using official JoSAA/CSAB 2023–2025 cutoffs, MoE NIRF 2025 rankings, 28 State portals, and MHT-CET CAP data. Built by Arsh Shaikh.",
  authors: [{ name: "Arsh Shaikh" }],
  creator: "Arsh Shaikh",
  publisher: "Arsh Shaikh",
  applicationName: "CAP Compass",
  icons: {
    icon: [
      { url: "/brand/logo-icon.svg", type: "image/svg+xml" },
      { url: "/favicon.ico", sizes: "any" },
    ],
    apple: [{ url: "/brand/app-icon-192.png", sizes: "192x192" }],
  },
  keywords: [
    "JoSAA college predictor",
    "JEE Main college predictor",
    "IIT NIT IIIT cutoffs",
    "NIRF 2025 engineering rankings",
    "MHT-CET college predictor",
    "All India engineering counselling",
    "CAP Compass",
    "Arsh Shaikh",
  ],
  openGraph: {
    title: "CAP Compass — All-India JoSAA, NIRF & State Admission Intelligence",
    description:
      "Official JoSAA/CSAB (IIT, NIT, IIIT), MoE NIRF 2025 Top-100, 28 State Counselling Portals & MHT-CET CAP Predictor.",
    siteName: "CAP Compass",
    type: "website",
  },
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
        <NavigationShell>{children}</NavigationShell>
        <ToastProvider />
      </body>
    </html>
  );
}
