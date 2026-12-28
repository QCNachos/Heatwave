"""Mastodon.social hashtag activity, not creator posts or network-wide reach.

The public Tag API provides aggregate counts without access to posts or profiles.
https://docs.joinmastodon.org/methods/tags/#get
"""
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
import json
import math
import re

import requests

TAGS = {
    "MRBEAST": "mrbeast", "KAI": "kaicenat", "ISHOW": "ishowspeed",
    "RAIN": "sophierain", "CLAV": "clavicular", "ALIX": "alixearle",
    "BRECKIE": "breckiehill", "LIVVY": "livvydunne", "NARA": "narasmith",
    "ADIN": "adinross", "MIKAYLA": "mikaylanogueira", "CHARLI": "charlidamelio",
    "ADDISON": "addisonrae", "EMMA": "emmachamberlain", "LOGAN": "loganpaul",
    "JAKE": "jakepaul", "BELLA": "bellapoarch", "DIXIE": "dixiedamelio",
    "KSI": "ksi", "DUKE": "dukedennis",
}
_API = "https://mastodon.social/api/v1/tags/"
_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "HeatwaveCreatorMetrics/1.0 (https://github.com/QCNachos/Heatwave)",
}


class TagFeedError(Exception):
    def __init__(self, reason: str, retry_after: int = 0):
        super().__init__(reason)
        self.reason = reason
        self.retry_after = retry_after


def _backoff(headers, now: datetime) -> int:
    delays = [60]
    retry = headers.get("Retry-After", "").strip()
    try:
        if re.fullmatch(r"[0-9]{1,10}", retry):
            delays.append(int(retry))
        elif retry:
            delays.append(math.ceil((parsedate_to_datetime(retry) - now).total_seconds()))
    except (TypeError, ValueError, OverflowError):
        pass
    if reset := headers.get("X-RateLimit-Reset"):
        try:
            delays.append(math.ceil((datetime.fromisoformat(reset) - now).total_seconds()))
        except (TypeError, ValueError, OverflowError):
            pass
    return max(delays)


def _number(value) -> int:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,12}", value):
        raise TagFeedError("invalid_payload")
    return int(value)


def _parse(payload, tag: str, now: datetime) -> list[dict]:
    if not isinstance(payload, dict) or str(payload.get("name")).lower() != tag:
        raise TagFeedError("tag_mismatch")
    # Unknown tags can return HTTP 200, an empty id, and seven zero rows.
    if not payload.get("id"):
        raise TagFeedError("tag_unavailable")
    if not re.fullmatch(r"[1-9][0-9]{0,19}", str(payload["id"])):
        raise TagFeedError("invalid_payload")
    history = payload.get("history")
    if not isinstance(history, list) or len(history) != 7:
        raise TagFeedError("incomplete_history")
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    expected = {int((midnight - timedelta(days=i)).timestamp()): i for i in range(7)}
    days = []
    for row in history:
        if not isinstance(row, dict):
            raise TagFeedError("invalid_payload")
        offset = expected.pop(_number(row.get("day")), None)
        if offset is None:
            raise TagFeedError("invalid_window")
        if offset == 0:
            continue  # Today's open bucket would distort day-over-day comparisons.
        uses, accounts = _number(row.get("uses")), _number(row.get("accounts"))
        if accounts > uses or bool(accounts) != bool(uses):
            raise TagFeedError("inconsistent_counts")
        days.append({"date": (midnight.date() - timedelta(days=offset)).isoformat(),
                     "uses": uses, "accounts": accounts})
    return sorted(days, key=lambda item: item["date"])


def fetch_tag(symbol: str, http=None) -> dict:
    """Make one bounded request. The caller handles server-wide cooldowns."""
    tag = TAGS.get(symbol)
    if not tag:
        raise TagFeedError("unmapped")
    url = _API + tag
    try:
        with (http or requests).get(url, headers=_HEADERS, timeout=(5, 10),
                                      allow_redirects=False, stream=True) as response:
            status = response.status_code
            now = datetime.now(UTC)
            if status == 429 or (status == 503 and "Retry-After" in response.headers):
                raise TagFeedError("rate_limited", _backoff(response.headers, now))
            if status in (404, 410):
                raise TagFeedError("tag_unavailable")
            if status != 200:
                raise TagFeedError("source_error")
            if response.headers.get("Content-Type", "").partition(";")[0].strip() != "application/json":
                raise TagFeedError("invalid_payload")
            body = bytearray()
            for chunk in response.iter_content(8192):
                body.extend(chunk)
                if len(body) > 32768:
                    raise TagFeedError("oversize")
            days = _parse(json.loads(body), tag, now)
    except requests.RequestException:
        raise TagFeedError("source_error") from None
    except (ValueError, RecursionError):
        raise TagFeedError("invalid_payload") from None
    return {"tag": tag, "sourceUrl": url, "observedAt": now.isoformat(timespec="seconds"), "days": days}
