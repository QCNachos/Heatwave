export type MarketSummary = {
  symbol: string;
  name: string;
  tier: string;
  priceUsd: number;
  change24hPct: number;
  volume24hUsd: number;
  openInterestUsd: number;
  sparkline: number[];
  marketMode?: string;
  oracleConfigured?: boolean;
  oracleStatus?: string;
  platformsConfigured?: string[];
  lastRefreshedAt?: string;
  lastFreshSec?: number;
};

export type MarketDetail = {
  symbol: string;
  name: string;
  tier: string;
  tag?: string;
  verified?: boolean;
  /** Simulation CSV clock (CLAV) vs social oracle CSV (RAIN) vs Pyth harness (KAI) */
  marketMode?: string;
  simulation?: boolean;
  oracleConfigured?: boolean;
  oracleStatus?: string;
  oracleSource?: string;
  oracleStale?: boolean;
  snapshotNote?: string;
  referenceAsset?: string;
  chain?: string;
  priceUsd?: number;
  change24hPct?: number;
  oraclePriceUsd?: number;
  markPriceUsd?: number;
  oracleBasisPct?: number;
  oracleBasis?: number;
  fundingRate8h?: number;
  levelScore?: number;
  momentumScore?: number;
  normalizedPopularityScore?: number;
  oracleConfidence?: number;
  volume24hUsd?: number;
  openInterestUsd?: number;
  vault?: VaultState;
  message?: string;
  pyth?: Record<string, unknown> | null;
  socialOracle?: SocialOracleStatus;
};

export type SocialPlatformStatus = {
  status?: string;
  followers?: number;
  posts_1h?: number;
  likes_1h?: number;
  comments_1h?: number;
  mentions_1h?: number;
  views_1h?: number;
  engagement_rate?: number;
  source?: string;
  source_confidence?: number;
  raw?: Record<string, unknown>;
  lastAttemptedAt?: string;
  lastSuccessAt?: string;
  nextRefreshEligibleUtc?: string;
  retryInSec?: number;
  error?: string;
};

export type SocialOracleStatus = {
  symbol?: string;
  name?: string;
  oracleStatus?: string;
  dataMode?: string;
  lastFreshSec?: number | null;
  timestampUtc?: string;
  nextRefreshEligibleUtc?: string;
  confidence?: number;
  fairPriceUsd?: number;
  markPriceUsd?: number;
  levelScore?: number;
  momentumScore?: number;
  normalizedPopularityScore?: number;
  followersTotal?: number;
  engagement1h?: number;
  platformsLive?: number;
  platformsTotal?: number;
  sources?: Record<string, SocialPlatformStatus>;
  txSignature?: string | null;
  explorerUrl?: string | null;
};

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

export type VaultState = {
  marketSymbol: string;
  vaultTvlUsd: number;
  availableLiquidityUsd: number;
  insuranceFundUsd: number;
  maxOpenInterestUsd: number;
  longOpenInterestUsd: number;
  shortOpenInterestUsd: number;
  utilizationPct: number;
  longShortSkewPct: number;
};

export type Candle = {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  oracle: number;
};

export type SocialMetricPoint = {
  time: number;
  timestampUtc?: string;
  followers: number;
  engagement: number;
  views: number;
  likes: number;
  comments: number;
  mentions: number;
  source?: string;
  status?: string;
};

/** User / vault fills (not synthetic tape rows) for chart markers */
export type ChartFillTrade = {
  time: string;
  side: string;
  priceUsd: number;
  synthetic?: boolean;
};

export type Position = {
  id: string;
  marketSymbol: string;
  side: string;
  marginUsd: number;
  leverage: number;
  notionalUsd: number;
  sizeContracts: number;
  entryPriceUsd: number;
  markPriceUsd: number;
  liquidationPriceUsd: number;
  unrealizedPnlUsd: number;
  unrealizedPnlPct: number;
  openedAt: string;
  status: string;
};

export type PortfolioResponse = {
  userId: string;
  balanceUsd: number;
  positions: Position[];
};

export type TradePreview = {
  executionPriceUsd: number;
  sizeContracts: number;
  notionalUsd: number;
  liquidationPriceUsd: number;
  estFeesUsd: number;
  estSlippagePct: number;
  oracleBasis: number;
  vaultImpactPct: number;
  fundingRate8h: number;
  hourlyFundingUsd: number;
  viaVault: boolean;
};

export type BotTrade = {
  id: number;
  botId: number;
  marketSymbol: string;
  action: string;
  side?: string | null;
  marginUsdc: number;
  leverageBps: number;
  priceUsd: number;
  pnlUsdc?: number | null;
  positionPda: string;
  txSignature: string;
  explorerUrl?: string | null;
  createdAt: string;
};

export type BotEquity = {
  capturedAt: string;
  usdcBalance: number;
  openPositionValueUsd: number;
  realizedPnlUsdc: number;
  equityUsd: number;
};

export type BotSummary = {
  id: number;
  name: string;
  strategy: string;
  pubkey: string;
  createdAt: string;
  tradeCount: number;
  winRate: number;
  latestTrade?: BotTrade | null;
  latestEquity?: BotEquity | null;
};
