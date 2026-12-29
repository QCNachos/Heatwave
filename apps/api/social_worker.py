"""Collect public tags and optional video metrics with one shared schedule."""
import argparse
from datetime import datetime
import logging
import os
import time

import requests
from sqlalchemy import select, update

from heatwave.db import session_scope
from heatwave.discussion import SOURCES, QUERIES, FeedError, fetch_sample
from heatwave.social import community_enabled, INTERVALS, MAX_AGE, SocialCache, init_social, youtube_mode
from heatwave.tag_feed import TAGS, TagFeedError, fetch_tag
from heatwave.video_feed import CHANNELS, PILOT_CHANNELS, VideoFeedError, fetch_channel, with_history


def _fetch(provider, symbol, mode, http):
    if provider in SOURCES:
        return fetch_sample(provider, symbol, http)
    if provider == "mastodon":
        return fetch_tag(symbol, http)
    key = os.getenv("YOUTUBE_API_KEY", "").strip() if mode == "data_api" else None
    if key == "":
        raise VideoFeedError("missing_key", 3600)
    return fetch_channel(symbol, http, api_key=key)


def refresh_provider(provider, http, pause=time.sleep):
    mode = youtube_mode() if provider == "youtube" else "public"
    identities = QUERIES if provider in SOURCES else TAGS if provider == "mastodon" else CHANNELS
    if provider == "youtube" and os.getenv("HEATWAVE_COHORT") == "on" and mode == "atom":
        identities = {**CHANNELS, **PILOT_CHANNELS}
    now = int(time.time())
    due = set(identities)
    blocked = 0
    failed = False
    with session_scope() as session:
        for row in session.scalars(select(SocialCache).where(SocialCache.provider == provider)):
            if row.symbol not in identities or mode == "off" or row.mode != mode:
                session.delete(row)
                continue
            if row.snapshot:
                seen = datetime.fromisoformat(row.snapshot["observedAt"]).timestamp()
                if now - seen >= MAX_AGE or seen > now:
                    row.snapshot = None
            blocked = max(blocked, row.cooldown)
            if now < row.due:
                due.discard(row.symbol)
                failed |= bool(row.error)
    if mode == "off":
        return True
    if blocked > now:
        return False
    for symbol in identities:
        if symbol not in due:
            continue
        error, delay, data = None, 0, None
        for attempt in range(2):
            try:
                data = _fetch(provider, symbol, mode, http)
                break
            except (TagFeedError, VideoFeedError, FeedError) as exc:
                if not attempt and not exc.retry_after and exc.reason == "source_error":
                    pause(2)
                    continue
                error, delay = exc.reason, min(max(0, exc.retry_after), 86400 * 365)
                logging.warning("%s %s %s", provider, symbol, error)
                break
        now = int(time.time())
        with session_scope() as session:
            row = session.get(SocialCache, (provider, symbol))
            if not row:
                row = SocialCache(provider=provider, symbol=symbol, mode=mode)
                session.add(row)
            # A provider-wide authorization denial revokes access to every
            # previous result in the same mode, including those not yet due.
            if error in ("missing_key", "access_denied"):
                session.execute(update(SocialCache).where(
                    SocialCache.provider == provider, SocialCache.mode == mode,
                ).values(snapshot=None, error=error, due=now + delay))
            row.checked, row.error = now, error
            row.cooldown = now + delay if delay else 0
            row.due = now + (max(delay, 3600 if provider in SOURCES else 300) if error else INTERVALS[provider])
            if data:
                row.snapshot = with_history(row.snapshot, data) if provider == "youtube" else data
                if provider == "mastodon":
                    # Refresh shortly after the UTC cutoff, even on a late first run.
                    row.due = min(row.due, (now // 86400 + 1) * 86400 + 120)
            elif error not in ("source_error", "rate_limited", "stale_response", "invalid_window"):
                row.snapshot = None
        failed |= bool(error)
        if delay:
            return False
        pause(1.1 if provider in SOURCES else 0.4)
    return not failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Run due checks and exit")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    init_social()
    providers = INTERVALS if community_enabled() else ("youtube",)
    with requests.Session() as http:
        while True:
            results = {provider: refresh_provider(provider, http) for provider in providers}
            if args.once:
                logging.info("Refresh status %s", results)
                return int(not all(results.values()))
            time.sleep(60)


if __name__ == "__main__":
    raise SystemExit(main())
