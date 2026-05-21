export function formatSolanaTxError(exc: unknown): string {
  const raw = exc instanceof Error ? exc.message : String(exc);
  const lower = raw.toLowerCase();

  if (lower.includes("insufficient") && (lower.includes("lamport") || lower.includes("sol"))) {
    return "Not enough SOL for transaction fees. Use the devnet faucet (see Devnet funds panel).";
  }
  if (lower.includes("insufficient") || lower.includes("0x1")) {
    return "Insufficient USDC for margin. Fund your embedded wallet with devnet USDC.";
  }
  if (lower.includes("blockhash not found")) {
    return "Network lag — retry in a few seconds.";
  }
  if (lower.includes("user rejected") || lower.includes("cancelled")) {
    return "Transaction cancelled.";
  }
  if (lower.includes("wallet not connected")) {
    return "Sign in and wait for your embedded Solana wallet to finish loading.";
  }

  return raw.length > 280 ? `${raw.slice(0, 280)}…` : raw;
}
