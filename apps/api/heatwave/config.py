import os
from pathlib import Path

DEFAULT_SIM_TIMESTAMP_UTC = "2026-03-31 14:00:00+00:00"

# Fee rate on notional (opening estimate; same on close for simplicity)
FEE_RATE = 0.00025

VALID_RUNTIME_MODES = {"demo", "production", "devnet"}
VALID_ORACLE_MODES = {"replay", "recompute"}


def get_runtime_mode() -> str:
    """Runtime guard for fake replay data vs production-only real flow."""
    raw = os.environ.get("MODE") or os.environ.get("Mode") or "demo"
    mode = raw.strip().lower()
    return mode if mode in VALID_RUNTIME_MODES else "demo"


def get_oracle_mode() -> str:
    raw = os.environ.get("ORACLE_MODE") or ("recompute" if is_production_mode() else "replay")
    mode = raw.strip().lower()
    return mode if mode in VALID_ORACLE_MODES else "replay"


def is_demo_mode() -> bool:
    return get_runtime_mode() == "demo"


def is_devnet_mode() -> bool:
    return get_runtime_mode() == "devnet"


def is_production_mode() -> bool:
    return get_runtime_mode() == "production"


def allow_synthetic_market_data() -> bool:
    return is_demo_mode() or is_devnet_mode()


def allow_fake_order_flow() -> bool:
    return is_demo_mode() or is_devnet_mode()


def get_cors_origins():
    raw = os.environ.get("CORS_ORIGINS", "*").strip()
    if not raw or raw == "*":
        return "*"
    return [part.strip() for part in raw.split(",") if part.strip()]


def solana_explorer_tx_url(signature: str, cluster: str | None = None) -> str:
    c = cluster or os.environ.get("SOLANA_CLUSTER", "devnet")
    if c in {"mainnet", "mainnet-beta"}:
        return f"https://explorer.solana.com/tx/{signature}"
    if c == "localnet":
        return f"https://explorer.solana.com/tx/{signature}?cluster=custom"
    return f"https://explorer.solana.com/tx/{signature}?cluster={c}"


def get_privy_config() -> dict[str, str | None]:
    return {
        "app_id": os.environ.get("PRIVY_APP_ID"),
        "app_secret": os.environ.get("PRIVY_APP_SECRET"),
    }


def get_database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    root = Path(__file__).resolve().parents[1]
    return f"sqlite:///{root / 'var' / 'heatwave.db'}"


def get_csv_path() -> Path:
    p = os.environ.get("CSV_PATH")
    if p:
        return Path(p)
    repo = Path(__file__).resolve().parents[3]
    return repo / "data" / "clavicular_hourly_social_oracle_data_with_ohlcv_2025-04-01_to_2026-03-31.csv"


def get_rain_csv_path() -> Path:
    """Optional Sophie Rain social oracle CSV (same schema as CLAV OHLCV file when present)."""
    p = os.environ.get("RAIN_SOCIAL_ORACLE_CSV")
    if p:
        return Path(p)
    repo = Path(__file__).resolve().parents[3]
    return repo / "data" / "sophie_rain_hourly_social_oracle_data_with_ohlcv.csv"


def get_instagram_graph_config() -> dict[str, str | None]:
    return {
        "access_token": os.environ.get("INSTAGRAM_GRAPH_ACCESS_TOKEN"),
        "business_account_id": os.environ.get("INSTAGRAM_BUSINESS_ACCOUNT_ID"),
        "username": os.environ.get("RAIN_INSTAGRAM_USERNAME", "sophieraiin"),
        "api_version": os.environ.get("INSTAGRAM_GRAPH_VERSION", "v20.0"),
    }


def get_x_api_config() -> dict[str, str | None]:
    return {
        "bearer_token": os.environ.get("X_BEARER_TOKEN"),
        "username": os.environ.get("RAIN_X_USERNAME", "sophieraiin"),
    }


def get_scraper_user_agents() -> list[str]:
    raw = os.environ.get("SCRAPER_USER_AGENTS")
    if raw:
        return [x.strip() for x in raw.split(",") if x.strip()]
    return [
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    ]


def get_scraper_timeout_seconds() -> float:
    return float(os.environ.get("SCRAPER_TIMEOUT_SECONDS", "12"))


def get_nitter_instances() -> list[str]:
    raw = os.environ.get("NITTER_INSTANCES", "https://nitter.net,https://nitter.poast.org,https://nitter.privacydev.net")
    return [x.strip().rstrip("/") for x in raw.split(",") if x.strip()]


def get_apify_token() -> str | None:
    return os.environ.get("APIFY_TOKEN")


def get_rolling_posts_lookback() -> int:
    return int(os.environ.get("ROLLING_POSTS_LOOKBACK", "12"))


def get_tiktok_apify_actor() -> str:
    return os.environ.get("TIKTOK_APIFY_ACTOR", "clockworks~tiktok-scraper")


def get_youtube_api_key() -> str | None:
    return os.environ.get("YOUTUBE_API_KEY")


def get_scrapingbee_api_key() -> str | None:
    return os.environ.get("SCRAPINGBEE_API_KEY")


def get_scraperapi_api_key() -> str | None:
    return os.environ.get("SCRAPERAPI_API_KEY")


def get_x_nitter_enabled() -> bool:
    raw = os.environ.get("X_NITTER_ENABLED", "false").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def get_creator_daily_budget(provider: str) -> int:
    """Per-creator per-day request budget for paid providers. 0 means no cap."""
    key = f"BUDGET_DAILY_{provider.upper().replace('-', '_').replace('~', '_')}"
    raw = os.environ.get(key) or os.environ.get("BUDGET_DAILY_DEFAULT", "0")
    try:
        return int(raw)
    except ValueError:
        return 0


def get_solana_publisher_config() -> dict[str, str | None]:
    return {
        "rpc_url": os.environ.get("SOLANA_RPC_URL", "https://api.devnet.solana.com"),
        "cluster": os.environ.get("SOLANA_CLUSTER", "devnet"),
        "program_id": os.environ.get("HEATWAVE_PROGRAM_ID"),
        "publisher_keypair_path": os.environ.get("SOLANA_PUBLISHER_KEYPAIR"),
        "publisher_secret_b58": os.environ.get("SOLANA_PUBLISHER_SECRET_B58"),
        "enabled": os.environ.get("ONCHAIN_PUBLISHER_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"},
    }
