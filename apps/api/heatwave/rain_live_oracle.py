from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.config import allow_synthetic_market_data, is_demo_mode, solana_explorer_tx_url
from heatwave.creator_registry import get_creator
from heatwave.market_candle_builder import generate_demo_market_candles, get_market_candles
from heatwave.models import SocialOracleSnapshot
from heatwave.social_ingestion.base import SocialSnapshot
from heatwave.social_scheduler import refresh_creator_sources, refresh_rain_sources

BASE_PRICE = 428.75
REFERENCE_FOLLOWERS = 8_000_000.0
REFERENCE_ENGAGEMENT_1H = 150_000.0
MAX_PUBLISH_RETRIES = 5
PUBLISH_RETRY_BASE_SEC = 30


SOURCE_WEIGHTS = {"instagram": 0.4, "x": 0.2, "tiktok": 0.25, "youtube": 0.15}


def _demo_snapshots(now: datetime) -> list[SocialSnapshot]:
    bucket = _bucket_15m(now)
    phase = (int(bucket.timestamp()) // 900) % 96
    wave = math.sin((phase / 96.0) * math.tau)
    burst = max(0.0, math.sin((phase / 24.0) * math.tau))
    return [
        SocialSnapshot(
            platform="instagram",
            status="ok",
            timestamp_utc=now,
            followers=5_350_000 + 18_000 * wave,
            posts_1h=1.0 + (1.0 if burst > 0.75 else 0.0),
            likes_1h=82_000 + 18_000 * burst,
            comments_1h=6_200 + 1_300 * burst,
            engagement_rate=0.016 + 0.002 * burst,
            source="demo_mode",
            raw={"source": "demo_mode"},
        ),
        SocialSnapshot(
            platform="x",
            status="ok",
            timestamp_utc=now,
            followers=1_180_000 + 7_000 * wave,
            posts_1h=2.0,
            likes_1h=18_000 + 7_000 * burst,
            comments_1h=1_400 + 350 * burst,
            mentions_1h=3_200 + 1_100 * burst,
            engagement_rate=0.019 + 0.003 * burst,
            source="demo_mode",
            raw={"source": "demo_mode"},
        ),
        SocialSnapshot(
            platform="tiktok",
            status="ok",
            timestamp_utc=now,
            followers=3_900_000 + 22_000 * wave,
            posts_1h=0.5 + (1.0 if burst > 0.6 else 0.0),
            likes_1h=210_000 + 95_000 * burst,
            comments_1h=12_400 + 4_200 * burst,
            views_1h=1_800_000 + 700_000 * burst,
            engagement_rate=0.034 + 0.004 * burst,
            source="demo_mode",
            raw={"source": "demo_mode"},
        ),
        SocialSnapshot(
            platform="youtube",
            status="ok",
            timestamp_utc=now,
            followers=820_000 + 3_500 * wave,
            posts_1h=0.05,
            likes_1h=14_000 + 5_000 * burst,
            comments_1h=900 + 250 * burst,
            views_1h=320_000 + 110_000 * burst,
            engagement_rate=0.022 + 0.002 * burst,
            source="demo_mode",
            raw={"source": "demo_mode"},
        ),
    ]


def _score_snapshots(snapshots: list[SocialSnapshot]) -> dict[str, float]:
    ok = [s for s in snapshots if s.status == "ok"]
    followers_total = sum(s.followers for s in ok)
    engagement_1h = sum(s.engagement_1h + (s.views_1h * 0.05) for s in ok)
    total_weight = sum(SOURCE_WEIGHTS.values()) or 1.0
    confidence = (
        sum(SOURCE_WEIGHTS.get(s.platform, 0.0) * s.source_confidence for s in ok)
        / total_weight
    )
    follower_score = min(1.8, math.log10(max(followers_total, 1)) / math.log10(REFERENCE_FOLLOWERS))
    engagement_score = min(2.0, engagement_1h / REFERENCE_ENGAGEMENT_1H)
    level_score = 100.0 * follower_score
    momentum_score = 100.0 * engagement_score
    normalized = max(0.0, min(100.0, (0.72 * level_score) + (0.28 * momentum_score)))
    fair = BASE_PRICE * (0.55 + normalized / 100.0) * max(confidence, 0.35)
    mark = fair * (1.0 + min(0.02, max(-0.02, (momentum_score - 100.0) / 10_000.0)))
    return {
        "confidence": confidence,
        "followers_total": followers_total,
        "engagement_1h": engagement_1h,
        "level_score": level_score,
        "momentum_score": momentum_score,
        "normalized_popularity_score": normalized,
        "fair_price_usd": fair,
        "mark_price_usd": mark,
    }


def _bucket_15m(dt: datetime) -> datetime:
    aware = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    aware = aware.astimezone(timezone.utc)
    minute = (aware.minute // 15) * 15
    return aware.replace(minute=minute, second=0, microsecond=0)


def _existing_print(session: Session, bucket: datetime, symbol: str = "RAIN") -> SocialOracleSnapshot | None:
    end = bucket + timedelta(minutes=15)
    return session.scalars(
        select(SocialOracleSnapshot)
        .where(
            SocialOracleSnapshot.market_symbol == symbol.upper(),
            SocialOracleSnapshot.timestamp_utc >= bucket,
            SocialOracleSnapshot.timestamp_utc < end,
        )
        .order_by(SocialOracleSnapshot.timestamp_utc.desc())
        .limit(1)
    ).first()


def refresh_rain_oracle(session: Session) -> dict[str, Any]:
    return refresh_social_oracle(session, "RAIN")


def refresh_social_oracle(session: Session, symbol: str) -> dict[str, Any]:
    symbol = symbol.upper()
    now = datetime.now(timezone.utc)
    bucket = _bucket_15m(now)
    existing = _existing_print(session, bucket, symbol)
    if existing is not None:
        if is_demo_mode() and existing.confidence > 0:
            generate_demo_market_candles(session, existing, now, force_next=True)
        public = snapshot_to_public(existing, session=session)
        public["cached"] = True
        public["nextRefreshEligibleUtc"] = (bucket + timedelta(minutes=15)).isoformat()
        return public

    snapshots = refresh_creator_sources(session, symbol)
    if symbol == "RAIN" and is_demo_mode() and not any(s.status == "ok" for s in snapshots):
        snapshots = _demo_snapshots(now)
    score = _score_snapshots(snapshots)
    raw = {s.platform: s.to_dict() for s in snapshots}
    row = SocialOracleSnapshot(
        market_symbol=symbol,
        timestamp_utc=bucket,
        instagram_status=raw.get("instagram", {}).get("status", "not_configured"),
        x_status=raw.get("x", {}).get("status", "not_configured"),
        tiktok_status=raw.get("tiktok", {}).get("status", "not_configured"),
        youtube_status=raw.get("youtube", {}).get("status", "not_configured"),
        confidence=score["confidence"],
        fair_price_usd=score["fair_price_usd"],
        mark_price_usd=score["mark_price_usd"],
        level_score=score["level_score"],
        momentum_score=score["momentum_score"],
        normalized_popularity_score=score["normalized_popularity_score"],
        followers_total=score["followers_total"],
        engagement_1h=score["engagement_1h"],
        raw_json=json.dumps(raw, default=str),
    )
    session.add(row)
    session.flush()
    candles_created = (
        generate_demo_market_candles(session, row, now, force_next=True)
        if row.confidence > 0 and is_demo_mode()
        else 0
    )
    publish_result = _maybe_publish_onchain(session, row)
    public = snapshot_to_public(row, session=session)
    public["candlesCreated"] = candles_created
    public["nextRefreshEligibleUtc"] = (bucket + timedelta(minutes=15)).isoformat()
    if publish_result is not None:
        public["onchainPublish"] = publish_result
    return public


def _schedule_publish_retry(row: SocialOracleSnapshot) -> None:
    row.tx_retry_count = int(row.tx_retry_count or 0) + 1
    if row.tx_retry_count >= MAX_PUBLISH_RETRIES:
        row.tx_status = "failed"
        row.tx_next_retry_at = None
        return
    delay = PUBLISH_RETRY_BASE_SEC * (2 ** (row.tx_retry_count - 1))
    row.tx_status = "retry_pending"
    row.tx_next_retry_at = datetime.now(timezone.utc) + timedelta(seconds=delay)


def _apply_publish_result(row: SocialOracleSnapshot, result: dict[str, Any]) -> dict[str, Any]:
    status = result.get("status")
    row.tx_signature = result.get("signature")
    row.tx_status = status
    row.tx_error = result.get("error")
    if status == "submitted":
        row.tx_retry_count = 0
        row.tx_next_retry_at = None
    elif status == "disabled":
        row.tx_retry_count = 0
        row.tx_next_retry_at = None
    else:
        _schedule_publish_retry(row)
    return result


def _maybe_publish_onchain(session: Session, row: SocialOracleSnapshot) -> dict[str, Any] | None:
    """Publish snapshot to Solana if publisher configured. Best-effort, never blocks."""
    try:
        from heatwave.onchain_publisher import publish_snapshot, publisher_enabled

        if not publisher_enabled():
            return None
        result = publish_snapshot(row)
        _apply_publish_result(row, result)
        session.flush()
        return result
    except Exception as exc:
        row.tx_error = str(exc)
        _schedule_publish_retry(row)
        session.flush()
        return {"status": "error", "error": str(exc)}


def process_publish_retries(session: Session, limit: int = 10) -> dict[str, int]:
    """Retry failed on-chain oracle publishes whose backoff window has elapsed."""
    from heatwave.onchain_publisher import publish_snapshot, publisher_enabled

    if not publisher_enabled():
        return {"attempted": 0, "succeeded": 0, "failed": 0}

    now = datetime.now(timezone.utc)
    rows = list(
        session.scalars(
            select(SocialOracleSnapshot)
            .where(
                SocialOracleSnapshot.tx_status.in_(("error", "retry_pending")),
                SocialOracleSnapshot.tx_retry_count < MAX_PUBLISH_RETRIES,
            )
            .order_by(SocialOracleSnapshot.timestamp_utc.desc())
            .limit(limit * 3)
        )
    )
    attempted = succeeded = failed = 0
    for row in rows:
        if attempted >= limit:
            break
        next_at = row.tx_next_retry_at
        if next_at is not None:
            na = next_at if next_at.tzinfo else next_at.replace(tzinfo=timezone.utc)
            if na > now:
                continue
        attempted += 1
        try:
            result = publish_snapshot(row)
            _apply_publish_result(row, result)
            if result.get("status") == "submitted":
                succeeded += 1
            else:
                failed += 1
        except Exception as exc:
            row.tx_error = str(exc)
            _schedule_publish_retry(row)
            failed += 1
    session.flush()
    return {"attempted": attempted, "succeeded": succeeded, "failed": failed}


def latest_rain_snapshot(session: Session) -> SocialOracleSnapshot | None:
    return latest_social_snapshot(session, "RAIN")


def latest_social_snapshot(session: Session, symbol: str) -> SocialOracleSnapshot | None:
    return session.scalars(
        select(SocialOracleSnapshot)
        .where(SocialOracleSnapshot.market_symbol == symbol.upper())
        .order_by(SocialOracleSnapshot.timestamp_utc.desc())
        .limit(1)
    ).first()


def rain_live_candles(session: Session, interval: str, max_bars: int = 500) -> list[dict[str, Any]]:
    return get_market_candles(session, "RAIN", interval, max_bars)


PLATFORMS = ("instagram", "x", "tiktok", "youtube")


def _enrich_sources_with_fetch_meta(session: Session, symbol: str, sources: dict[str, Any]) -> dict[str, Any]:
    from heatwave.models import SocialRawSnapshot
    from heatwave.social_scheduler import REFRESH_COOLDOWN_MINUTES, latest_raw_snapshot

    symbol = symbol.upper()
    now = datetime.now(timezone.utc)
    out: dict[str, Any] = {}
    for platform in PLATFORMS:
        src = dict(sources.get(platform) or {})
        latest = latest_raw_snapshot(session, platform, symbol)
        if latest is not None:
            ts = latest.timestamp_utc.replace(tzinfo=timezone.utc)
            src["lastAttemptedAt"] = ts.isoformat()
            raw = json.loads(latest.raw_json or "{}")
            if latest.status == "ok":
                src["lastSuccessAt"] = ts.isoformat()
            else:
                last_ok = session.scalars(
                    select(SocialRawSnapshot)
                    .where(
                        SocialRawSnapshot.market_symbol == symbol,
                        SocialRawSnapshot.platform == platform,
                        SocialRawSnapshot.status == "ok",
                    )
                    .order_by(SocialRawSnapshot.timestamp_utc.desc())
                    .limit(1)
                ).first()
                if last_ok is not None:
                    src["lastSuccessAt"] = last_ok.timestamp_utc.replace(tzinfo=timezone.utc).isoformat()
                err = raw.get("error") if isinstance(raw, dict) else None
                if err:
                    src["error"] = err
            age_sec = (now - ts).total_seconds()
            if age_sec < REFRESH_COOLDOWN_MINUTES * 60:
                eligible = ts + timedelta(minutes=REFRESH_COOLDOWN_MINUTES)
                src["nextRefreshEligibleUtc"] = eligible.isoformat()
                src["retryInSec"] = max(0, int((eligible - now).total_seconds()))
        out[platform] = src
    return out


def snapshot_to_public(row: SocialOracleSnapshot | None, session: Session | None = None) -> dict[str, Any]:
    if row is None:
        return {
            "symbol": "RAIN",
            "oracleStatus": "missing_live_snapshot",
            "dataMode": "missing",
            "lastFreshSec": None,
            "confidence": 0.0,
            "sources": {p: {"status": "not_refreshed"} for p in PLATFORMS},
        }
    raw = json.loads(row.raw_json or "{}")
    demo_mode = any(
        isinstance(src, dict)
        and ((src.get("raw") or {}).get("source") == "demo_mode" or src.get("source") == "demo_mode")
        for src in raw.values()
    )
    if row.confidence >= 0.95:
        oracle_status = "live"
    elif row.confidence > 0:
        oracle_status = "partial"
    else:
        oracle_status = "missing_credentials"
    if demo_mode:
        oracle_status = "demo_synthetic"
    ts = row.timestamp_utc.replace(tzinfo=timezone.utc)
    age_sec = max(0.0, (datetime.now(timezone.utc) - ts).total_seconds())
    sources: dict[str, Any] = {}
    for platform in PLATFORMS:
        if platform in raw:
            sources[platform] = raw[platform]
        else:
            stored_status = getattr(row, f"{platform}_status", None) or "not_configured"
            sources[platform] = {"status": stored_status}
    coverage_live = sum(1 for src in sources.values() if isinstance(src, dict) and src.get("status") == "ok")
    if session is not None:
        sources = _enrich_sources_with_fetch_meta(session, row.market_symbol, sources)
    return {
        "symbol": row.market_symbol,
        "name": get_creator(row.market_symbol).name if get_creator(row.market_symbol) else row.market_symbol,
        "oracleStatus": oracle_status,
        "dataMode": "demo" if demo_mode else ("live" if oracle_status in {"live", "partial"} else "missing"),
        "lastFreshSec": age_sec,
        "timestampUtc": ts.isoformat(),
        "nextRefreshEligibleUtc": (ts + timedelta(minutes=15)).isoformat(),
        "confidence": row.confidence,
        "fairPriceUsd": row.fair_price_usd,
        "markPriceUsd": row.mark_price_usd,
        "levelScore": row.level_score,
        "momentumScore": row.momentum_score,
        "normalizedPopularityScore": row.normalized_popularity_score,
        "followersTotal": row.followers_total,
        "engagement1h": row.engagement_1h,
        "platformsLive": coverage_live,
        "platformsTotal": len(PLATFORMS),
        "sources": sources,
        "txSignature": row.tx_signature,
        "txStatus": row.tx_status,
        "txRetryCount": int(row.tx_retry_count or 0),
        "explorerUrl": solana_explorer_tx_url(row.tx_signature) if row.tx_signature else None,
    }


def rain_live_status(session: Session) -> dict[str, Any]:
    return snapshot_to_public(latest_rain_snapshot(session), session=session)


def social_oracle_status(session: Session, symbol: str) -> dict[str, Any]:
    row = latest_social_snapshot(session, symbol)
    if row is None:
        creator = get_creator(symbol)
        return {
            "symbol": symbol.upper(),
            "name": creator.name if creator else symbol.upper(),
            "oracleStatus": "missing_live_snapshot",
            "confidence": 0.0,
            "sources": {p: {"status": "not_refreshed"} for p in PLATFORMS},
        }
    return snapshot_to_public(row, session=session)


def platform_history(session: Session, symbol: str, platform: str, limit: int = 250) -> dict[str, Any]:
    from heatwave.models import SocialRawSnapshot

    symbol = symbol.upper()
    platform = platform.lower()
    points: list[dict[str, Any]] = []
    raw_rows = list(
        session.scalars(
            select(SocialRawSnapshot)
            .where(SocialRawSnapshot.market_symbol == symbol, SocialRawSnapshot.platform == platform)
            .order_by(SocialRawSnapshot.timestamp_utc.asc())
            .limit(limit)
        )
    )
    for row in raw_rows:
        raw = json.loads(row.raw_json or "{}")
        views = float(raw.get("views_1h") or (raw.get("rolling_1h") or {}).get("views") or 0.0)
        likes = float(raw.get("likes_1h") or row.likes_15m or 0.0)
        comments = float(raw.get("comments_1h") or row.comments_15m or 0.0)
        mentions = float(raw.get("mentions_1h") or row.mentions_15m or 0.0)
        points.append(
            {
                "time": int(row.timestamp_utc.replace(tzinfo=timezone.utc).timestamp()),
                "timestampUtc": row.timestamp_utc.replace(tzinfo=timezone.utc).isoformat(),
                "followers": row.followers,
                "engagement": likes + comments + mentions + (views * 0.05),
                "views": views,
                "likes": likes,
                "comments": comments,
                "mentions": mentions,
                "source": raw.get("source"),
                "status": row.status,
            }
        )
    if not points:
        oracle_rows = list(
            session.scalars(
                select(SocialOracleSnapshot)
                .where(SocialOracleSnapshot.market_symbol == symbol)
                .order_by(SocialOracleSnapshot.timestamp_utc.asc())
                .limit(limit)
            )
        )
        for row in oracle_rows:
            raw = json.loads(row.raw_json or "{}")
            src = raw.get(platform)
            if not isinstance(src, dict):
                continue
            followers = float(src.get("followers") or 0.0)
            views = float(src.get("views_1h") or 0.0)
            likes = float(src.get("likes_1h") or 0.0)
            comments = float(src.get("comments_1h") or 0.0)
            mentions = float(src.get("mentions_1h") or 0.0)
            points.append(
                {
                    "time": int(row.timestamp_utc.replace(tzinfo=timezone.utc).timestamp()),
                    "timestampUtc": row.timestamp_utc.replace(tzinfo=timezone.utc).isoformat(),
                    "followers": followers,
                    "engagement": likes + comments + mentions + (views * 0.05),
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "mentions": mentions,
                    "source": src.get("source") or (src.get("raw") or {}).get("source"),
                    "status": src.get("status"),
                }
            )
    return {"symbol": symbol, "platform": platform, "points": points[-limit:]}

