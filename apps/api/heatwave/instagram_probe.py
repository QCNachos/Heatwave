"""Private Facebook Login Business Discovery check. One named target, one page."""
import re
from datetime import UTC, datetime, timedelta

from heatwave.probe_http import ProbeError, counter, numeric_id, read_json


def read_instagram(http, token: str, account_id: str, username: str, expected_id: str | None = None):
    handle = username.removeprefix("@").lower()
    if not re.fullmatch(r"[a-z0-9_][a-z0-9._]{0,29}", handle):
        raise ProbeError("invalid_handle")
    if expected_id:
        expected_id = numeric_id(expected_id)
    fields = (f"business_discovery.username({handle})"
              "{id,username,followers_count,media_count,media.limit(12)"
              "{id,media_product_type,timestamp,view_count,like_count,comments_count}}")
    result = read_json(http, "GET", f"https://graph.facebook.com/v27.0/{numeric_id(account_id)}",
                       token, params={"fields": fields})
    target = result.get("business_discovery")
    if not isinstance(target, dict):
        raise ProbeError("discovery_unavailable")
    found = numeric_id(target.get("id"))
    if str(target.get("username")).lower() != handle or (expected_id and expected_id != found):
        raise ProbeError("identity_mismatch")
    now = datetime.now(UTC)
    rows = target.get("media")
    if not isinstance(rows, dict) or not isinstance(rows.get("data"), list) or len(rows["data"]) > 12:
        raise ProbeError("missing_or_invalid_media")
    seen = set()
    media = []
    for row in rows["data"]:
        if not isinstance(row, dict):
            raise ProbeError("invalid_media")
        key = numeric_id(row.get("id"))
        if key in seen:
            raise ProbeError("duplicate_media")
        seen.add(key)
        try:
            at = datetime.fromisoformat(row["timestamp"])
            if not at.tzinfo or at > now + timedelta(minutes=1):
                raise ValueError()
        except (ValueError, TypeError, KeyError, OverflowError):
            raise ProbeError("invalid_date") from None
        kind = row.get("media_product_type")
        if kind not in ("FEED", "STORY", "REELS", "AD"):
            raise ProbeError("unknown_media_type")
        media.append(dict(id=key, type=kind, publishedAt=at.astimezone(UTC).isoformat(),
                          reelViews=counter(row.get("view_count")) if kind == "REELS" else None,
                          likes=counter(row.get("like_count")), comments=counter(row.get("comments_count"))))
    return dict(platform="instagram", observedAt=now.isoformat(timespec="seconds"),
                username=handle, accountId=found, pinned=bool(expected_id), media=media,
                followers=counter(target.get("followers_count")), mediaCount=counter(target.get("media_count")),
                reelViewsIncludePaid=True, reelViewsMayIncludeFacebook=True)
