"use client";

import { useMemo } from "react";
import { useSignTransaction, useWallets } from "@privy-io/react-auth/solana";
import { PublicKey, Transaction, VersionedTransaction } from "@solana/web3.js";
import type { WalletAdapterLike } from "@/lib/onchainPerp";
import { privySolanaChain, type SolanaChainId } from "@/lib/solana/rpc";

function isVersionedTransaction(tx: Transaction | VersionedTransaction): tx is VersionedTransaction {
  return "version" in tx;
}

export type EmbeddedSolanaWalletState = {
  ready: boolean;
  address: string | null;
  publicKey: PublicKey | null;
  walletAdapter: WalletAdapterLike | null;
  solanaWallet: ReturnType<typeof useWallets>["wallets"][number] | null;
};

export function useEmbeddedSolanaWallet(chain: SolanaChainId = privySolanaChain()): EmbeddedSolanaWalletState {
  const { ready, wallets } = useWallets();
  const { signTransaction: privySignTransaction } = useSignTransaction();

  const solanaWallet = wallets[0] ?? null;
  const address = solanaWallet?.address ?? null;
  const publicKey = useMemo(() => (address ? new PublicKey(address) : null), [address]);

  const walletAdapter = useMemo((): WalletAdapterLike | null => {
    if (!ready || !solanaWallet || !publicKey) return null;

    const signOne = async (tx: Transaction | VersionedTransaction) => {
      const bytes = isVersionedTransaction(tx)
        ? tx.serialize()
        : tx.serialize({ requireAllSignatures: false, verifySignatures: false });
      const { signedTransaction } = await privySignTransaction({
        transaction: bytes,
        wallet: solanaWallet,
        chain,
        options: { uiOptions: { showWalletUIs: true } },
      });
      if (isVersionedTransaction(tx)) {
        return VersionedTransaction.deserialize(signedTransaction);
      }
      return Transaction.from(signedTransaction);
    };

    return {
      publicKey,
      signTransaction: signOne as WalletAdapterLike["signTransaction"],
      signAllTransactions: async <T extends Transaction | VersionedTransaction>(txs: T[]) => {
        const signed: T[] = [];
        for (const tx of txs) {
          signed.push((await signOne(tx)) as T);
        }
        return signed;
      },
    };
  }, [ready, solanaWallet, publicKey, privySignTransaction, chain]);

  return { ready, address, publicKey, walletAdapter, solanaWallet };
}
