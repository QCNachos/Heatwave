"""Offline contract tests for a creator-authorized Display API probe."""
import json
from contextlib import nullcontext
from datetime import datetime
from unittest.mock import Mock

import pytest

from heatwave.probe_http import ProbeError
from heatwave.tiktok_probe import read_tiktok

TOKEN, OPEN_ID = "private-access-token", "private-open-id"
USER = {"open_id": OPEN_ID, "follower_count": 14, "following_count": 0,
        "video_count": 75, "username": "unrequested-name"}
VIDEO = {"id": "7158259067777117538", "create_time": 1704067200, "view_count": 0,
         "like_count": None, "share_count": 3, "comment_count": 2,
         "title": "private-caption", "share_url": "https://example.org/omit"}


def _response(data, code="ok", status=200):
    reply = Mock(status_code=status, headers={})
    reply.iter_content.return_value = [json.dumps({
        "data": data, "error": {"code": code, "message": "sensitive-error", "log_id": "server-id"},
    }).encode()]
    return nullcontext(reply)


def _http(*replies):
    http = Mock()
    http.request.side_effect = replies
    return http


def test_identity_then_one_page_with_only_minimal_fields_and_nullable_counts():
    page = {"videos": [VIDEO, {"id": "123"}], "has_more": True, "cursor": 1704067200000}
    http = _http(_response({"user": USER}), _response(page))
    result = read_tiktok(http, TOKEN, OPEN_ID)
    assert result["platform"] == "tiktok" and result["hasMore"] is True
    assert datetime.fromisoformat(result["observedAt"]).tzinfo
    assert result["account"] == {"followers": 14, "following": 0, "videos": 75, "likes": None}
    assert result["videos"] == [
        {"id": VIDEO["id"], "publishedAt": "2024-01-01T00:00:00+00:00",
         "views": 0, "likes": None, "shares": 3, "comments": 2},
        {"id": "123", "publishedAt": None, "views": None, "likes": None, "shares": None, "comments": None},
    ]
    for sensitive in [TOKEN, OPEN_ID, USER["username"], VIDEO["title"], "https://", "server-id"]:
        assert sensitive not in json.dumps(result)

    info, videos = http.request.call_args_list
    assert info.args == ("GET", "https://open.tiktokapis.com/v2/user/info/")
    assert videos.args == ("POST", "https://open.tiktokapis.com/v2/video/list/")
    assert videos.kwargs["json"] == {"max_count": 20}
    assert set(info.kwargs["params"]["fields"].split(",")) == {
        "open_id", "follower_count", "following_count", "likes_count", "video_count",
    }
    assert set(videos.kwargs["params"]["fields"].split(",")) == {
        "id", "create_time", "view_count", "like_count", "share_count", "comment_count",
    }
    for call in (info, videos):
        assert call.kwargs["headers"]["Authorization"] == "Bearer " + TOKEN
        assert TOKEN not in repr((call.args, call.kwargs["params"], call.kwargs["json"]))
        assert not call.kwargs["allow_redirects"]


@pytest.mark.parametrize("token, identity", [("", OPEN_ID), (TOKEN, " "), (TOKEN, None)])
def test_requires_both_token_and_independent_identity(token, identity):
    http = _http()
    with pytest.raises(ProbeError):
        read_tiktok(http, token, identity)
    http.request.assert_not_called()


@pytest.mark.parametrize("response", [
    _response({"user": dict(USER, open_id="another-creator")}),
    _response({"user": {}}),
    _response({"user": USER}, code="scope_not_authorized"),
    _response({"user": USER}, status=401),
    _response({"user": dict(USER, likes_count=True)}),
])
def test_invalid_profile_prevents_video_lookup(response):
    http = _http(response)
    with pytest.raises(ProbeError) as exc:
        read_tiktok(http, TOKEN, OPEN_ID)
    assert http.request.call_count == 1
    assert not any(value in str(exc.value) for value in (OPEN_ID, TOKEN, "another-creator", "sensitive-error"))


def test_empty_public_list_is_supported():
    http = _http(_response({"user": USER}), _response({"videos": [], "has_more": False}))
    result = read_tiktok(http, TOKEN, OPEN_ID)
    assert result["videos"] == [] and not result["hasMore"]


@pytest.mark.parametrize("page,code", [
    ({"videos": [VIDEO], "has_more": False}, "access_token_invalid"),
    ({"videos": [VIDEO], "has_more": "false"}, "ok"),
    ({"videos": [VIDEO, VIDEO], "has_more": False}, "ok"),
    ({"videos": [dict(VIDEO, id=str(i + 1)) for i in range(21)], "has_more": True}, "ok"),
    ({"videos": [dict(VIDEO, id="untrusted")], "has_more": False}, "ok"),
    ({"videos": [dict(VIDEO, share_count=-1)], "has_more": False}, "ok"),
    ({"videos": [dict(VIDEO, create_time=1704067200000)], "has_more": False}, "ok"),
    ({"videos": [None], "has_more": False}, "ok"),
    ({"has_more": False}, "ok"),
])
def test_invalid_page_does_not_return_partial_success_or_remote_messages(page, code):
    http = _http(_response({"user": USER}), _response(page, code=code))
    with pytest.raises(ProbeError) as exc:
        read_tiktok(http, TOKEN, OPEN_ID)
    assert "sensitive-error" not in str(exc.value)
