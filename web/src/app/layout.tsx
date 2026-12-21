import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MANDI — AI Purchasing Manager for Indian F&B",
  description:
    "2-Minute Invoice Audit, SKU Normalization, and 1-Tap WhatsApp Negotiation Copilot for cafés, bakeries, and restaurants.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased min-h-screen bg-slate-50 text-slate-900">
        {children}
      </body>
    </html>
  );
}
