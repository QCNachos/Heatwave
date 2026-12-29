"""Bounded, keyless public search samples. A mention is never a creator upload."""
from collections import Counter
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
import json
import re
from urllib.parse import urlencode

import requests

from heatwave.attention import ARTICLES, NAMES
from heatwave.sky_feed import mentions

SOURCES = {
    "dailymotion": "https://api.dailymotion.com/videos",
    "peertube": "https://sepiasearch.org/api/v1/search/videos",
    "lemmy": "https://lemmy.world/api/v3/search",
    "hackernews": "https://hn.algolia.com/api/v1/search_by_date",
}
LIMITS = dict(dailymotion=50, peertube=20, lemmy=20, hackernews=40)
WINDOW = 90
QUERIES = {s: NAMES[s] for s in ARTICLES}


class FeedError(Exception):
    def __init__(self, reason="invalid_payload", retry_after=0):
        self.reason, self.retry_after = reason, retry_after
        super().__init__(reason)


def read(http, url, *, limit=1_000_000, as_text=False, max_age=3600):
    try:
        with http.get(url, allow_redirects=False, timeout=(4, 10), stream=True,
                      headers={"User-Agent": "Heatwave/1.0 (https://github.com/QCNachos/Heatwave)"}) as r:
            if r.status_code == 429 or (r.status_code == 503 and "Retry-After" in r.headers):
                raw = r.headers.get("Retry-After", "")
                try:
                    delay = int(raw) if raw.isdigit() else int(parsedate_to_datetime(raw).timestamp() - datetime.now(UTC).timestamp())
                except (TypeError, ValueError, OverflowError):
                    delay = 600
                raise FeedError("rate_limited", max(delay, 300))
            if r.status_code in (401,403):
                raise FeedError("access_restricted", 21600)
            if r.status_code != 200:
                raise FeedError("source_error")
            if "Date" in r.headers:
                sent = parsedate_to_datetime(r.headers["Date"])
                if not sent.tzinfo or not -120 <= (datetime.now(UTC)-sent).total_seconds() <= max_age:
                    raise FeedError("stale_response")
            if int(r.headers.get("Age", "0")) > max_age:
                raise FeedError("stale_response")
            body = bytearray()
            for chunk in r.iter_content(16384):
                body.extend(chunk)
                if len(body) > limit:
                    raise FeedError("response_too_large")
            if as_text:
                return body.decode("utf-8").strip()
            return json.loads(body)
    except requests.RequestException:
        raise FeedError("source_error") from None
    except (ValueError, TypeError, OverflowError, RecursionError):
        raise FeedError() from None


def search_url(source, symbol):
    term, size = QUERIES[symbol], LIMITS[source]
    params = {
        "dailymotion": dict(search=f'"{term}"', sort="recent", fields="id,title,created_time,explicit",
                            limit=size, family_filter=1),
        "peertube": dict(search=f'"{term}"', count=size, nsfw="false", sort="-publishedAt"),
        "lemmy": dict(q=term, type_="Posts", sort="New", limit=size),
        "hackernews": dict(query=term, hitsPerPage=size),
    }
    return SOURCES[source] + "?" + urlencode(params[source])


def number(value):
    if value is not None and (type(value) is not int or not 0 <= value < 10**15):
        raise FeedError("invalid_count")
    return value


def _item(source, row):
    if not isinstance(row, dict):
        raise FeedError()
    if source == "dailymotion":
        if type(row.get("explicit")) is not bool:
            raise FeedError()
        if row["explicit"]:
            return None
        # Deprecated views_* fields are deliberately excluded.
        return row["id"], row["title"], row["created_time"], {}
    if source == "peertube":
        if type(row.get("nsfw")) is not bool or type(row.get("privacy",{}).get("id")) is not int:
            raise FeedError()
        if row["nsfw"] or row["privacy"]["id"] != 1:
            return None
        return row["uuid"], row["name"], row["publishedAt"], {
            k: number(row.get(k)) for k in ("views", "likes", "comments")}
    if source == "lemmy":
        post, community = row["post"], row["community"]
        flags = [obj.get(k) for obj in (post,community) for k in ("removed","deleted","nsfw")]
        if any(type(flag) is not bool for flag in flags):
            raise FeedError()
        if any(flags):
            return None
        if post["id"] != row["counts"]["post_id"]:
            raise FeedError("post_mismatch")
        return str(post["id"]), post["name"], post["published"], {"comments": number(row["counts"]["comments"])}
    if not isinstance(row.get("_tags"),list):
        raise FeedError()
    if "comment" in row["_tags"]:
        text = row.get("comment_text")
        if not text:
            return None
        text = unescape(re.sub(r"<[^>]*>", " ", text))
    elif "story" in row["_tags"]:
        text = row["title"]
    else:
        return None
    return row["objectID"], text, row["created_at"], {}


def sample(source, symbol, payload, now):
    key = {"dailymotion":"list","lemmy":"posts","peertube":"data","hackernews":"hits"}[source]
    rows = payload[key]
    if not isinstance(rows, list) or len(rows) > LIMITS[source]:
        raise FeedError()
    if source == "dailymotion" and payload.get("explicit") is not False:
        raise FeedError("unsafe_search")
    if source == "lemmy" and payload.get("type_") != "Posts":
        raise FeedError()
    start = now - timedelta(days=WINDOW)
    seen, matches = set(), []
    for row in rows:
        item = _item(source, row)
        if item is None:
            continue
        uid, title, raw, counts = item
        pattern = {"dailymotion":r"[a-zA-Z0-9]{1,22}", "peertube":r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"}.get(source, r"[1-9][0-9]{0,19}")
        if not re.fullmatch(pattern,uid) or not isinstance(title,str):
            raise FeedError()
        at = datetime.fromtimestamp(raw,UTC) if type(raw) is int else datetime.fromisoformat(raw)
        if not at.tzinfo:
            raise FeedError("invalid_time")
        if uid in seen or not start <= at <= now or symbol not in mentions(title):
            continue
        seen.add(uid)
        matches.append(dict(id=uid, publishedAt=at.astimezone(UTC).isoformat(timespec="seconds"), **counts))
    matches.sort(key=lambda r:r["publishedAt"],reverse=True)
    days = Counter(m["publishedAt"][:10] for m in matches)
    return dict(query=QUERIES[symbol], observedAt=now.isoformat(timespec="seconds"),
                sourceUrl=search_url(source,symbol), count=len(matches), examined=len(rows),
                limit=LIMITS[source], windowDays=WINDOW, latest=matches[:3], days=dict(sorted(days.items())))


def fetch_sample(source, symbol, http):
    data = read(http,search_url(source,symbol))
    try:
        return sample(source,symbol,data,datetime.now(UTC))
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError, OSError):
        raise FeedError() from None
