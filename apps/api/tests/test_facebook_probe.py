import json
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from heatwave import facebook_probe as facebook
from heatwave.probe_http import ProbeError


class Clock(datetime):
    @classmethod
    def now(cls, tz):
        return cls(2026, 3, 11, 10, tzinfo=UTC).astimezone(tz)


@pytest.fixture(autouse=True)
def freeze_clock(monkeypatch):
    monkeypatch.setattr(facebook, "datetime", Clock)


def http_with(data, status=200):
    http = MagicMock()
    response = http.request.return_value.__enter__.return_value
    response.status_code = status
    response.headers = {"Content-Type": "application/json"}
    raw = json.dumps(data).encode()
    response.iter_content.return_value = [raw[:10], raw[10:]]
    return http


DAY1 = "2026-03-08T08:00:00+0000"
DAY2 = "2026-03-09T07:00:00+0000"


def metric(name="page_media_view", points=((DAY1, 5),)):
    return {
        "name": name, "period": "day", "id": f"123/insights/{name}/day",
        "title": "private title", "description": "private description",
        "values": [{"end_time": end, "value": count} for end, count in points],
    }


def test_facebook_reports_complete_buckets_with_source_times_and_separate_paid_counts():
    http = http_with({
        "data": [
            metric(points=[(DAY2, "13"), (DAY1, 0), ("2026-03-12T07:00:00Z", 99)]),
            metric("page_total_media_view_unique", [(DAY2, 7), (DAY1, None)]),
            metric("page_video_views_paid", [(DAY2, 2)]),
            metric("page_video_views_organic", [(DAY2, 6)]),
        ],
        "paging": {"next": "https://example.invalid/?access_token=secret"},
    })
    result = facebook.read_facebook(http, "secret", "123")
    http.request.assert_called_once()
    args, kwargs = http.request.call_args
    assert args == ("GET", "https://graph.facebook.com/v27.0/123/insights")
    assert kwargs["headers"]["Authorization"] == "Bearer secret"
    assert not kwargs["allow_redirects"]
    assert kwargs["params"] == {
        "metric": "page_media_view,page_total_media_view_unique,page_video_views_paid,page_video_views_organic",
        "period": "day", "since": int(datetime(2026, 3, 4, 10, tzinfo=UTC).timestamp()),
        "until": int(Clock.now(UTC).timestamp()),
    }
    assert result["platform"] == "facebook" and result["pageId"] == "123"
    assert result["mediaViewsIncludeAds"] and result["uniqueViewersEstimated"]
    assert result["days"] == [
        dict(endTime="2026-03-08T08:00:00+00:00", mediaViews=0, uniqueMediaViewers=None,
             paidVideoViews3s=None, organicVideoViews3s=None),
        dict(endTime="2026-03-09T07:00:00+00:00", mediaViews=13, uniqueMediaViewers=7,
             paidVideoViews3s=2, organicVideoViews3s=6),
    ]
    for private in ("private", "secret", "https://"):
        assert private not in json.dumps(result)


@pytest.mark.parametrize("payload,reason", [
    ({"data": []}, "no_insights"),
    ({"data": [metric(points=[(DAY1, None)])]}, "no_insights"),
    ({"data": [metric(points=[("2025-01-01T00:00:00Z", 0)])]}, "no_insights"),
    ({"data": [metric(points=[("2026-03-08T08:00:00", 1)])]}, "invalid_timestamp"),
    ({"data": [metric(points=[("secret", 1)])]}, "invalid_timestamp"),
    ({"data": [metric(points=[(DAY1, True)])]}, "invalid_count"),
    ({"data": [metric(points=[(DAY1, -1)])]}, "invalid_count"),
    ({"data": [metric(points=[(DAY1, 1), (DAY1, 2)])]}, "duplicate_point"),
    ({"data": [metric(), metric()]}, "invalid_metric"),
    ({"data": [metric("page_impressions_unique")]}, "invalid_metric"),
    ({"data": [dict(metric(), period="week")]}, "invalid_response"),
    ({"data": [dict(metric(), id="999/insights/page_media_view/day")]}, "account_mismatch"),
    ({"data": [dict(metric(), values="secret")]}, "invalid_response"),
    ({"error": {"message": "secret"}}, "facebook_api_error"),
])
def test_invalid_and_unavailable_counts_are_not_zeroes(payload, reason):
    with pytest.raises(ProbeError) as exc:
        facebook.read_facebook(http_with(payload), "secret", "123")
    assert str(exc.value) == reason


def test_unsafe_input_never_contacts_provider():
    http = http_with({})
    with pytest.raises(ProbeError, match="invalid_id"):
        facebook.read_facebook(http, "secret", "123/../me")
    with pytest.raises(ProbeError, match="missing_token"):
        facebook.read_facebook(http, "", "123")
    http.request.assert_not_called()


def test_facebook_access_denied_propagates_without_body():
    with pytest.raises(ProbeError) as exc:
        facebook.read_facebook(http_with({"message": "secret"}, 403), "secret", "123")
    assert str(exc.value) == "access_denied"
