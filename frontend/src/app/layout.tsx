import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Mandi: purchasing manager for small food businesses",
  description:
    "Mandi reads supplier bills, converts peti and bori into ₹/kg, flags price creep, and drafts WhatsApp counter-offers.",
  icons: {
    icon: "/mandi-logo.jpg",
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
      data-type="software"
      data-radius="soft"
      data-ground="sand"
      data-buttons="tonal"
      data-motion=""
      suppressHydrationWarning
    >
      <body>{children}</body>
    </html>
  );
}
