from unittest.mock import MagicMock
import json
import pytest
import requests

from heatwave.instagram_probe import read_instagram
from heatwave.probe_http import ProbeError, counter, read_json

MEDIA = dict(id="123", media_product_type="REELS", timestamp="2026-01-01T00:00:00+0000",
             like_count=0, view_count=8426, caption="private-text", comments_count=7)


def make_http(rows, status=200):
    http = MagicMock()
    response = http.request.return_value.__enter__.return_value
    response.status_code = status
    target = dict(id="23", username="Sample", followers_count=4200, media_count=3,
                  media={"data":rows, "paging":{"next":"https://example.test/private"}})
    response.iter_content.return_value = [json.dumps({"business_discovery":target}).encode()]
    return http


def test_discover_only_reels_and_keep_hidden_metrics_null():
    http = make_http([MEDIA, dict(MEDIA, id="124",media_product_type="FEED"),
                      dict(MEDIA, id="125",like_count=None, view_count=None)])
    data = read_instagram(http, "private-key", "342", "@sample", "23")
    assert data["pinned"] and data["reelViewsMayIncludeFacebook"]
    assert [m["reelViews"] for m in data["media"]] == [8426, None, None]
    assert [m["likes"] for m in data["media"]] == [0, 0, None]
    assert "private" not in json.dumps(data)
    args, kwargs = http.request.call_args
    assert args == ("GET", "https://graph.facebook.com/v27.0/342")
    assert "view_count" in kwargs["params"]["fields"]
    assert "private-key" not in str(kwargs["params"])
    assert kwargs["headers"]["Authorization"] == "Bearer private-key"
    assert kwargs["allow_redirects"] is False
    assert http.request.call_count == 1


@pytest.mark.parametrize("rows,name,expected", [
    ([MEDIA],"other",None), ([MEDIA],"sample","777"), ([MEDIA,MEDIA],"sample",None),
    ([dict(MEDIA, timestamp="bad")],"sample",None), ([MEDIA],"u){invalid",None),
    ([dict(MEDIA,view_count=-1)],"sample",None)
])
def test_reject_invalid_identity_dates_and_metrics(rows, name, expected):
    with pytest.raises(ProbeError):
        read_instagram(make_http(rows), "key", "342", name, expected)


@pytest.mark.parametrize("status", [301,400,401,403,429,500])
def test_no_tokens_or_remote_body_in_errors(status):
    with pytest.raises(ProbeError) as exc:
        read_instagram(make_http([MEDIA], status), "private-key", "342", "sample")
    assert "private" not in str(exc.value)


def test_no_redirects_untrusted_hosts_oversized_payloads_or_raw_network_errors():
    http = make_http([])
    with pytest.raises(ProbeError, match="invalid_endpoint"):
        read_json(http,"GET","https://graph.facebook.com.example.test/","key",params={})
    http.request.assert_not_called()
    http.request.return_value.__enter__.return_value.iter_content.return_value = [b"x" * 530000]
    with pytest.raises(ProbeError, match="too_large"):
        read_instagram(http,"key","342","sample")
    http.request.side_effect = requests.ConnectionError("private-token")
    with pytest.raises(ProbeError, match="network_error"):
        read_instagram(http,"key","342","sample")
    for bad in [False, -1, "3.5", 2.0, "inf"]:
        with pytest.raises(ProbeError):
            counter(bad)
