import { clusterApiUrl, type Cluster } from "@solana/web3.js";
export type SolanaChainId = "solana:mainnet" | "solana:devnet" | "solana:testnet";

export function solanaRpcEndpoint(): string {
  const configured = process.env.NEXT_PUBLIC_SOLANA_RPC_URL;
  if (configured) return configured;

  const cluster = process.env.NEXT_PUBLIC_SOLANA_CLUSTER;
  if (cluster === "mainnet-beta" || cluster === "testnet" || cluster === "devnet") {
    return clusterApiUrl(cluster as Cluster);
  }
  return clusterApiUrl("devnet");
}

export function privySolanaChain(): SolanaChainId {
  const cluster = process.env.NEXT_PUBLIC_SOLANA_CLUSTER;
  if (cluster === "mainnet-beta") return "solana:mainnet";
  if (cluster === "testnet") return "solana:testnet";
  return "solana:devnet";
}

export function explorerClusterQuery(cluster?: string): string {
  const c = cluster ?? process.env.NEXT_PUBLIC_SOLANA_CLUSTER ?? "devnet";
  if (c === "mainnet" || c === "mainnet-beta") return "";
  return `?cluster=${c === "localnet" ? "custom" : c}`;
}
