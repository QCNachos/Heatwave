"""Offline contracts for the public YouTube per-video reader."""
import json
from contextlib import nullcontext
from datetime import datetime
from unittest.mock import Mock

import pytest
import requests

from heatwave.video_feed import CHANNELS, VideoFeedError, fetch_channel

CID = CHANNELS["MRBEAST"]
VID = "123456789_A"
URL = "https://www.youtube.com/channel/" + CID


def _entry(vid=VID, channel=CID, stats='<media:statistics views="1223"/>'):
    return f"""<entry>
      <yt:channelId>{channel}</yt:channelId><id>yt:video:{vid}</id><yt:videoId>{vid}</yt:videoId>
      <author><uri>https://www.youtube.com/channel/{channel}</uri></author>
      <title>Upload &amp; data</title><published>2025-04-02T05:00:00-04:00</published>
      <media:group><media:community>{stats}<media:starRating count="16"/></media:community></media:group>
    </entry>"""


def _feed(entries):
    return f"""<feed xmlns="http://www.w3.org/2005/Atom"
        xmlns:yt="http://www.youtube.com/xml/schemas/2015"
        xmlns:media="http://search.yahoo.com/mrss/">
      <title>MrBeast</title><author><uri>{URL}</uri></author>
      <yt:channelId>{CID[2:]}</yt:channelId>
      {entries}</feed>""".encode()


def _reply(data=b"", code=200, headers=None):
    obj = Mock(status_code=code, headers=headers or {})
    obj.iter_content.return_value = [data] if isinstance(data, bytes) else [json.dumps(data).encode()]
    return nullcontext(obj)


def _client(*responses):
    http = Mock()
    http.get.side_effect = responses
    return http


def test_atom_has_strict_ownership_ratings_not_likes_and_nullable_missing_counts():
    uploads = (_entry() + _entry("123456789_B", CHANNELS["KSI"]) +
               _entry("123456789_C", stats="") + _entry("123456789_D", stats='<media:statistics views="0"/>'))
    http = _client(_reply(_feed(uploads)))
    result = fetch_channel("MRBEAST", http)
    assert result["sourceUrl"] == URL and result["channelName"] == "MrBeast"
    assert datetime.fromisoformat(result["observedAt"]).tzinfo
    assert result["videos"][0] == {
        "title": "Upload & data", "id": VID, "url": "https://www.youtube.com/watch?v=" + VID,
        "views": 1223, "ratings": 16, "likes": None, "comments": None,
        "publishedAt": "2025-04-02T09:00:00+00:00",
    }
    assert [row["views"] for row in result["videos"]] == [1223, None, 0]
    params = http.get.call_args.kwargs
    assert params["params"] == {"channel_id": CID}
    assert params["stream"] and not params["allow_redirects"] and params["timeout"]
    assert "X-Goog-Api-Key" not in params["headers"]


@pytest.mark.parametrize("xml", [
    b"<html/>", b"<broken", b"<!DOCTYPE feed>" + _feed(_entry()), _feed(""),
    _feed(_entry()).replace(URL.encode(), b"foreign", 1),
    _feed(_entry()).replace(CID[2:].encode(), b"x"),
    _feed(_entry(channel=CHANNELS["KSI"])),
    _feed(_entry(vid="contains?url")),
    _feed(_entry()).replace(b"2025-", b"2999-"),
    _feed(_entry()).replace(b"2025-", b"invalid-"),
    _feed(_entry() + _entry()),
    _feed(_entry(stats="")),
    _feed(_entry(stats='<media:statistics views="0.24"/>')),
    _feed(_entry(stats='<media:statistics views="-32"/>')),
])
def test_fail_closed(xml):
    with pytest.raises(VideoFeedError):
        fetch_channel("MRBEAST", _client(_reply(xml)))


def test_unmapped_channel_or_empty_key_causes_no_requests():
    http = _client()
    with pytest.raises(VideoFeedError, match="unmapped_channel"):
        fetch_channel("unknown creator", http)
    with pytest.raises(VideoFeedError, match="missing_key"):
        fetch_channel("MRBEAST", http, api_key=" ")
    http.get.assert_not_called()


def _data_api(video_id=VID, channel=CID):
    return _client(
        _reply({"items": [{"id": CID, "snippet": {"title": "MrBeast"},
                            "contentDetails": {"relatedPlaylists": {"uploads": "uploads"}}}]}),
        _reply({"items": [{"contentDetails": {"videoId": VID}}]}),
        _reply({"items": [{"id": video_id, "snippet": {"title": "My video", "channelId": channel,
                                                       "publishedAt": "2025-01-01T00:00:01Z"},
                            "statistics": {"viewCount": "542", "likeCount": "22"}}]}),
    )


def test_official_statistics_with_bounded_calls_and_key_only_in_headers():
    http = _data_api()
    result = fetch_channel("MRBEAST", http, api_key="never-log")
    video = result["videos"][0]
    assert video["likes"] == 22 and video["views"] == 542
    assert video["ratings"] is None and video["comments"] is None
    assert "never-log" not in json.dumps(result)
    assert [call.args[0].split("/")[-1] for call in http.get.call_args_list] == [
        "channels", "playlistItems", "videos"
    ]
    for request in http.get.call_args_list:
        assert request.kwargs["headers"]["X-Goog-Api-Key"] == "never-log"
        assert "never-log" not in str(request.args) + str(request.kwargs["params"])
        assert not request.kwargs["allow_redirects"]


@pytest.mark.parametrize("mismatch", [{"video_id": "123456789_B"}, {"channel": CHANNELS["KSI"]}])
def test_official_channel_and_playlist_membership_are_both_checked(mismatch):
    with pytest.raises(VideoFeedError):
        fetch_channel("MRBEAST", _data_api(**mismatch), api_key="never-log")


@pytest.mark.parametrize("response, reason, seconds", [
    (_reply(code=403), "access_denied", 3600),
    (_reply(code=429, headers={"Retry-After": "731"}), "rate_limited", 731),
    (_reply(code=503, headers={"Retry-After": "?"}), "rate_limited", 60),
    (_reply(code=302), "source_error", 0),
    (_reply(headers={"Age": "7200"}), "stale_response", 0),
    (_reply(b"x" * (256 * 1024 + 1)), "response_too_large", 0),
    (requests.Timeout("never-log"), "source_error", 0),
])
def test_no_atom_fallback_or_secret_in_error(response, reason, seconds):
    http = _client(response)
    with pytest.raises(VideoFeedError) as exc:
        fetch_channel("MRBEAST", http, api_key="never-log")
    assert exc.value.reason == reason and exc.value.retry_after == seconds
    assert "never-log" not in str(exc.value)
    assert http.get.call_count == 1


def test_old_http_date_cannot_refresh_a_counter():
    old = {"Date": "Thu, 01 Jan 1970 00:00:00 GMT"}
    with pytest.raises(VideoFeedError, match="stale_response"):
        fetch_channel("MRBEAST", _client(_reply(_feed(_entry()), headers=old)))


def test_history_survives_reordering_and_counter_corrections():
    from heatwave.video_feed import with_history
    def sample(hour, values):
        from datetime import UTC
        return dict(channelId=CID, observedAt=datetime.fromtimestamp(1800000000+hour*3600,UTC).isoformat(),
                    videos=[dict(id=k,views=v,publishedAt="stable") for k,v in values])
    first = sample(0,[("a",12),("b",0),("c",18)])
    second = with_history(first, sample(1,[("b",None),("a",10),("d",5)]))
    assert second["observations"] == {"a":[[1800000000,12],[1800003600,10]],
                                      "b":[[1800000000,0]],"d":[[1800003600,5]]}
    assert "observations" not in first
    third = with_history(second, sample(25,[("a",22)]))
    assert third["observations"]["a"] == [[1800003600,10],[1800090000,22]]
    for old in (dict(first,channelId="changed"),sample(3,[("a",0)]),dict(first,videos=[dict(id="a",views=9)])):
        assert len(with_history(old, sample(1,[("a",2)]))["observations"]["a"])==1
