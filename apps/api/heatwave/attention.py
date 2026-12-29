"""Read-only creator interest from English Wikipedia, independent of settlement.

Pageview data is CC0: https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html
The bundled snapshot is for inspection while the first refresh is pending.
"""
from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

from flask import Blueprint, jsonify
from sqlalchemy import JSON, String, select
from sqlalchemy.orm import Mapped, mapped_column

from heatwave.creator_registry import CREATORS
from heatwave.db import session_scope
from heatwave.models import Base

bp = Blueprint("attention", __name__, url_prefix="/api")
NAMES = {creator.symbol: creator.name for creator in CREATORS}
NAMES.update(CLAV="Clavicular", MIKAYLA="Mikayla Nogueira")

# Pin both the creator page ID and canonical title. Reject renames/redirects
# pending manual review. E.g. Corinna Kopf redirects to someone else's page.
ARTICLES = {
    "MRBEAST": (58920328, "MrBeast"),
    "KAI": (72139091, "Kai_Cenat"),
    "ISHOW": (70281973, "IShowSpeed"),
    "RAIN": (77649903, "Sophie_Rain"),
    "CLAV": (82131475, "Clavicular_(influencer)"),
    "ALIX": (74584114, "Alix_Earle"),
    "BRECKIE": (84621385, "Breckie_Hill"),
    "LIVVY": (67453823, "Livvy_Dunne"),
    "NARA": (76315243, "Nara_Smith"),
    "ADIN": (67500462, "Adin_Ross"),
    "MIKAYLA": (67798643, "Mikayla_Nogueira"),
    "CHARLI": (62810909, "Charli_D'Amelio"),
    "ADDISON": (63440118, "Addison_Rae"),
    "EMMA": (60599980, "Emma_Chamberlain"),
    "LOGAN": (50654292, "Logan_Paul"),
    "JAKE": (51021695, "Jake_Paul"),
    "BELLA": (65268313, "Bella_Poarch"),
    "DIXIE": (63467640, "Dixie_D'Amelio"),
    "KSI": (41312749, "KSI"),
    "DUKE": (74981016, "Duke_Dennis"),
}
DAYS = 90
SNAPSHOT = Path(__file__).with_name("attention_snapshot.json")


class AttentionCache(Base):
    __tablename__ = "attention_cache"

    symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    checked_at: Mapped[str] = mapped_column(String(32))
    error: Mapped[str | None] = mapped_column(String(40), nullable=True)


def source_url(article: str, start: date, end: date) -> str:
    return (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"en.wikipedia/all-access/user/{quote(article, safe='')}/daily/{start:%Y%m%d}00/{end:%Y%m%d}00"
    )


@lru_cache(maxsize=1)
def _bundled() -> dict:
    try:
        return json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _market(symbol: str, cached: AttentionCache | None, now: datetime) -> dict:
    _, article = ARTICLES[symbol]
    snapshot = cached.snapshot if cached else None
    reason = cached.error if cached else None
    if not snapshot or snapshot["article"] != article:
        snapshot = _bundled().get(symbol)
        reason = reason or "archive"
    if not snapshot or snapshot["article"] != article:
        snapshot = None

    series = []
    updated_at = as_of = latest = change = None
    if snapshot:
        start = date.fromisoformat(snapshot["start"])
        values = snapshot["views"]
        end = start + timedelta(days=len(values) - 1)
        series = [
            {"date": (start + timedelta(days=i)).isoformat(), "views": v}
            for i, v in enumerate(values)
        ]
        as_of, latest, updated_at = end.isoformat(), values[-1], snapshot["updatedAt"]
        if len(values) >= 2 and values[-2] > 0:
            change = round((latest - values[-2]) * 100 / values[-2], 2)
        if (now.date() - end).days not in (1, 2):
            reason = reason or "publication_delay"
        elapsed = now - datetime.fromisoformat(updated_at)
        if elapsed < timedelta(0) or elapsed > timedelta(hours=12):
            reason = reason or "worker_idle"
    else:
        start, end = now.date() - timedelta(days=DAYS), now.date() - timedelta(days=1)

    return {
        "symbol": symbol,
        "name": NAMES[symbol],
        "article": article,
        "sourceUrl": source_url(article, start, end),
        "status": ("stale" if reason else "fresh") if series else "unavailable",
        "staleReason": reason,
        "checkedAt": cached.checked_at if cached else None,
        "updatedAt": updated_at,
        "asOf": as_of,
        "views": latest,
        "changePct": change,
        "series": series,
    }


def attention_feed() -> dict:
    now = datetime.now(UTC)
    with session_scope() as session:
        rows = {row.symbol: row for row in session.scalars(select(AttentionCache))}
        markets = [_market(symbol, rows.get(symbol), now) for symbol in ARTICLES]
    return {
        "markets": markets,
        "updatedAt": max((m["updatedAt"] for m in markets if m["updatedAt"]), default=None),
    }


@bp.get("/attention")
def attention():
    response = jsonify(attention_feed())
    response.cache_control.public = True
    response.cache_control.max_age = 60
    return response
