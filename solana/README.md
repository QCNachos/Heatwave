# Heatwave Solana program (Rust / Anchor)

**Anchor** workspace for the Heatwave on-chain oracle + vault:

- **`MarketConfig`** — PDA seeds `[b"market", symbol_hash]` (`symbol_hash` = SHA-256 of UTF-8 symbol).
- **`VaultState`** — PDA seeds `[b"vault", market_config]`, `tvl_lamports: u64`.
- **`OraclePrice`** — PDA seeds `[b"oracle", market_config]`. Single trusted publisher V1.
  - `fair_price_micro_usd`, `mark_price_micro_usd` — u64, micro-USD (1 USD = 1_000_000)
  - `confidence_bps`, `level_score_bps`, `momentum_score_bps`, `normalized_popularity_bps` — u16 basis points (10_000 = full)
  - `followers_total`, `engagement_1h`, `platforms_live`, `published_slot`, `published_unix_ts`

Instructions:

- `initialize_market(symbol_hash)` — anyone, creates market_config; signer becomes `market_config.authority`.
- `initialize_vault()` — anyone with the market PDA; creates vault state.
- `initialize_oracle(publisher)` — only `market_config.authority` may call; sets first publisher.
- `publish_oracle_price(...)` — only registered `oracle.publisher` may call; writes new snapshot + emits `OraclePricePublished` event.
- `set_oracle_publisher(new_publisher)` — only `market_config.authority`; rotates publisher.

Multi-publisher consensus is intentionally deferred — current model is "single trusted backend signer, replaceable on rotation". To migrate later, swap `publish_oracle_price` for an aggregator that reads N publisher PDAs and writes the median.

## Why Anchor (vs raw `solana-program`)

| Anchor | Native BPF (`solana-program`) |
|--------|-------------------------------|
| [`declare_id!`](https://docs.rs/anchor-lang/latest/anchor_lang/macro.declare_id.html), [`Accounts`](https://docs.rs/anchor-lang/latest/anchor_lang/derive.Accounts.html) derives, IDL + client codegen | Maximum control, fewer deps |
| Standard layout (`programs/<name>/`), `anchor build` / `anchor test` | Manual CPI + entrypoint boilerplate |

Anchor fits faster iteration and matches common ecosystem templates ([solana-foundation/anchor](https://github.com/solana-foundation/anchor)). Raw BPF is preferable only when you must minimize dependency surface or avoid IDL tooling.

## Official docs

- [Solana Programs](https://solana.com/docs/core/programs)
- [Solana CLI install](https://solana.com/docs/intro/installation)
- [Anchor installation](https://www.anchor-lang.com/docs/installation)
- [Anchor book](https://www.anchor-lang.com/docs)

## Tool versions (pinned)

| Tool | Version |
|------|---------|
| **Anchor** (`anchor-lang`, `anchor-cli`) | **0.32.1** (see root `Anchor.toml` `[toolchain] anchor_version`) |
| **Solana CLI** (`solana`, `cargo-build-sbf`) | **2.1.x** aligned with `[toolchain] solana_version` in `Anchor.toml` |

Install **Anchor CLI** via **AVM** (recommended):

```bash
cargo install --git https://github.com/coral-xyz/anchor avm --locked --force
avm install 0.32.1
avm use 0.32.1
anchor --version
```

Install **Solana CLI** (adjust cluster as needed):

```bash
sh -c "$(curl -sSfL https://release.solana.com/stable/install)"
solana --version
```

Install **Rust** via [rustup](https://rustup.rs/). This workspace pins **`rustc`/Cargo ≥ 1.85** in [`rust-toolchain.toml`](./rust-toolchain.toml) so dependency manifests using **Rust 2024** parse cleanly (`cargo check`, `anchor build`).

## Layout

```
solana/
├── Anchor.toml
├── Cargo.toml          # workspace root
├── programs/
│   └── heatwave/
│       ├── Cargo.toml
│       └── src/lib.rs
└── README.md
```

## Rust toolchain

This directory pins **Rust 1.85** in [`rust-toolchain.toml`](./rust-toolchain.toml). Newer crates in the Anchor dependency graph expect a recent Cargo; if `anchor build` fails with **`edition2024` is required**, your default `rustc` is too old.

```bash
cd solana
rustup show                    # should list 1.85 for this directory
rustup install 1.85 --profile minimal
rustup run 1.85 cargo check -p heatwave   # sanity check without full SBF toolchain
anchor build
```

## Build

From **`solana/`**:

```bash
anchor build
```

This invokes **`cargo-build-sbf`** under the hood and emits `target/deploy/heatwave.so` plus IDL under `target/idl/`.

If Anchor is unavailable but Solana CLI is installed:

```bash
cargo build-sbf --manifest-path programs/heatwave/Cargo.toml
```

### Cargo.lock vs Solana platform-tools

`solana-cargo-build-sbf` ships **rustc ~1.79** for SBF targets (see `cargo-build-sbf --version`). Fresh crates.io pulls often bump **Cargo manifest edition / MSRV** faster than that toolchain — **`Cargo.lock`** therefore pins compatible transitive versions (`proc-macro-crate`, `indexmap`, `unicode-segmentation`, …). Keep the lockfile committed; run selective `cargo update -p … --precise …` after upgrading **Solana CLI** / platform-tools (when rustc catches up, loosen pins).

Host **`cargo check`** still validates API wiring quickly with **`rust-toolchain.toml`** pinning Rust **1.85** for resolver tooling parity with Anchor CLI pulls.

## Test

```bash
anchor test
```

(`Anchor.toml` maps `[scripts].test` to `cargo test -p heatwave` — extend with integration tests / validator-backed suites as needed.)

## Deploy (Devnet)

1. Configure CLI wallet and cluster:

   ```bash
   solana config set --url https://api.devnet.solana.com
   solana config set --keypair ~/.config/solana/id.json
   solana airdrop 2   # devnet SOL for fees (rate-limited)
   ```

2. Generate or reuse a program keypair and sync program id (updates `declare_id!`):

   ```bash
   cd solana
   anchor keys list
   anchor keys sync --provider.cluster devnet
   ```

3. Deploy:

   ```bash
   anchor deploy --provider.cluster devnet
   ```

See Solana CLI [program deployment](https://solana.com/docs/programs/deploying) for manual `.so` uploads (`solana program deploy`).

## Program ID placeholder

The repo ships with Anchor tutorial placeholder program id `Fg6PaFpoGXkYsidMpWTK6W2BeZ7FEfcYkg476zPFsLnS`. Replace via **`anchor keys sync`** (or edit `declare_id!` + `[programs.devnet]` / `[programs.localnet]` in `Anchor.toml`) before production deployments.

## Wire the off-chain publisher

Once the program is deployed and `initialize_market` + `initialize_oracle` have been run for a symbol (e.g. `RAIN`), point the Python publisher at it:

```bash
export ONCHAIN_PUBLISHER_ENABLED=true
export HEATWAVE_PROGRAM_ID=<deployed program id>
export SOLANA_RPC_URL=https://api.devnet.solana.com
export SOLANA_PUBLISHER_KEYPAIR=~/.config/solana/id.json
# OR (for hosted env) base58-encoded full secret key:
# export SOLANA_PUBLISHER_SECRET_B58=...
```

Every successful `/api/oracle/<sym>/refresh` will then build, sign, and submit a `publish_oracle_price` ix to the configured cluster. The resulting tx signature is stored on `social_oracle_snapshots.tx_signature` and surfaced in the API as `txSignature` + `explorerUrl`.

Read current on-chain state via:

```bash
curl http://localhost:8000/api/oracle/RAIN/onchain
```
