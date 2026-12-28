import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import { AttentionProvider } from "@/lib/attention";
import { Chrome } from "@/components/Chrome";
import "./globals.css";

export const metadata: Metadata = {
  title: {default: "Heatwave — Creator markets", template: "%s · Heatwave"},
  description: "Track the creators drawing attention. Compare social activity, explore daily Wikipedia views and practice trading with 10,000 virtual credits.",
};

export default function RootLayout({children}: {children: React.ReactNode}) {
  return <html lang="en" className={GeistSans.variable + " " + GeistMono.variable}>
    <body><AttentionProvider><Chrome>{children}</Chrome></AttentionProvider></body>
  </html>;
}
