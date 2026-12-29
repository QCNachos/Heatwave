"""Bounded requests for the private, one-shot operator checks only."""
import json
import re
from urllib.parse import urlsplit

import requests


class ProbeError(Exception):
    """Safe local error code. Never echo a remote body, token, URL or exception."""


def numeric_id(raw) -> str:
    if not re.fullmatch(r"[1-9][0-9]{0,24}", str(raw)):
        raise ProbeError("invalid_id")
    return str(raw)


def counter(raw) -> int | None:
    if raw is None:
        return None
    if type(raw) not in (str, int) or not re.fullmatch(r"(0|[1-9][0-9]{0,15})", str(raw)):
        raise ProbeError("invalid_count")
    return int(raw)


def read_json(http, method, url, token, *, params, body=None):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc not in {"graph.facebook.com", "open.tiktokapis.com"}
            or parsed.query or parsed.fragment or method not in ("GET", "POST")):
        raise ProbeError("invalid_endpoint")
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise ProbeError("missing_or_invalid_token")
    try:
        with http.request(method, url, params=params, json=body, stream=True,
                          headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
                          allow_redirects=False, timeout=(4, 12)) as response:
            if response.status_code in (401, 403):
                raise ProbeError("access_denied")
            if response.status_code == 429:
                raise ProbeError("rate_limited")
            if response.status_code != 200:
                raise ProbeError("provider_rejected_request")
            payload = bytearray()
            for chunk in response.iter_content(16384):
                payload.extend(chunk)
                if len(payload) > 512 * 1024:
                    raise ProbeError("response_too_large")
        result = json.loads(payload)
        if not isinstance(result, dict):
            raise ProbeError("invalid_response")
        return result
    except requests.RequestException:
        raise ProbeError("network_error") from None
    except (ValueError, RecursionError, OverflowError):
        raise ProbeError("invalid_response") from None
