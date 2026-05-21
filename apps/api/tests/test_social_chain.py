from datetime import datetime, timedelta, timezone

from heatwave.engagement_rolling import record_post_metrics, rolling_window
from heatwave.social_ingestion.base import SocialSnapshot
from heatwave.social_ingestion.chain import SourceAdapter, run_source_chain
from heatwave.social_ingestion.instagram_public_html import parse_instagram_profile
from heatwave.social_ingestion.instagram_recent_posts_html import parse_instagram_post
from heatwave.social_ingestion.x_nitter import parse_nitter_profile


def test_chain_returns_first_ok_with_confidence():
    def bad():
        return SocialSnapshot("instagram", "fetch_error", datetime.now(timezone.utc), error="blocked")

    def good():
        return SocialSnapshot("instagram", "ok", datetime.now(timezone.utc), followers=123)

    snap = run_source_chain(
        "instagram",
        [SourceAdapter("bad", 0.4, bad), SourceAdapter("good", 0.8, good)],
    )

    assert snap.status == "ok"
    assert snap.source == "good"
    assert snap.source_confidence == 0.8
    assert snap.raw["chain_errors"]


def test_instagram_profile_parser_reads_followers_and_slugs():
    markup = '<meta property="og:description" content="1.2M Followers, 7 Following, 42 Posts - test" /><a href="/p/ABC123/">'

    parsed = parse_instagram_profile(markup)

    assert parsed["followers"] == 1_200_000
    assert parsed["posts_total"] == 42
    assert parsed["post_slugs"] == ["ABC123"]


def test_instagram_post_parser_reads_likes_comments():
    markup = '<meta property="og:description" content="12.5K likes, 321 comments - post" />'

    parsed = parse_instagram_post(markup)

    assert parsed["likes"] == 12_500
    assert parsed["comments"] == 321


def test_nitter_parser_reads_followers_and_tweet_metrics():
    markup = """
    <li><span class="profile-stat-num">2.5M</span> Followers</li>
    <div class="timeline-item "><a href="/foo/status/123"></a>
      <span class="tweet-stat">11</span><span class="tweet-stat">22</span><span class="tweet-stat">33</span>
    </div></div>
    """

    parsed = parse_nitter_profile(markup)

    assert parsed["followers"] == 2_500_000
    assert parsed["tweets"][0]["comments"] == 11
    assert parsed["tweets"][0]["retweets"] == 22
    assert parsed["tweets"][0]["likes"] == 33


def test_rolling_engagement_delta(flask_client):
    from heatwave.db import session_scope

    now = datetime.now(timezone.utc)
    with session_scope() as session:
        record_post_metrics(session, "RAIN", "instagram", "p1", now - timedelta(hours=1), likes=100, comments=10, views=1_000)
        record_post_metrics(session, "RAIN", "instagram", "p1", now, likes=150, comments=25, views=1_700)
        out = rolling_window(session, "RAIN", "instagram", "1h", now=now)

    assert out["likes"] == 50
    assert out["comments"] == 15
    assert out["views"] == 700
    assert out["engagement"] == 765


def test_generic_oracle_status_route(flask_client):
    res = flask_client.get("/api/oracle/ALIX/status")

    assert res.status_code == 200
    assert res.get_json()["symbol"] == "ALIX"
