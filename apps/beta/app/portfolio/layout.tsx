import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Practice portfolio",
  robots: { index: false },
};

export default function PortfolioLayout({ children }: { children: React.ReactNode }) {
  return children;
}
