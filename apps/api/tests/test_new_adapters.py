import json

from heatwave.social_ingestion.tiktok_apify import fetch_tiktok_apify_snapshot
from heatwave.social_ingestion.tiktok_public_html import parse_tiktok_profile
from heatwave.social_ingestion.youtube_data_api import fetch_youtube_snapshot


def test_tiktok_apify_missing_token_returns_not_configured(monkeypatch):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    snap = fetch_tiktok_apify_snapshot("anyone")
    assert snap.status == "not_configured"
    assert snap.platform == "tiktok"


def test_youtube_missing_key_returns_not_configured(monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    snap = fetch_youtube_snapshot(channel_id="UCabc", handle=None)
    assert snap.status == "not_configured"
    assert snap.platform == "youtube"


def test_tiktok_sigi_state_parser():
    state = {
        "UserModule": {
            "stats": {"123": {"followerCount": 4500000, "heartCount": 100000, "videoCount": 320}}
        }
    }
    markup = f'<html><script id="SIGI_STATE">{json.dumps(state)}</script></html>'
    parsed = parse_tiktok_profile(markup)
    assert parsed["followers"] == 4_500_000
    assert parsed["video_count"] == 320
