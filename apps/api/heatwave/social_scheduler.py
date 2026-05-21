from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.config import get_x_nitter_enabled
from heatwave.creator_registry import all_creators, get_creator
from heatwave.engagement_rolling import record_post_metrics, rolling_window
from heatwave.models import SocialRawSnapshot
from heatwave.social_budget import consume as budget_consume, has_budget
from heatwave.social_ingestion.base import SocialSnapshot, missing
from heatwave.social_ingestion.consensus import median_consensus
from heatwave.social_ingestion.instagram_apify import fetch_instagram_apify_snapshot
from heatwave.social_ingestion.instagram_proxy import fetch_instagram_proxy_snapshot
from heatwave.social_ingestion.instagram_public_html import fetch_instagram_public_snapshot
from heatwave.social_ingestion.instagram_recent_posts_html import fetch_instagram_post_metrics
from heatwave.social_ingestion.tiktok_apify import fetch_tiktok_apify_snapshot
from heatwave.social_ingestion.tiktok_public_html import fetch_tiktok_public_snapshot
from heatwave.social_ingestion.x_apify import fetch_x_apify_snapshot
from heatwave.social_ingestion.x_nitter import fetch_x_nitter_snapshot
from heatwave.social_ingestion.http import call_with_retry
from heatwave.social_ingestion.youtube_data_api import fetch_youtube_snapshot

REFRESH_COOLDOWN_MINUTES = 12

ProviderFn = Callable[[], SocialSnapshot]


def _utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def latest_raw_snapshot(session: Session, platform: str, market_symbol: str = "RAIN") -> SocialRawSnapshot | None:
    return session.scalars(
        select(SocialRawSnapshot)
        .where(
            SocialRawSnapshot.market_symbol == market_symbol,
            SocialRawSnapshot.platform == platform,
        )
        .order_by(SocialRawSnapshot.timestamp_utc.desc())
        .limit(1)
    ).first()


def should_refresh(session: Session, platform: str, market_symbol: str = "RAIN") -> bool:
    row = latest_raw_snapshot(session, platform, market_symbol)
    if row is None:
        return True
    age = datetime.now(timezone.utc) - _utc(row.timestamp_utc)
    return age >= timedelta(minutes=REFRESH_COOLDOWN_MINUTES)


def raw_to_snapshot(row: SocialRawSnapshot) -> SocialSnapshot:
    raw = json.loads(row.raw_json or "{}")
    return SocialSnapshot(
        platform=row.platform,
        status=row.status,
        timestamp_utc=_utc(row.timestamp_utc),
        followers=row.followers,
        posts_1h=row.posts_15m,
        likes_1h=row.likes_15m,
        comments_1h=row.comments_15m,
        mentions_1h=row.mentions_15m,
        views_1h=float((raw.get("rolling_1h") or {}).get("views") or raw.get("views_1h") or 0.0)
        if isinstance(raw, dict)
        else 0.0,
        engagement_rate=row.engagement_rate,
        source=raw.get("source") if isinstance(raw, dict) else None,
        source_confidence=float(raw.get("source_confidence") or 1.0) if isinstance(raw, dict) else 1.0,
        error=raw.get("error") if isinstance(raw, dict) else None,
        raw=raw if isinstance(raw, dict) else {},
    )


def store_raw_snapshot(session: Session, snapshot: SocialSnapshot, market_symbol: str = "RAIN") -> SocialRawSnapshot:
    raw_payload = snapshot.to_dict()
    raw_payload["source"] = snapshot.source
    raw_payload["source_confidence"] = snapshot.source_confidence
    row = SocialRawSnapshot(
        market_symbol=market_symbol,
        platform=snapshot.platform,
        timestamp_utc=snapshot.timestamp_utc,
        status=snapshot.status,
        followers=snapshot.followers,
        posts_15m=snapshot.posts_1h,
        likes_15m=snapshot.likes_1h,
        comments_15m=snapshot.comments_1h,
        mentions_15m=snapshot.mentions_1h,
        engagement_rate=snapshot.engagement_rate,
        raw_json=json.dumps(raw_payload, default=str),
    )
    session.add(row)
    session.flush()
    return row


def _record_posts_from_snapshot(session: Session, symbol: str, snapshot: SocialSnapshot) -> None:
    raw = snapshot.raw or {}
    observed_at = _utc(snapshot.timestamp_utc)
    for item in raw.get("post_metrics") or []:
        post_id = str(item.get("post_id") or "")
        if not post_id:
            continue
        record_post_metrics(
            session,
            symbol,
            snapshot.platform,
            post_id,
            observed_at,
            likes=float(item.get("likes") or 0.0),
            comments=float(item.get("comments") or 0.0),
            views=float(item.get("views") or 0.0),
            retweets=float(item.get("retweets") or 0.0),
            raw=item,
        )


def _apply_rolling_engagement(session: Session, symbol: str, snapshot: SocialSnapshot) -> SocialSnapshot:
    _record_posts_from_snapshot(session, symbol, snapshot)
    window_1h = rolling_window(session, symbol, snapshot.platform, "1h")
    snapshot.likes_1h = window_1h["likes"]
    snapshot.comments_1h = window_1h["comments"]
    snapshot.views_1h = window_1h["views"]
    snapshot.mentions_1h = window_1h["retweets"]
    raw = dict(snapshot.raw or {})
    raw["rolling_1h"] = window_1h
    raw["rolling_24h"] = rolling_window(session, symbol, snapshot.platform, "24h")
    snapshot.raw = raw
    return snapshot


def _instagram_with_posts(username: str) -> SocialSnapshot:
    snap = fetch_instagram_public_snapshot(username)
    if snap.status == "ok":
        slugs = (snap.raw or {}).get("post_slugs") or []
        post_metrics = fetch_instagram_post_metrics(slugs)
        raw = dict(snap.raw or {})
        raw["post_metrics"] = post_metrics
        snap.raw = raw
    return snap


def _instagram_proxy_with_posts(username: str) -> SocialSnapshot:
    snap = fetch_instagram_proxy_snapshot(username)
    if snap.status == "ok":
        slugs = (snap.raw or {}).get("post_slugs") or []
        post_metrics = fetch_instagram_post_metrics(slugs)
        raw = dict(snap.raw or {})
        raw["post_metrics"] = post_metrics
        snap.raw = raw
    return snap


def _instagram_providers(username: str) -> list[tuple[str, ProviderFn]]:
    return [
        ("instagram_public_html", lambda: _instagram_with_posts(username)),
        ("instagram_proxy", lambda: _instagram_proxy_with_posts(username)),
        ("instagram_apify", lambda: fetch_instagram_apify_snapshot(username)),
    ]


def _x_providers(username: str) -> list[tuple[str, ProviderFn]]:
    providers: list[tuple[str, ProviderFn]] = [
        ("x_apify", lambda: fetch_x_apify_snapshot(username)),
    ]
    if get_x_nitter_enabled():
        providers.append(("x_nitter_pool", lambda: fetch_x_nitter_snapshot(username)))
    return providers


def _tiktok_providers(handle: str) -> list[tuple[str, ProviderFn]]:
    return [
        ("tiktok_public_html", lambda: fetch_tiktok_public_snapshot(handle)),
        ("tiktok_apify", lambda: fetch_tiktok_apify_snapshot(handle)),
    ]


def _youtube_providers(channel_id: str | None, handle: str | None) -> list[tuple[str, ProviderFn]]:
    return [
        ("youtube_data_api_v3", lambda: fetch_youtube_snapshot(channel_id, handle)),
    ]


def _run_providers(
    session: Session,
    symbol: str,
    platform: str,
    providers: list[tuple[str, ProviderFn]],
) -> SocialSnapshot:
    snapshots: list[SocialSnapshot] = []
    for name, fn in providers:
        if not has_budget(session, symbol, platform, name):
            snapshots.append(missing(platform, "budget_exhausted", f"daily cap reached for {name}"))
            continue
        try:
            snap = call_with_retry(fn, max_attempts=3, base_delay_sec=1.0)
        except Exception as exc:
            snap = missing(platform, "provider_exception", f"{name}: {exc}")
        budget_consume(session, symbol, platform, name)
        snapshots.append(snap)
    return median_consensus(platform, snapshots)


def refresh_creator_sources(session: Session, symbol: str) -> list[SocialSnapshot]:
    creator = get_creator(symbol)
    if creator is None:
        return []
    out: list[SocialSnapshot] = []

    def handle_platform(platform: str, providers: list[tuple[str, ProviderFn]]) -> None:
        if not providers:
            return
        if should_refresh(session, platform, creator.symbol):
            snap = _run_providers(session, creator.symbol, platform, providers)
            if snap.status == "ok":
                snap = _apply_rolling_engagement(session, creator.symbol, snap)
            out.append(raw_to_snapshot(store_raw_snapshot(session, snap, creator.symbol)))
        else:
            cached = latest_raw_snapshot(session, platform, creator.symbol)
            if cached:
                out.append(raw_to_snapshot(cached))

    if creator.instagram:
        handle_platform("instagram", _instagram_providers(creator.instagram))
    if creator.x:
        handle_platform("x", _x_providers(creator.x))
    if creator.tiktok:
        handle_platform("tiktok", _tiktok_providers(creator.tiktok))
    if creator.youtube_channel_id or creator.youtube_handle:
        handle_platform(
            "youtube",
            _youtube_providers(creator.youtube_channel_id, creator.youtube_handle),
        )
    return out


def refresh_all_due(session: Session) -> dict[str, int]:
    refreshed = 0
    skipped = 0
    creators = all_creators()
    bucket_size = max(1, 900 // max(len(creators), 1))
    second_in_bucket = int(datetime.now(timezone.utc).timestamp()) % 900
    for idx, creator in enumerate(creators):
        if second_in_bucket < idx * bucket_size:
            skipped += len(creator.platforms_configured())
            continue
        platforms = creator.platforms_configured()
        before = sum(0 if should_refresh(session, p, creator.symbol) else 1 for p in platforms)
        refresh_creator_sources(session, creator.symbol)
        after = sum(0 if should_refresh(session, p, creator.symbol) else 1 for p in platforms)
        refreshed += max(0, after - before)
        skipped += before
    return {"refreshed": refreshed, "skipped": skipped}


def refresh_rain_sources(session: Session) -> list[SocialSnapshot]:
    return refresh_creator_sources(session, "RAIN")
