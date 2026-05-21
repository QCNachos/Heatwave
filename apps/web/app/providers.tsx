"use client";

import { ThemeProvider } from "next-themes";
import { PrivyAppProvider } from "@/components/PrivyAppProvider";

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ThemeProvider attribute="class" defaultTheme="light" enableSystem storageKey="heatwave-theme">
      <PrivyAppProvider>{children}</PrivyAppProvider>
    </ThemeProvider>
  );
}
