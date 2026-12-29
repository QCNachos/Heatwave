import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import { AttentionProvider } from "@/lib/attention";
import { Chrome } from "@/components/Chrome";
import "./globals.css";

export const metadata: Metadata = {
  title: {default: "Heatwave — Creator markets", template: "%s · Heatwave"},
  description: "Check the Heatwave Creator Index, compare Twitch audiences and explore individual YouTube video counts.",
};

export default function RootLayout({children}: {children: React.ReactNode}) {
  return <html lang="en" className={GeistSans.variable + " " + GeistMono.variable}>
    <body><AttentionProvider><Chrome>{children}</Chrome></AttentionProvider></body>
  </html>;
}
