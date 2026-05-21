from __future__ import annotations

import random
import time
from typing import Callable, TypeVar

import requests

from heatwave.config import (
    get_scraperapi_api_key,
    get_scraper_timeout_seconds,
    get_scraper_user_agents,
    get_scrapingbee_api_key,
)

T = TypeVar("T")

_TRANSIENT_STATUS = {429, 502, 503, 504}


def _is_transient(exc: Exception) -> bool:
    if isinstance(exc, requests.Timeout):
        return True
    if isinstance(exc, requests.ConnectionError):
        return True
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return exc.response.status_code in _TRANSIENT_STATUS
    return False


def call_with_retry(fn: Callable[[], T], *, max_attempts: int = 3, base_delay_sec: float = 1.0) -> T:
    """Retry callable on transient HTTP/network failures with exponential backoff."""
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if attempt >= max_attempts - 1 or not _is_transient(exc):
                raise
            time.sleep(base_delay_sec * (2**attempt))
    assert last_exc is not None
    raise last_exc


def _headers() -> dict[str, str]:
    return {
        "User-Agent": random.choice(get_scraper_user_agents()),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }


def get_public_html(url: str) -> str:
    def _fetch() -> str:
        res = requests.get(url, headers=_headers(), timeout=get_scraper_timeout_seconds())
        res.raise_for_status()
        return res.text

    return call_with_retry(_fetch)


def get_via_scrapingbee(url: str, render_js: bool = False) -> str:
    key = get_scrapingbee_api_key()
    if not key:
        raise RuntimeError("SCRAPINGBEE_API_KEY not set.")
    res = requests.get(
        "https://app.scrapingbee.com/api/v1/",
        params={
            "api_key": key,
            "url": url,
            "render_js": "true" if render_js else "false",
            "premium_proxy": "true",
            "country_code": "us",
        },
        timeout=max(get_scraper_timeout_seconds(), 30.0),
    )
    res.raise_for_status()
    return res.text


def get_via_scraperapi(url: str, render_js: bool = False) -> str:
    key = get_scraperapi_api_key()
    if not key:
        raise RuntimeError("SCRAPERAPI_API_KEY not set.")
    res = requests.get(
        "https://api.scraperapi.com/",
        params={
            "api_key": key,
            "url": url,
            "render": "true" if render_js else "false",
            "country_code": "us",
        },
        timeout=max(get_scraper_timeout_seconds(), 30.0),
    )
    res.raise_for_status()
    return res.text


def get_html_with_proxy_fallback(url: str, render_js: bool = False) -> tuple[str, str]:
    """Try direct → ScrapingBee → ScraperAPI. Returns (html, source_label)."""
    try:
        return get_public_html(url), "direct"
    except Exception as direct_exc:
        if get_scrapingbee_api_key():
            try:
                return get_via_scrapingbee(url, render_js=render_js), "scrapingbee"
            except Exception:
                pass
        if get_scraperapi_api_key():
            try:
                return get_via_scraperapi(url, render_js=render_js), "scraperapi"
            except Exception:
                pass
        raise direct_exc
