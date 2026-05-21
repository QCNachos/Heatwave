"use client";

import { PrivyProvider } from "@privy-io/react-auth";
import type { ReactNode } from "react";
import { getPrivyAppId } from "@/lib/privy/config";

type Props = {
  children: ReactNode;
};

export function PrivyAppProvider({ children }: Props) {
  const appId = getPrivyAppId();

  if (!appId) {
    return <>{children}</>;
  }

  return (
    <PrivyProvider
      appId={appId}
      config={{
        loginMethods: ["email", "google", "twitter", "discord"],
        appearance: {
          theme: "light",
          accentColor: "#6366f1",
        },
        embeddedWallets: {
          solana: {
            createOnLogin: "users-without-wallets",
          },
        },
      }}
    >
      {children}
    </PrivyProvider>
  );
}
