import { AnchorProvider, BN, Program, type Idl, type Wallet } from "@coral-xyz/anchor";
import { TOKEN_PROGRAM_ID, getAssociatedTokenAddress } from "@solana/spl-token";
import {
  Connection,
  PublicKey,
  SystemProgram,
  type Commitment,
  type ConfirmOptions,
  type TransactionSignature,
} from "@solana/web3.js";
import idl from "@/lib/idl/heatwave.json";

export type OnchainAddresses = {
  symbol: string;
  programId: string;
  cluster: string;
  rpcUrl: string;
  collateralMint: string;
  symbolHash: string;
  marketPda: string;
  vaultPda: string;
  oraclePda: string;
  perpPda: string;
};

export type WalletAdapterLike = {
  publicKey: PublicKey | null;
  signTransaction?: Wallet["signTransaction"];
  signAllTransactions?: Wallet["signAllTransactions"];
};

const COMMITMENT: Commitment = "confirmed";
const CONFIRM_OPTS: ConfirmOptions = { commitment: COMMITMENT, preflightCommitment: COMMITMENT };

export function buildProvider(wallet: WalletAdapterLike, rpcUrl: string): { provider: AnchorProvider; program: Program<Idl> } {
  if (!wallet.publicKey || !wallet.signTransaction || !wallet.signAllTransactions) {
    throw new Error("Wallet not connected");
  }
  const connection = new Connection(rpcUrl, COMMITMENT);
  const provider = new AnchorProvider(
    connection,
    {
      publicKey: wallet.publicKey,
      signTransaction: wallet.signTransaction,
      signAllTransactions: wallet.signAllTransactions,
    } as Wallet,
    CONFIRM_OPTS
  );
  const program = new Program(idl as Idl, provider);
  return { provider, program };
}

export function positionPda(perp: PublicKey, owner: PublicKey, nonce: BN, programId: PublicKey): [PublicKey, number] {
  const nonceBuf = nonce.toArrayLike(Buffer, "le", 8);
  return PublicKey.findProgramAddressSync(
    [Buffer.from("position"), perp.toBuffer(), owner.toBuffer(), nonceBuf],
    programId
  );
}

type OpenArgs = {
  wallet: WalletAdapterLike;
  addresses: OnchainAddresses;
  side: "long" | "short";
  marginUsdc: number;
  leverageBps: number;
  collateralDecimals?: number;
};

export async function openOnchainPosition(args: OpenArgs): Promise<TransactionSignature> {
  const { wallet, addresses, side, marginUsdc, leverageBps } = args;
  const decimals = args.collateralDecimals ?? 6;
  const { program } = buildProvider(wallet, addresses.rpcUrl);
  if (!wallet.publicKey) throw new Error("Wallet not connected");

  const programId = new PublicKey(addresses.programId);
  const perp = new PublicKey(addresses.perpPda);
  const market = new PublicKey(addresses.marketPda);
  const oracle = new PublicKey(addresses.oraclePda);
  const collateralMint = new PublicKey(addresses.collateralMint);
  const collateralVault = await getAssociatedTokenAddress(collateralMint, perp, true);
  const ownerCollateral = await getAssociatedTokenAddress(collateralMint, wallet.publicKey, false);

  const nonce = new BN(Date.now());
  const [position] = positionPda(perp, wallet.publicKey, nonce, programId);

  const margin = new BN(Math.floor(marginUsdc * Math.pow(10, decimals)));

  return program.methods
    .openPosition({ [side]: {} } as never, margin, leverageBps, nonce)
    .accounts({
      owner: wallet.publicKey,
      perp,
      marketConfig: market,
      market,
      oracle,
      position,
      ownerCollateral,
      collateralVault,
      tokenProgram: TOKEN_PROGRAM_ID,
      systemProgram: SystemProgram.programId,
    } as never)
    .rpc();
}

type CloseArgs = {
  wallet: WalletAdapterLike;
  addresses: OnchainAddresses;
  positionPubkey: string;
};

export async function closeOnchainPosition(args: CloseArgs): Promise<TransactionSignature> {
  const { wallet, addresses, positionPubkey } = args;
  const { program } = buildProvider(wallet, addresses.rpcUrl);
  if (!wallet.publicKey) throw new Error("Wallet not connected");

  const perp = new PublicKey(addresses.perpPda);
  const market = new PublicKey(addresses.marketPda);
  const oracle = new PublicKey(addresses.oraclePda);
  const collateralMint = new PublicKey(addresses.collateralMint);
  const collateralVault = await getAssociatedTokenAddress(collateralMint, perp, true);
  const ownerCollateral = await getAssociatedTokenAddress(collateralMint, wallet.publicKey, false);

  return program.methods
    .closePosition()
    .accounts({
      owner: wallet.publicKey,
      perp,
      marketConfig: market,
      market,
      oracle,
      position: new PublicKey(positionPubkey),
      ownerCollateral,
      collateralVault,
      tokenProgram: TOKEN_PROGRAM_ID,
    } as never)
    .rpc();
}
