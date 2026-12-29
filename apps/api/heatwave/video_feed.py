"""Pinned YouTube channels. Public video counters are cumulative, never trade prices.

The documented Data API needs a server-side key. The optional syndication reader
depends on Atom extensions that may disappear. Only enable it with permission
for the intended use. A Data API error must never trigger a switch to Atom.
"""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

import requests

# Reviewed 2026-12-28. Evidence for each ID is its YouTube channel page
# (sourceUrl) and the listed Wikidata P2397, or the verified handle for
# Nara Smith and Adin Live. Do not guess by display name or fuzzy search.
CHANNELS = {
    "MRBEAST": "UCX6OQ3DkcsbYNE6H8uQQuVA",  # https://www.wikidata.org/wiki/Q57618112#P2397
    "KAI": "UCoEmptob-eEGKk18c2VplJg",      # https://www.wikidata.org/wiki/Q113818347#P2397
    "ISHOW": "UCWsDFcIhY2DBi3GB5uykGXA",    # https://www.wikidata.org/wiki/Q114834007#P2397
    "ALIX": "UCT_CSXR_a20b1_fR6VMjp_A",     # https://www.wikidata.org/wiki/Q121422393#P2397
    "LIVVY": "UCuGaFRa5tT37nuiR4yI_PUA",    # https://www.wikidata.org/wiki/Q94035353#P2397
    "NARA": "UCVymdBNgq4dr9MpTbIe5aTQ",     # https://www.youtube.com/@naraazizasmith
    "ADIN": "UCey-eDTR5J6xU6pZ2f4guoA",     # https://www.youtube.com/@AdinRoss
    "CHARLI": "UCi3OE-aN09WOcN9d2stCvPg",   # https://www.wikidata.org/wiki/Q83648587#P2397
    "ADDISON": "UCsjVdwXJydmlSLVT2zDuwpQ",  # https://www.wikidata.org/wiki/Q83739405#P2397
    "EMMA": "UC78cxCAcp7JfQPgKxYdyGrg",     # https://www.wikidata.org/wiki/Q63349606#P2397
    "LOGAN": "UCG8rbF3g2AMX70yOd8vqIZg",    # https://www.wikidata.org/wiki/Q24451685#P2397
    "JAKE": "UCcgVECVN4OKV6DH1jLkqmcA",     # https://www.wikidata.org/wiki/Q25714026#P2397
    "BELLA": "UCCY_8y1FjtOegxKB4s2bWqw",    # https://www.wikidata.org/wiki/Q104064843#P2397
    "DIXIE": "UCLOEGprmycLLbyzBj2jozLg",    # https://www.wikidata.org/wiki/Q83708517#P2397
    "KSI": "UCGmnsW623G1r-Chmo5RB4Yw",      # https://www.wikidata.org/wiki/Q16235544#P2397
    "DUKE": "UCO_RC-EuZVTkxm5e8ek1zvA",     # https://www.wikidata.org/wiki/Q124466749#P2397
}
# Additional pilot channels. Matching Twitch links on the channel pages, Dec 29 2026.
PILOT_CHANNELS = {
    "AGENT00": "UCh2aTKSbIyxpnOsbHsmV-ig",  # https://www.youtube.com/@Agent00
    "CAEDREL": "UCOFiUtKui6-x4T-J7_DgCag",  # https://www.youtube.com/@Caedrel
    "EMIRU": "UCZprw7Bxzfh2IysXNnl1S3g",  # https://www.youtube.com/@Emiru
    "EXTRAEMILY": "UCN4PUx0xlsaGTNPxgQYPjKA",  # https://www.youtube.com/@ExtraEmily
    "GAULES": "UC5ZTRH1zclthyc6b_D3m2Pw",  # https://www.youtube.com/@Gaules
    "GOTAGA": "UCCFqUJYKT97UerMmb6DM0bw",  # https://www.youtube.com/@Gotaga
    "HASANABI": "UCtoaZpBnrd0lhycxYJ4MNOQ",  # https://www.youtube.com/@HasanAbi
    "JYNXZI": "UCjiXtODGCCulmhwypZAWSag",  # https://www.youtube.com/@Jynxzi
    "NINJA": "UCAW-NpUFkMyCNrvRSSGIvDQ",  # https://www.youtube.com/@Ninja
    "PAPAPLATTE": "UCDmbhGe7-wC1a55l5ZYAZJw",  # https://www.youtube.com/@Papaplatte
    "QTCINDERELLA": "UCAaCnaGdVpNzylKpou646vw",  # https://www.youtube.com/@QTCinderella
    "THEGREFG": "UCCEmjNPpJYhGDgaEqeeA4HA",  # https://www.youtube.com/@TheGrefg
    "TRYMACS": "UC6Gc4KQ1ueDnh8x7plaAD3w",  # https://www.youtube.com/@Trymacs
    "YOURRAGEGAMING": "UCWyDCS2xtZgab_MUlhmpQZA",  # https://www.youtube.com/@YourRAGEGaming
    "ZERATOR": "UCZ_oIYI9ZNpOfWbpZxWNuRQ",  # https://www.youtube.com/@ZeratoR
    "ALANZOKA": "UCIwspRtKNszHhIhl36gREjQ",  # https://www.youtube.com/@alanzoka
    "OHNEPIXEL": "UC3ti8PjJczdDKHSwk7TESkw",  # https://www.youtube.com/@ohnePixel
    "POKIMANE": "UChXKjLEzAB1K7EZQey7Fm1Q",  # https://www.youtube.com/@pokimane
    "SHROUD": "UCoz3Kpu5lv-ALhR4h9bDvcw",  # https://www.youtube.com/@shroud
    "SUMMIT1G": "UC9XKrQI5N24RDzZA8fheEjg",  # https://www.youtube.com/@summit1g
    "TARIK": "UCTbtlMEiBfs0zZLQyJzR0Uw",  # https://www.youtube.com/@tarik
    "XQC": "UCmDTrq0LNgPodDOFZiSbsww",  # https://www.youtube.com/@xQcOW
}
_YT = "https://www.youtube.com"
_API = "https://youtube.googleapis.com/youtube/v3/"
_VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")
_NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
       "m": "http://search.yahoo.com/mrss/"}
_LIMIT = 256 * 1024


class VideoFeedError(Exception):
    """Only safe status codes may leave the provider boundary."""

    def __init__(self, reason: str, retry_after: int = 0):
        self.reason = reason
        self.retry_after = retry_after
        super().__init__(reason)


def _delay(value: str | None) -> int:
    try:
        delay = int(value or 60)
    except ValueError:
        try:
            delay = int((parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
        except (TypeError, OverflowError, ValueError):
            delay = 60
    return max(60, delay)


def _read(http, url, *, key=None, **params) -> bytes:
    headers = {"User-Agent": "Heatwave-Feed/1.0 (https://github.com/QCNachos/Heatwave)"}
    if key is not None:
        headers["X-Goog-Api-Key"] = key
    with http.get(url, params=params, headers=headers, stream=True, timeout=(4, 10),
                  allow_redirects=False) as response:
        if response.status_code == 429 or (response.status_code == 503 and "Retry-After" in response.headers):
            raise VideoFeedError("rate_limited", _delay(response.headers.get("Retry-After")))
        if response.status_code in {401, 403}:
            raise VideoFeedError("access_denied", 3600)
        if response.status_code != 200:
            raise VideoFeedError("source_error")
        if response.headers.get("Date"):
            sent = parsedate_to_datetime(response.headers["Date"])
            if not sent.tzinfo or not -120 <= (datetime.now(UTC)-sent).total_seconds() <= 3600:
                raise VideoFeedError("stale_response")
        if not 0 <= int(response.headers.get("Age", 0)) <= 3600:
            raise VideoFeedError("stale_response")
        data = bytearray()
        for chunk in response.iter_content(16384):
            data.extend(chunk)
            if len(data) > _LIMIT:
                raise VideoFeedError("response_too_large")
    return bytes(data)


def _counter(value) -> int | None:
    if value is None:
        return None
    if not isinstance(value, str) or not re.fullmatch("[0-9]{1,15}", value):
        raise VideoFeedError("invalid_counter")
    return int(value)


def _text(value) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise VideoFeedError("invalid_text")
    return value.strip()


def _video(vid, title, published, views, *, ratings=None, likes=None, comments=None) -> dict:
    stamp = datetime.fromisoformat(published)
    if not stamp.tzinfo or stamp.year < 2005 or stamp > datetime.now(UTC) + timedelta(minutes=5):
        raise VideoFeedError("invalid_timestamp")
    if not _VIDEO.fullmatch(vid):
        raise VideoFeedError("invalid_id")
    return {
        "id": vid, "title": _text(title), "url": f"{_YT}/watch?v={vid}",
        "publishedAt": stamp.astimezone(UTC).isoformat(timespec="seconds"),
        "views": _counter(views), "ratings": _counter(ratings),
        "likes": _counter(likes), "comments": _counter(comments),
    }


def _atom(cid: str, payload: bytes) -> tuple[str, list[dict]]:
    # Reject DTDs, entity declarations and alternate encodings before XML parsing.
    xml = payload.decode("utf-8")
    if "\0" in xml or "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise VideoFeedError("invalid_payload")
    feed = ET.fromstring(xml)
    channel = f"{_YT}/channel/{cid}"
    # Some public feeds omit the UC prefix in the root channelId only.
    if (feed.tag != "{" + _NS["a"] + "}feed" or
            feed.findtext("yt:channelId", namespaces=_NS) not in {cid, cid[2:]} or
            feed.findtext("a:author/a:uri", namespaces=_NS) != channel):
        raise VideoFeedError("channel_mismatch")
    videos = []
    for item in feed.findall("a:entry", _NS):
        # Artist feeds can also syndicate uploads from a label's distinct
        # channel. Only accept videos owned by the exact pinned channel.
        if item.findtext("yt:channelId", namespaces=_NS) != cid:
            continue
        if item.findtext("a:author/a:uri", namespaces=_NS) != channel:
            raise VideoFeedError("channel_mismatch")
        vid = item.findtext("yt:videoId", namespaces=_NS)
        if item.findtext("a:id", namespaces=_NS) != f"yt:video:{vid}":
            raise VideoFeedError("invalid_id")
        views = item.find("m:group/m:community/m:statistics", _NS)
        ratings = item.find("m:group/m:community/m:starRating", _NS)
        videos.append(_video(vid, item.findtext("a:title", namespaces=_NS),
                             item.findtext("a:published", namespaces=_NS),
                             views.get("views") if views is not None else None,
                             ratings=ratings.get("count") if ratings is not None else None))
    return _text(feed.findtext("a:title", namespaces=_NS)), videos


def _official(http, cid: str, key: str) -> tuple[str, list[dict]]:
    # Three list calls, no search request or per-video fanout.
    def items(resource, **params):
        data = json.loads(_read(http, _API + resource, key=key, **params))
        if not isinstance(data["items"], list) or not 1 <= len(data["items"]) <= 15:
            raise VideoFeedError("empty_or_invalid_feed")
        return data["items"]

    channels = items("channels", id=cid, part="contentDetails,snippet",
                     fields="items(id,snippet/title,contentDetails/relatedPlaylists/uploads)")
    if len(channels) != 1 or channels[0]["id"] != cid:
        raise VideoFeedError("channel_mismatch")
    channel = channels[0]
    playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    uploads = items("playlistItems", playlistId=playlist, part="contentDetails",
                    fields="items(contentDetails/videoId)", maxResults=15)
    ids = {item["contentDetails"]["videoId"] for item in uploads}
    if len(ids) != len(uploads) or not all(_VIDEO.fullmatch(v) for v in ids):
        raise VideoFeedError("invalid_id")
    details = items("videos", id=",".join(sorted(ids)), part="snippet,statistics",
                    fields="items(id,snippet(channelId,title,publishedAt),statistics(viewCount,likeCount,commentCount))")
    videos = []
    for row in details:
        snippet = row["snippet"]
        if row["id"] not in ids:
            raise VideoFeedError("invalid_id")
        if snippet["channelId"] != cid:
            continue
        stats = row.get("statistics", {})
        videos.append(_video(row["id"], snippet["title"], snippet["publishedAt"],
                             stats.get("viewCount"), likes=stats.get("likeCount"), comments=stats.get("commentCount")))
    return _text(channel["snippet"]["title"]), videos


def fetch_channel(symbol: str, http: requests.Session | None = None, *, api_key: str | None = None) -> dict:
    """One pinned creator, latest public uploads. No implicit provider fallback."""
    cid = CHANNELS.get(symbol) or PILOT_CHANNELS.get(symbol)
    if not cid:
        raise VideoFeedError("unmapped_channel")
    try:
        if api_key is None:
            payload = _read(http or requests, f"{_YT}/feeds/videos.xml", channel_id=cid)
            name, videos = _atom(cid, payload)
        elif api_key.strip():
            name, videos = _official(http or requests, cid, api_key.strip())
        else:
            raise VideoFeedError("missing_key")
        if not 1 <= len(videos) <= 15 or len({v["id"] for v in videos}) != len(videos):
            raise VideoFeedError("empty_or_invalid_feed")
        if not any(v["views"] is not None for v in videos):
            raise VideoFeedError("views_unavailable")
        return {"channelId": cid, "channelName": name, "sourceUrl": f"{_YT}/channel/{cid}",
                "observedAt": datetime.now(UTC).isoformat(timespec="seconds"),
                "videos": sorted(videos, key=lambda v: v["publishedAt"], reverse=True)}
    except requests.RequestException:
        raise VideoFeedError("source_error") from None
    except (KeyError, TypeError, ValueError, ET.ParseError, RecursionError, OverflowError, AttributeError):
        raise VideoFeedError("invalid_payload") from None


def with_history(previous, current):
    """Keep raw counters for videos still in the feed, never join on position."""
    at = int(datetime.fromisoformat(current["observedAt"]).timestamp())
    series = {}
    stamps = []
    if previous and previous["channelId"] == current["channelId"]:
        prior = int(datetime.fromisoformat(previous["observedAt"]).timestamp())
        if 0 < at - prior <= 86400:
            def basket(snapshot):
                return {(v["id"], v.get("publishedAt")) for v in snapshot["videos"]}
            if basket(previous) == basket(current):
                stamps = [t for t in previous.get("basketTimes", [prior]) if at - 86400 <= t < at]
            for upload in previous["videos"]:
                key = (upload["id"], upload.get("publishedAt"))
                history = previous.get("observations", {}).get(upload["id"], [])
                # Upgrade a pre-history cache without losing the first observation.
                if not history and upload.get("views") is not None:
                    history = [[prior, upload["views"]]]
                series[key] = [[t, n] for t, n in history if at - 86400 <= t < at]
    observations = {}
    for video in current["videos"]:
        points = series.get((video["id"], video.get("publishedAt")), [])
        if video["views"] is not None:
            points.append([at, video["views"]])
        if points:
            observations[video["id"]] = points[-25:]
    return dict(current, observations=observations, basketTimes=stamps[-4:]+[at])
