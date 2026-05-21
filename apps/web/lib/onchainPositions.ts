import { Program, type Idl } from "@coral-xyz/anchor";
import { Connection } from "@solana/web3.js";
import idl from "@/lib/idl/heatwave.json";
import type { OnchainAddresses, WalletAdapterLike } from "@/lib/onchainPerp";

export type OnchainPositionRow = {
  pubkey: string;
  side: "long" | "short";
  marginUsdc: number;
  leverage: number;
  entryPriceUsd: number;
  status: string;
};

const COMMITMENT = "confirmed";

export async function fetchOpenOnchainPositions(
  wallet: WalletAdapterLike,
  addresses: OnchainAddresses
): Promise<OnchainPositionRow[]> {
  if (!wallet.publicKey) return [];

  const connection = new Connection(addresses.rpcUrl, COMMITMENT);
  const provider = {
    connection,
    publicKey: wallet.publicKey,
  } as never;
  const program = new Program(idl as Idl, provider);

  type PositionAccount = {
    side: Record<string, unknown>;
    status: Record<string, unknown>;
    margin: { toNumber?: () => number } | number | bigint;
    leverageBps: number;
    entryPriceMicroUsd: { toNumber?: () => number } | number | bigint;
  };

  const positionNamespace = (program.account as unknown as Record<string, { all: (f: unknown[]) => Promise<{ publicKey: { toBase58: () => string }; account: PositionAccount }[]> }>).positionState;
  const accounts = await positionNamespace.all([
    {
      memcmp: {
        offset: 8,
        bytes: wallet.publicKey.toBase58(),
      },
    },
  ]);

  const open: OnchainPositionRow[] = [];
  for (const { publicKey, account } of accounts) {
    const status = account.status;
    if (!status || typeof status !== "object" || !("open" in status)) {
      continue;
    }
    const sideRaw = account.side;
    const side: "long" | "short" = "short" in sideRaw ? "short" : "long";
    const marginRaw = Number(typeof account.margin === "object" && account.margin && "toNumber" in account.margin ? account.margin.toNumber?.() : account.margin);
    const levBps = Number(account.leverageBps);
    const entryMicro = Number(
      typeof account.entryPriceMicroUsd === "object" && account.entryPriceMicroUsd && "toNumber" in account.entryPriceMicroUsd
        ? account.entryPriceMicroUsd.toNumber?.()
        : account.entryPriceMicroUsd
    );

    open.push({
      pubkey: publicKey.toBase58(),
      side,
      marginUsdc: marginRaw / 1_000_000,
      leverage: levBps / 10_000,
      entryPriceUsd: entryMicro / 1_000_000,
      status: "open",
    });
  }
  return open;
}
