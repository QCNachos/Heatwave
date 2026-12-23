"""Single-worker collection. No public request can trigger provider traffic."""
from __future__ import annotations

import logging
import time
from datetime import UTC, date, datetime, timedelta
from email.utils import parsedate_to_datetime

import requests

from heatwave.attention import ARTICLES, DAYS, AttentionCache, source_url
from heatwave.db import session_scope

LOG = logging.getLogger(__name__)
USER_AGENT = f"HeatwaveCreatorMetricsBot/1.0 (https://github.com/QCNachos/Heatwave) python-requests/{requests.__version__}"


class Cooldown(Exception):
    """Stop the entire batch on throttling instead of retrying each article."""

    def __init__(self, value: str | None):
        try:
            delay = int(value or "60")
        except ValueError:
            try:
                delay = (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                delay = 60
        self.seconds = max(60, delay)
        super().__init__(f"Retry after {self.seconds}s")


def _get(http: requests.Session, url: str, **params) -> dict:
    for attempt in range(2):
        try:
            response = http.get(url, params=params, timeout=(5, 12), allow_redirects=False)
            if response.status_code == 429 or (response.status_code == 503 and "Retry-After" in response.headers):
                raise Cooldown(response.headers.get("Retry-After"))
            if attempt or response.status_code not in {500, 502, 503, 504}:
                response.raise_for_status()
                if response.status_code != 200:
                    raise ValueError("unexpected HTTP status")
                data = response.json()
                if not isinstance(data, dict):
                    raise ValueError("unexpected response")
                return data
        except (requests.Timeout, requests.ConnectionError):
            if attempt:
                raise
        time.sleep(2)
    raise RuntimeError("unreachable")


def _titles(http: requests.Session) -> dict[int, str]:
    data = _get(
        http, "https://en.wikipedia.org/w/api.php", action="query", format="json",
        formatversion=2, prop="info", pageids="|".join(str(page) for page, _ in ARTICLES.values()),
    )
    return {
        p["pageid"]: p["title"].replace(" ", "_")
        for p in data["query"]["pages"]
        if p.get("ns") == 0 and "redirect" not in p and "missing" not in p and isinstance(p.get("title"), str)
    }


def _parse(data: dict, article: str, end: date) -> dict:
    """Validate the whole sequence before replacing any cached observations."""
    rows = data["items"]
    if not isinstance(rows, list) or not 2 <= len(rows) <= DAYS + 1:
        raise ValueError("invalid series length")
    expected = dict(project="en.wikipedia", article=article, access="all-access", agent="user", granularity="daily")
    values = []
    previous = None
    for row in rows:
        if not isinstance(row, dict) or any(row.get(k) != v for k, v in expected.items()):
            raise ValueError("article or scope mismatch")
        stamp, views = row["timestamp"], row["views"]
        if not isinstance(stamp, str) or len(stamp) != 10 or not stamp.endswith("00"):
            raise ValueError("invalid timestamp")
        day = datetime.strptime(stamp, "%Y%m%d%H").date()
        if not end - timedelta(days=DAYS) <= day <= end:
            raise ValueError("out of range")
        if previous and day != previous + timedelta(days=1):
            raise ValueError("duplicate or missing day")
        if type(views) is not int or not 0 <= views <= 1_000_000_000:
            raise ValueError("invalid count")
        previous = day
        values.append(views)
    values = values[-DAYS:]
    return {
        "article": article,
        "start": (previous - timedelta(days=len(values) - 1)).isoformat(),
        "views": values,
        "updatedAt": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def _last(snapshot: dict) -> date:
    return date.fromisoformat(snapshot["start"]) + timedelta(days=len(snapshot["views"]) - 1)


def _store(symbol: str, snapshot: dict | None, error: str | None) -> None:
    with session_scope() as session:
        row = session.get(AttentionCache, symbol)
        if not row:
            row = AttentionCache(symbol=symbol)
            session.add(row)
        if snapshot:
            prior = row.snapshot
            if prior and prior["article"] == snapshot["article"]:
                if _last(snapshot) < _last(prior):
                    error = "regressed_series"
                elif len(snapshot["views"]) < len(prior["views"]):
                    # A truncated response should not erase usable chart history.
                    error = "truncated_series"
            if not error:
                row.snapshot = snapshot
        row.checked_at = datetime.now(UTC).isoformat(timespec="seconds")
        row.error = error
        if error:
            LOG.warning("%s attention refresh: %s", symbol, error)


def refresh() -> float:
    """Return the minimum wait before another batch, including provider backoff."""
    end = datetime.now(UTC).date() - timedelta(days=1)
    wait = 0
    with requests.Session() as http:
        http.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            titles = _titles(http)
        except Cooldown as exc:
            titles, wait = {}, exc.seconds
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            titles = {}
        for symbol, (page_id, article) in ARTICLES.items():
            snapshot = error = None
            if wait:
                error = "rate_limited"
            elif not titles:
                error = "identity_check_failed"
            elif titles.get(page_id) != article:
                error = "title_changed"
            else:
                url = source_url(article, end - timedelta(days=DAYS), end)
                try:
                    snapshot = _parse(_get(http, url), article, end)
                except Cooldown as exc:
                    error, wait = "rate_limited", exc.seconds
                except requests.RequestException:
                    error = "source_error"
                except (ValueError, KeyError, TypeError):
                    error = "invalid_payload"
            _store(symbol, snapshot, error)
    return wait
