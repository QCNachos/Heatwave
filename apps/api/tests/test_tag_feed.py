from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
import json
from unittest.mock import Mock

import pytest
import requests

from heatwave.attention import ARTICLES
from heatwave.tag_feed import TAGS, TagFeedError, _backoff, _parse, fetch_tag

NOW = datetime(2026, 12, 28, 13, tzinfo=UTC)


def _tag(now=NOW):
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return {
        "id": "167452", "name": "SophieRain",
        "history": [
            {"day": str(int((midnight - timedelta(days=i)).timestamp())),
             "uses": str(6 - i), "accounts": "0" if i == 6 else "1"}
            for i in range(7)
        ],
    }


def _http(data, status=200, **headers):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(data).encode()
    response._content_consumed = True
    response.headers.update({"Content-Type": "application/json; charset=utf-8", **headers})
    return Mock(get=Mock(return_value=response))


def test_fetch_returns_only_closed_days_and_no_account_details():
    assert TAGS.keys() == ARTICLES.keys()
    data = _tag(datetime.now(UTC))
    data["sensitive"] = "ignore"
    response = _http(data)
    result = fetch_tag("RAIN", response)
    url = "https://mastodon.social/api/v1/tags/sophierain"
    assert result.keys() == {"tag", "sourceUrl", "observedAt", "days"}
    assert result["tag"] == "sophierain" and result["sourceUrl"] == url
    assert datetime.fromisoformat(result["observedAt"]).tzinfo == UTC
    assert [r["uses"] for r in result["days"]] == list(range(6))
    request = response.get.call_args
    assert request.args == (url,)
    assert request.kwargs["allow_redirects"] is False and request.kwargs["timeout"]
    assert "Authorization" not in request.kwargs["headers"]


def test_never_substitute_unknown_tag_for_zero():
    data = _tag()
    for row in data["history"]:
        row.update(uses="0", accounts="0")
    data["history"].reverse()
    days = _parse(data, "sophierain", NOW)
    assert days[0] == {"date": "2026-12-22", "uses": 0, "accounts": 0}
    assert days[-1] == {"date": "2026-12-27", "uses": 0, "accounts": 0}
    data["id"] = ""
    with pytest.raises(TagFeedError, match="tag_unavailable"):
        _parse(data, "sophierain", NOW)


@pytest.mark.parametrize("field,bad", [
    ("uses", -1), ("uses", "-1"), ("uses", "1.0"), ("uses", None),
    ("accounts", "9"), ("accounts", True), ("accounts", "0"),
    ("day", "1798416000"), ("day", "1798329601"),
])
def test_invalid_counts_and_windows_fail_closed(field, bad):
    data = _tag()
    data["history"][1][field] = bad
    with pytest.raises(TagFeedError):
        _parse(data, "sophierain", NOW)


def test_wrong_identity_stale_and_incomplete_data():
    with pytest.raises(TagFeedError, match="tag_mismatch"):
        _parse(_tag(), "clavicular", NOW)
    with pytest.raises(TagFeedError, match="invalid_window"):
        _parse(_tag(), "sophierain", NOW + timedelta(days=1))
    with pytest.raises(TagFeedError, match="incomplete_history"):
        _parse({"name": "SophieRain", "id": "42", "history": []}, "sophierain", NOW)
    http = Mock()
    with pytest.raises(TagFeedError, match="unmapped"):
        fetch_tag("../", http)
    http.get.assert_not_called()


@pytest.mark.parametrize("status,reason", [
    (404, "tag_unavailable"), (410, "tag_unavailable"), (301, "source_error"),
    (403, "source_error"), (500, "source_error"),
])
def test_http_errors_are_not_zero_activity(status, reason):
    with pytest.raises(TagFeedError, match=reason):
        fetch_tag("RAIN", _http({}, status))


def test_timeout_bad_response_and_size_limit():
    with pytest.raises(TagFeedError, match="source_error"):
        fetch_tag("RAIN", Mock(get=Mock(side_effect=requests.Timeout)))
    with pytest.raises(TagFeedError, match="oversize"):
        fetch_tag("RAIN", _http("x" * 33000))
    with pytest.raises(TagFeedError, match="invalid_payload"):
        fetch_tag("RAIN", _http({}, **{"Content-Type": "text/html"}))


@pytest.mark.parametrize("status", [429, 503])
def test_cooldown_applies_to_whole_batch(status):
    http = _http({}, status, **{"Retry-After": "200"})
    with pytest.raises(TagFeedError) as limited:
        fetch_tag("CLAV", http)
    assert limited.value.reason == "rate_limited" and limited.value.retry_after == 200
    assert http.get.call_count == 1
    headers = {"Retry-After": format_datetime(NOW + timedelta(seconds=122), usegmt=True)}
    assert _backoff(headers, NOW) == 122
    headers["X-RateLimit-Reset"] = (NOW + timedelta(seconds=142)).isoformat()
    assert _backoff(headers, NOW) == 142
    assert _backoff({"Retry-After": "tomorrow", "X-RateLimit-Reset": "invalid"}, NOW) == 60
