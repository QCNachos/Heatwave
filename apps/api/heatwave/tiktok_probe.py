"""Private, read-only TikTok Display API check for one consenting creator.

Requires a reviewed integration and a creator token with user.info.basic,
user.info.stats, and video.list. Pin the app-specific open_id independently
during enrollment. Counts are snapshots, not daily totals. No token storage.
https://developers.tiktok.com/docs/en/display-api-get-started
"""
from datetime import UTC, datetime

from heatwave.probe_http import ProbeError, counter, numeric_id, read_json

_USER = "https://open.tiktokapis.com/v2/user/info/"
_VIDEOS = "https://open.tiktokapis.com/v2/video/list/"
_MAX_VIDEOS = 20


def _data(response: dict) -> dict:
    # TikTok can signal an API error inside a successful HTTP response.
    error, data = response.get("error"), response.get("data")
    if not isinstance(error, dict) or not isinstance(data, dict):
        raise ProbeError("invalid_response")
    if error.get("code") != "ok":
        raise ProbeError("tiktok_api_error")
    return data


def _published(raw, now: datetime) -> str | None:
    if raw is None:
        return None
    # create_time uses Unix seconds, unlike the millisecond page cursor.
    if type(raw) is not int or not 0 < raw <= now.timestamp() + 300:
        raise ProbeError("invalid_timestamp")
    return datetime.fromtimestamp(raw, UTC).isoformat()


def read_tiktok(http, token: str, expected_open_id: str) -> dict:
    """Check account binding before reading the first page of public videos."""
    if not isinstance(expected_open_id, str) or not expected_open_id.strip():
        raise ProbeError("missing_open_id")
    if not isinstance(token, str) or not token.strip():
        raise ProbeError("missing_token")

    data = _data(read_json(
        http, "GET", _USER, token,
        params={"fields": "open_id,follower_count,following_count,likes_count,video_count"},
    ))
    user = data.get("user")
    if not isinstance(user, dict) or user.get("open_id") != expected_open_id:
        raise ProbeError("account_mismatch")
    account = {
        "followers": counter(user.get("follower_count")),
        "following": counter(user.get("following_count")),
        "likes": counter(user.get("likes_count")),
        "videos": counter(user.get("video_count")),
    }

    page = _data(read_json(
        http, "POST", _VIDEOS, token,
        params={"fields": "id,create_time,view_count,like_count,comment_count,share_count"},
        body={"max_count": _MAX_VIDEOS},
    ))
    rows, more = page.get("videos"), page.get("has_more")
    if not isinstance(rows, list) or len(rows) > _MAX_VIDEOS or type(more) is not bool:
        raise ProbeError("invalid_response")

    now = datetime.now(UTC)
    videos, seen = [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ProbeError("invalid_response")
        vid = numeric_id(row.get("id"))
        if vid in seen:
            raise ProbeError("duplicate_video")
        seen.add(vid)
        videos.append({
            "id": vid,
            "publishedAt": _published(row.get("create_time"), now),
            "views": counter(row.get("view_count")),
            "likes": counter(row.get("like_count")),
            "comments": counter(row.get("comment_count")),
            "shares": counter(row.get("share_count")),
        })
    return {
        "platform": "tiktok", "observedAt": now.isoformat(timespec="seconds"),
        "account": account, "videos": videos, "hasMore": more,
    }
