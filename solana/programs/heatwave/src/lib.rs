//! Heatwave on-chain MVP: market PDAs, vault state, and a single-publisher social oracle price account.

#![allow(unexpected_cfgs)]

use anchor_lang::prelude::*;
use anchor_spl::token::{self, Token, TokenAccount, Transfer};

declare_id!("Fg6PaFpoGXkYsidMpWTK6W2BeZ7FEfcYkg476zPFsLnS");

pub const ORACLE_MAX_STALE_SLOTS: u64 = 6_000;
pub const MAX_LEVERAGE_BPS: u16 = 50_000; // 5x cap
pub const LIQUIDATION_THRESHOLD_BPS: u16 = 9_000; // 90% of margin lost
pub const FEE_BPS: u16 = 10; // 0.10% open + close fee
pub const COLLATERAL_DECIMALS: u8 = 6; // USDC convention

#[derive(AnchorSerialize, AnchorDeserialize, InitSpace, Clone, Copy, PartialEq, Eq, Debug)]
pub enum PositionSide {
    Long,
    Short,
}

#[derive(AnchorSerialize, AnchorDeserialize, InitSpace, Clone, Copy, PartialEq, Eq, Debug)]
pub enum PositionStatus {
    Open,
    Closed,
    Liquidated,
}

#[program]
pub mod heatwave {
    use super::*;

    /// Creates [`MarketConfig`] PDA under seeds `[b"market", symbol_hash]`.
    pub fn initialize_market(ctx: Context<InitializeMarket>, symbol_hash: [u8; 32]) -> Result<()> {
        let mc = &mut ctx.accounts.market_config;
        mc.authority = ctx.accounts.authority.key();
        mc.symbol_hash = symbol_hash;
        mc.bump = ctx.bumps.market_config;
        Ok(())
    }

    /// Creates [`VaultState`] PDA under `[b"vault", market_config.key()]`.
    pub fn initialize_vault(ctx: Context<InitializeVault>) -> Result<()> {
        let vault = &mut ctx.accounts.vault;
        vault.market = ctx.accounts.market_config.key();
        vault.tvl_lamports = 0;
        vault.bump = ctx.bumps.vault;
        Ok(())
    }

    /// Creates [`OraclePrice`] PDA under `[b"oracle", market_config.key()]`. Authority-gated.
    pub fn initialize_oracle(ctx: Context<InitializeOracle>, publisher: Pubkey) -> Result<()> {
        let oracle = &mut ctx.accounts.oracle;
        oracle.market = ctx.accounts.market_config.key();
        oracle.publisher = publisher;
        oracle.fair_price_micro_usd = 0;
        oracle.mark_price_micro_usd = 0;
        oracle.confidence_bps = 0;
        oracle.level_score_bps = 0;
        oracle.momentum_score_bps = 0;
        oracle.normalized_popularity_bps = 0;
        oracle.followers_total = 0;
        oracle.engagement_1h = 0;
        oracle.platforms_live = 0;
        oracle.published_slot = 0;
        oracle.published_unix_ts = 0;
        oracle.bump = ctx.bumps.oracle;
        Ok(())
    }

    /// Single-publisher V1 oracle update. Signer must equal `oracle.publisher`.
    pub fn publish_oracle_price(
        ctx: Context<PublishOraclePrice>,
        fair_price_micro_usd: u64,
        mark_price_micro_usd: u64,
        confidence_bps: u16,
        level_score_bps: u16,
        momentum_score_bps: u16,
        normalized_popularity_bps: u16,
        followers_total: u64,
        engagement_1h: u64,
        platforms_live: u8,
        unix_ts: i64,
    ) -> Result<()> {
        require!(confidence_bps <= 10_000, OracleError::InvalidConfidence);
        require!(level_score_bps <= 10_000, OracleError::InvalidScore);
        require!(momentum_score_bps <= 10_000, OracleError::InvalidScore);
        require!(normalized_popularity_bps <= 10_000, OracleError::InvalidScore);
        require!(platforms_live <= 16, OracleError::InvalidPlatforms);

        let oracle = &mut ctx.accounts.oracle;
        require_keys_eq!(
            ctx.accounts.publisher.key(),
            oracle.publisher,
            OracleError::UnauthorizedPublisher
        );

        let clock = Clock::get()?;
        oracle.fair_price_micro_usd = fair_price_micro_usd;
        oracle.mark_price_micro_usd = mark_price_micro_usd;
        oracle.confidence_bps = confidence_bps;
        oracle.level_score_bps = level_score_bps;
        oracle.momentum_score_bps = momentum_score_bps;
        oracle.normalized_popularity_bps = normalized_popularity_bps;
        oracle.followers_total = followers_total;
        oracle.engagement_1h = engagement_1h;
        oracle.platforms_live = platforms_live;
        oracle.published_slot = clock.slot;
        oracle.published_unix_ts = unix_ts;

        emit!(OraclePricePublished {
            market: oracle.market,
            fair_price_micro_usd,
            mark_price_micro_usd,
            confidence_bps,
            slot: clock.slot,
            unix_ts,
        });
        Ok(())
    }

    /// Rotate the publisher keypair. Only the market authority may call this.
    pub fn set_oracle_publisher(ctx: Context<SetOraclePublisher>, new_publisher: Pubkey) -> Result<()> {
        let oracle = &mut ctx.accounts.oracle;
        oracle.publisher = new_publisher;
        Ok(())
    }

    /// Wire collateral mint + vault token account into a perp market. One-time per market.
    pub fn initialize_perp(
        ctx: Context<InitializePerp>,
        max_leverage_bps: u16,
        max_open_interest: u64,
    ) -> Result<()> {
        require!(max_leverage_bps > 0 && max_leverage_bps <= MAX_LEVERAGE_BPS, PerpError::InvalidLeverage);
        let perp = &mut ctx.accounts.perp;
        perp.market = ctx.accounts.market_config.key();
        perp.collateral_mint = ctx.accounts.collateral_mint.key();
        perp.collateral_vault = ctx.accounts.collateral_vault.key();
        perp.max_leverage_bps = max_leverage_bps;
        perp.max_open_interest = max_open_interest;
        perp.long_open_interest = 0;
        perp.short_open_interest = 0;
        perp.position_count = 0;
        perp.bump = ctx.bumps.perp;
        Ok(())
    }

    /// Open a leveraged position by depositing collateral. Reads `OraclePrice.mark_price_micro_usd`.
    pub fn open_position(
        ctx: Context<OpenPosition>,
        side: PositionSide,
        margin: u64,
        leverage_bps: u16,
        nonce: u64,
    ) -> Result<()> {
        require!(margin > 0, PerpError::InvalidMargin);
        require!(
            leverage_bps > 0 && leverage_bps <= ctx.accounts.perp.max_leverage_bps,
            PerpError::InvalidLeverage
        );

        let oracle = &ctx.accounts.oracle;
        require!(oracle.mark_price_micro_usd > 0, PerpError::OracleNotInitialized);
        let clock = Clock::get()?;
        require!(
            clock.slot.saturating_sub(oracle.published_slot) <= ORACLE_MAX_STALE_SLOTS,
            PerpError::StaleOracle
        );

        let notional = (margin as u128)
            .checked_mul(leverage_bps as u128)
            .ok_or(PerpError::Overflow)?
            .checked_div(10_000)
            .ok_or(PerpError::Overflow)?;

        let perp = &mut ctx.accounts.perp;
        match side {
            PositionSide::Long => {
                perp.long_open_interest = perp
                    .long_open_interest
                    .checked_add(notional as u64)
                    .ok_or(PerpError::Overflow)?;
            }
            PositionSide::Short => {
                perp.short_open_interest = perp
                    .short_open_interest
                    .checked_add(notional as u64)
                    .ok_or(PerpError::Overflow)?;
            }
        }
        let total_oi = perp.long_open_interest.saturating_add(perp.short_open_interest);
        require!(total_oi <= perp.max_open_interest, PerpError::OpenInterestCap);

        let position = &mut ctx.accounts.position;
        position.owner = ctx.accounts.owner.key();
        position.perp = perp.key();
        position.market = perp.market;
        position.side = side;
        position.status = PositionStatus::Open;
        position.margin = margin;
        position.leverage_bps = leverage_bps;
        position.notional = notional as u64;
        position.entry_price_micro_usd = oracle.mark_price_micro_usd;
        position.opened_slot = clock.slot;
        position.opened_unix_ts = clock.unix_timestamp;
        position.nonce = nonce;
        position.bump = ctx.bumps.position;
        perp.position_count = perp.position_count.saturating_add(1);

        let cpi_accounts = Transfer {
            from: ctx.accounts.owner_collateral.to_account_info(),
            to: ctx.accounts.collateral_vault.to_account_info(),
            authority: ctx.accounts.owner.to_account_info(),
        };
        let cpi_ctx = CpiContext::new(ctx.accounts.token_program.to_account_info(), cpi_accounts);
        token::transfer(cpi_ctx, margin)?;

        emit!(PositionOpened {
            owner: position.owner,
            market: perp.market,
            side: side as u8,
            margin,
            leverage_bps,
            notional: position.notional,
            entry_price_micro_usd: position.entry_price_micro_usd,
        });
        Ok(())
    }

    /// Close a position. Settles PnL vs current `OraclePrice` and returns collateral ± PnL.
    pub fn close_position(ctx: Context<ClosePosition>) -> Result<()> {
        let oracle = &ctx.accounts.oracle;
        require!(oracle.mark_price_micro_usd > 0, PerpError::OracleNotInitialized);
        let clock = Clock::get()?;
        require!(
            clock.slot.saturating_sub(oracle.published_slot) <= ORACLE_MAX_STALE_SLOTS,
            PerpError::StaleOracle
        );

        let position = &mut ctx.accounts.position;
        require!(position.status == PositionStatus::Open, PerpError::PositionNotOpen);
        require_keys_eq!(position.owner, ctx.accounts.owner.key(), PerpError::Unauthorized);

        let payout = settle_payout(position, oracle.mark_price_micro_usd)?;
        let perp = &mut ctx.accounts.perp;
        match position.side {
            PositionSide::Long => {
                perp.long_open_interest = perp.long_open_interest.saturating_sub(position.notional);
            }
            PositionSide::Short => {
                perp.short_open_interest = perp.short_open_interest.saturating_sub(position.notional);
            }
        }
        position.status = PositionStatus::Closed;

        if payout > 0 {
            let market_key = perp.market;
            let perp_bump = perp.bump;
            let signer_seeds: &[&[&[u8]]] = &[&[b"perp", market_key.as_ref(), &[perp_bump]]];
            let cpi_accounts = Transfer {
                from: ctx.accounts.collateral_vault.to_account_info(),
                to: ctx.accounts.owner_collateral.to_account_info(),
                authority: ctx.accounts.perp.to_account_info(),
            };
            let cpi_ctx = CpiContext::new_with_signer(
                ctx.accounts.token_program.to_account_info(),
                cpi_accounts,
                signer_seeds,
            );
            token::transfer(cpi_ctx, payout)?;
        }
        emit!(PositionClosed {
            owner: position.owner,
            market: position.market,
            payout,
            exit_price_micro_usd: oracle.mark_price_micro_usd,
        });
        Ok(())
    }

    /// Liquidate a position whose remaining margin <= 10%. Anyone may call.
    pub fn liquidate_position(ctx: Context<LiquidatePosition>) -> Result<()> {
        let oracle = &ctx.accounts.oracle;
        require!(oracle.mark_price_micro_usd > 0, PerpError::OracleNotInitialized);
        let clock = Clock::get()?;
        require!(
            clock.slot.saturating_sub(oracle.published_slot) <= ORACLE_MAX_STALE_SLOTS,
            PerpError::StaleOracle
        );

        let position = &mut ctx.accounts.position;
        require!(position.status == PositionStatus::Open, PerpError::PositionNotOpen);

        let payout = settle_payout(position, oracle.mark_price_micro_usd)?;
        let loss_bps = if position.margin > 0 {
            ((position.margin.saturating_sub(payout)) as u128 * 10_000 / position.margin as u128) as u16
        } else {
            10_000
        };
        require!(loss_bps >= LIQUIDATION_THRESHOLD_BPS, PerpError::NotLiquidatable);

        let perp = &mut ctx.accounts.perp;
        match position.side {
            PositionSide::Long => {
                perp.long_open_interest = perp.long_open_interest.saturating_sub(position.notional);
            }
            PositionSide::Short => {
                perp.short_open_interest = perp.short_open_interest.saturating_sub(position.notional);
            }
        }
        position.status = PositionStatus::Liquidated;
        emit!(PositionLiquidated {
            owner: position.owner,
            market: position.market,
            residual: payout,
        });
        Ok(())
    }
}

fn settle_payout(position: &PositionState, exit_price: u64) -> Result<u64> {
    if position.entry_price_micro_usd == 0 {
        return Ok(position.margin);
    }
    let entry = position.entry_price_micro_usd as i128;
    let exit = exit_price as i128;
    let notional = position.notional as i128;
    let raw_pnl = match position.side {
        PositionSide::Long => notional
            .checked_mul(exit - entry)
            .and_then(|v| v.checked_div(entry))
            .ok_or(PerpError::Overflow)?,
        PositionSide::Short => notional
            .checked_mul(entry - exit)
            .and_then(|v| v.checked_div(entry))
            .ok_or(PerpError::Overflow)?,
    };
    let fee = (position.notional as i128 * FEE_BPS as i128) / 10_000;
    let payout = (position.margin as i128) + raw_pnl - fee;
    Ok(payout.max(0) as u64)
}

#[derive(Accounts)]
#[instruction(symbol_hash: [u8; 32])]
pub struct InitializeMarket<'info> {
    #[account(mut)]
    pub authority: Signer<'info>,
    #[account(
        init,
        payer = authority,
        space = 8 + MarketConfig::INIT_SPACE,
        seeds = [b"market", symbol_hash.as_ref()],
        bump
    )]
    pub market_config: Account<'info, MarketConfig>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct InitializeVault<'info> {
    #[account(mut)]
    pub payer: Signer<'info>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    #[account(
        init,
        payer = payer,
        space = 8 + VaultState::INIT_SPACE,
        seeds = [b"vault", market_config.key().as_ref()],
        bump
    )]
    pub vault: Account<'info, VaultState>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct InitializeOracle<'info> {
    #[account(mut, address = market_config.authority)]
    pub authority: Signer<'info>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    #[account(
        init,
        payer = authority,
        space = 8 + OraclePrice::INIT_SPACE,
        seeds = [b"oracle", market_config.key().as_ref()],
        bump
    )]
    pub oracle: Account<'info, OraclePrice>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct PublishOraclePrice<'info> {
    pub publisher: Signer<'info>,
    #[account(
        mut,
        seeds = [b"oracle", market_config.key().as_ref()],
        bump = oracle.bump,
        has_one = market,
    )]
    pub oracle: Account<'info, OraclePrice>,
    /// CHECK: enforced via `has_one = market`.
    pub market: UncheckedAccount<'info>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
}

#[derive(Accounts)]
pub struct SetOraclePublisher<'info> {
    #[account(address = market_config.authority)]
    pub authority: Signer<'info>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    #[account(
        mut,
        seeds = [b"oracle", market_config.key().as_ref()],
        bump = oracle.bump,
        has_one = market,
    )]
    pub oracle: Account<'info, OraclePrice>,
    /// CHECK: enforced via `has_one = market`.
    pub market: UncheckedAccount<'info>,
}

/// Canonical routing key for a market; hash UTF-8 symbol off-chain (e.g. SHA-256 / BLAKE3).
#[account]
#[derive(InitSpace)]
pub struct MarketConfig {
    pub authority: Pubkey,
    pub symbol_hash: [u8; 32],
    pub bump: u8,
}

/// Vault bookkeeping stub.
#[account]
#[derive(InitSpace)]
pub struct VaultState {
    pub market: Pubkey,
    pub tvl_lamports: u64,
    pub bump: u8,
}

/// Single-publisher Heatwave social oracle account.
///
/// All `*_bps` fields are basis points scaled to 10_000 (so a popularity score of 73.5 = 7_350).
/// Prices use micro-USD (1 USD = 1_000_000) so we can store sub-cent precision in a u64.
#[account]
#[derive(InitSpace)]
pub struct OraclePrice {
    pub market: Pubkey,
    pub publisher: Pubkey,
    pub fair_price_micro_usd: u64,
    pub mark_price_micro_usd: u64,
    pub confidence_bps: u16,
    pub level_score_bps: u16,
    pub momentum_score_bps: u16,
    pub normalized_popularity_bps: u16,
    pub followers_total: u64,
    pub engagement_1h: u64,
    pub platforms_live: u8,
    pub published_slot: u64,
    pub published_unix_ts: i64,
    pub bump: u8,
}

#[event]
pub struct OraclePricePublished {
    pub market: Pubkey,
    pub fair_price_micro_usd: u64,
    pub mark_price_micro_usd: u64,
    pub confidence_bps: u16,
    pub slot: u64,
    pub unix_ts: i64,
}

#[error_code]
pub enum OracleError {
    #[msg("Confidence must be <= 10000 bps")]
    InvalidConfidence,
    #[msg("Score values must be <= 10000 bps")]
    InvalidScore,
    #[msg("Platforms live must be <= 16")]
    InvalidPlatforms,
    #[msg("Signer is not the registered oracle publisher")]
    UnauthorizedPublisher,
}

#[derive(Accounts)]
pub struct InitializePerp<'info> {
    #[account(mut, address = market_config.authority)]
    pub authority: Signer<'info>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    #[account(
        init,
        payer = authority,
        space = 8 + PerpMarket::INIT_SPACE,
        seeds = [b"perp", market_config.key().as_ref()],
        bump
    )]
    pub perp: Account<'info, PerpMarket>,
    pub collateral_mint: Account<'info, anchor_spl::token::Mint>,
    #[account(
        constraint = collateral_vault.mint == collateral_mint.key() @ PerpError::InvalidCollateralVault,
        constraint = collateral_vault.owner == perp.key() @ PerpError::InvalidCollateralVault,
    )]
    pub collateral_vault: Account<'info, TokenAccount>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
#[instruction(side: PositionSide, margin: u64, leverage_bps: u16, nonce: u64)]
pub struct OpenPosition<'info> {
    #[account(mut)]
    pub owner: Signer<'info>,
    #[account(
        mut,
        seeds = [b"perp", market_config.key().as_ref()],
        bump = perp.bump,
        has_one = market,
    )]
    pub perp: Account<'info, PerpMarket>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    /// CHECK: enforced via `has_one = market` on perp.
    pub market: UncheckedAccount<'info>,
    #[account(
        seeds = [b"oracle", market_config.key().as_ref()],
        bump = oracle.bump,
    )]
    pub oracle: Account<'info, OraclePrice>,
    #[account(
        init,
        payer = owner,
        space = 8 + PositionState::INIT_SPACE,
        seeds = [b"position", perp.key().as_ref(), owner.key().as_ref(), &nonce.to_le_bytes()],
        bump
    )]
    pub position: Account<'info, PositionState>,
    #[account(
        mut,
        constraint = owner_collateral.mint == perp.collateral_mint @ PerpError::InvalidCollateralAccount,
        constraint = owner_collateral.owner == owner.key() @ PerpError::InvalidCollateralAccount,
    )]
    pub owner_collateral: Account<'info, TokenAccount>,
    #[account(
        mut,
        address = perp.collateral_vault @ PerpError::InvalidCollateralVault,
    )]
    pub collateral_vault: Account<'info, TokenAccount>,
    pub token_program: Program<'info, Token>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct ClosePosition<'info> {
    pub owner: Signer<'info>,
    #[account(
        mut,
        seeds = [b"perp", market_config.key().as_ref()],
        bump = perp.bump,
        has_one = market,
    )]
    pub perp: Account<'info, PerpMarket>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    /// CHECK: enforced via `has_one = market` on perp.
    pub market: UncheckedAccount<'info>,
    #[account(
        seeds = [b"oracle", market_config.key().as_ref()],
        bump = oracle.bump,
    )]
    pub oracle: Account<'info, OraclePrice>,
    #[account(
        mut,
        seeds = [b"position", perp.key().as_ref(), position.owner.as_ref(), &position.nonce.to_le_bytes()],
        bump = position.bump,
        has_one = perp,
    )]
    pub position: Account<'info, PositionState>,
    #[account(
        mut,
        constraint = owner_collateral.mint == perp.collateral_mint @ PerpError::InvalidCollateralAccount,
        constraint = owner_collateral.owner == owner.key() @ PerpError::InvalidCollateralAccount,
    )]
    pub owner_collateral: Account<'info, TokenAccount>,
    #[account(
        mut,
        address = perp.collateral_vault @ PerpError::InvalidCollateralVault,
    )]
    pub collateral_vault: Account<'info, TokenAccount>,
    pub token_program: Program<'info, Token>,
}

#[derive(Accounts)]
pub struct LiquidatePosition<'info> {
    pub liquidator: Signer<'info>,
    #[account(
        mut,
        seeds = [b"perp", market_config.key().as_ref()],
        bump = perp.bump,
        has_one = market,
    )]
    pub perp: Account<'info, PerpMarket>,
    #[account(
        seeds = [b"market", market_config.symbol_hash.as_ref()],
        bump = market_config.bump,
    )]
    pub market_config: Account<'info, MarketConfig>,
    /// CHECK: enforced via `has_one = market` on perp.
    pub market: UncheckedAccount<'info>,
    #[account(
        seeds = [b"oracle", market_config.key().as_ref()],
        bump = oracle.bump,
    )]
    pub oracle: Account<'info, OraclePrice>,
    #[account(
        mut,
        seeds = [b"position", perp.key().as_ref(), position.owner.as_ref(), &position.nonce.to_le_bytes()],
        bump = position.bump,
        has_one = perp,
    )]
    pub position: Account<'info, PositionState>,
}

/// Per-market perp config. PDA seeds `[b"perp", market_config]`.
#[account]
#[derive(InitSpace)]
pub struct PerpMarket {
    pub market: Pubkey,
    pub collateral_mint: Pubkey,
    pub collateral_vault: Pubkey,
    pub max_leverage_bps: u16,
    pub max_open_interest: u64,
    pub long_open_interest: u64,
    pub short_open_interest: u64,
    pub position_count: u64,
    pub bump: u8,
}

/// Per-user position. PDA seeds `[b"position", perp, owner, nonce]`.
#[account]
#[derive(InitSpace)]
pub struct PositionState {
    pub owner: Pubkey,
    pub perp: Pubkey,
    pub market: Pubkey,
    pub side: PositionSide,
    pub status: PositionStatus,
    pub margin: u64,
    pub leverage_bps: u16,
    pub notional: u64,
    pub entry_price_micro_usd: u64,
    pub opened_slot: u64,
    pub opened_unix_ts: i64,
    pub nonce: u64,
    pub bump: u8,
}

#[event]
pub struct PositionOpened {
    pub owner: Pubkey,
    pub market: Pubkey,
    pub side: u8,
    pub margin: u64,
    pub leverage_bps: u16,
    pub notional: u64,
    pub entry_price_micro_usd: u64,
}

#[event]
pub struct PositionClosed {
    pub owner: Pubkey,
    pub market: Pubkey,
    pub payout: u64,
    pub exit_price_micro_usd: u64,
}

#[event]
pub struct PositionLiquidated {
    pub owner: Pubkey,
    pub market: Pubkey,
    pub residual: u64,
}

#[error_code]
pub enum PerpError {
    #[msg("Invalid leverage")]
    InvalidLeverage,
    #[msg("Margin must be greater than zero")]
    InvalidMargin,
    #[msg("Oracle has not been initialized with a published price")]
    OracleNotInitialized,
    #[msg("Oracle price is too stale")]
    StaleOracle,
    #[msg("Position is not open")]
    PositionNotOpen,
    #[msg("Position is not eligible for liquidation")]
    NotLiquidatable,
    #[msg("Open interest cap reached")]
    OpenInterestCap,
    #[msg("Arithmetic overflow")]
    Overflow,
    #[msg("Caller is not the position owner")]
    Unauthorized,
    #[msg("Collateral vault must be owned by perp PDA")]
    InvalidCollateralVault,
    #[msg("Collateral token account mismatch")]
    InvalidCollateralAccount,
}
