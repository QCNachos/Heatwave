"""Private Facebook Page analytics for a consenting Page administrator.

Use a Page token issued to someone with ANALYZE, read_insights and
pages_read_engagement. Meta also requires pages_show_list for Page discovery.
The Page must have at least 100 likes. Most metrics refresh daily.
https://developers.facebook.com/docs/graph-api/reference/insights
"""
from datetime import UTC, datetime, timedelta

from heatwave.probe_http import ProbeError, counter, numeric_id, read_json

_GRAPH = "https://graph.facebook.com/v27.0"
_METRICS = {
    "page_media_view": "mediaViews",
    "page_total_media_view_unique": "uniqueMediaViewers",
    # Video metrics count 3s plays (near-completion on shorter videos).
    # These cannot be used to split the all-content media view total.
    "page_video_views_paid": "paidVideoViews3s",
    "page_video_views_organic": "organicVideoViews3s",
}


def _end_time(raw) -> datetime:
    try:
        end = datetime.fromisoformat(raw)
    except (ValueError, TypeError, OverflowError):
        raise ProbeError("invalid_timestamp") from None
    if end.tzinfo is None:
        raise ProbeError("invalid_timestamp")
    return end


def read_facebook(http, token: str, page_id: str) -> dict:
    """Read one week of reported daily buckets without following pagination URLs."""
    page_id = numeric_id(page_id)
    if not isinstance(token, str) or not token.strip():
        raise ProbeError("missing_token")
    until = datetime.now(UTC).replace(microsecond=0)
    since = until - timedelta(days=7)
    payload = read_json(
        http, "GET", f"{_GRAPH}/{page_id}/insights", token,
        params={"metric": ",".join(_METRICS), "period": "day",
                "since": int(since.timestamp()), "until": int(until.timestamp())},
    )
    if "error" in payload:
        raise ProbeError("facebook_api_error")
    data = payload.get("data")
    if not isinstance(data, list) or len(data) > len(_METRICS):
        raise ProbeError("invalid_response")

    days, seen = {}, set()
    for series in data:
        if not isinstance(series, dict) or series.get("period") != "day":
            raise ProbeError("invalid_response")
        name, values = series.get("name"), series.get("values")
        if not isinstance(name, str) or name not in _METRICS or name in seen:
            raise ProbeError("invalid_metric")
        if series.get("id") != f"{page_id}/insights/{name}/day":
            raise ProbeError("account_mismatch")
        if not isinstance(values, list) or len(values) > 9:
            raise ProbeError("invalid_response")
        seen.add(name)
        field = _METRICS[name]
        for point in values:
            if not isinstance(point, dict):
                raise ProbeError("invalid_response")
            # Retain Meta's actual end times, including timezone and DST shifts.
            # An open reporting bucket can have an end time in the future.
            end = _end_time(point.get("end_time"))
            if not since < end <= until:
                continue
            row = days.setdefault(end, {})
            if field in row:
                raise ProbeError("duplicate_point")
            row[field] = counter(point.get("value"))

    if not any(v is not None for row in days.values() for v in row.values()):
        raise ProbeError("no_insights")
    return {
        "platform": "facebook", "pageId": page_id,
        "observedAt": until.isoformat(), "period": "day",
        "since": since.isoformat(), "until": until.isoformat(),
        "mediaViewsIncludeAds": True, "uniqueViewersEstimated": True,
        "days": [{"endTime": end.isoformat(), **dict.fromkeys(_METRICS.values()), **row}
                 for end, row in sorted(days.items())],
    }
