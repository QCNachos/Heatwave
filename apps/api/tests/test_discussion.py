from datetime import UTC, datetime, timedelta
import json
from unittest.mock import Mock, MagicMock
import pytest
import requests
from heatwave.discussion import FeedError, fetch_sample, read, sample
from heatwave.db import reset_engine
from heatwave.social import init_social, social_feed
import social_worker

NOW = datetime(2026,12,29,1,tzinfo=UTC)
DAY = NOW.isoformat()
VIDEO = dict(id="x567",title="Kai Cenat on stream",created_time=int(NOW.timestamp()), explicit=False)


def test_only_dated_matches_no_provider_totals_or_deprecated_counters():
    rows = [dict(VIDEO,views_total=999), VIDEO, dict(VIDEO,id="zz",explicit=True),
            dict(VIDEO,id="q",title="Kai"),
            dict(VIDEO,id="e",title="https://example.net/kaicenat"),
            dict(VIDEO,id="v",created_time=int((NOW-timedelta(days=91)).timestamp())),
            dict(VIDEO,id="a",created_time=int(NOW.timestamp())+90)]
    result = sample("dailymotion","KAI",dict(explicit=False,list=rows,total=1000),NOW)
    assert result["count"] == 1 and result["examined"] == 7
    assert result["days"] == {"2026-12-29":1}
    assert result["latest"] == [{"id":"x567","publishedAt":DAY}]
    assert "views" not in json.dumps(result)
    assert "views" not in result["sourceUrl"]


def test_peertube_private_and_mature_content_are_excluded():
    public = dict(uuid="779f4d1e-aa31-44af-9617-cbdca390a49d",publishedAt=DAY,nsfw=False,
                  name="MrBeast news",views=102,likes=2,comments=0,privacy={"id":1})
    data = [dict(public,privacy={"id":2}),dict(public,nsfw=True)]
    assert sample("peertube","MRBEAST",dict(data=data),NOW)["count"]==0
    assert sample("peertube","MRBEAST",dict(data=[public]),NOW)["latest"][0]["views"]==102
    with pytest.raises(FeedError):
        sample("peertube","MRBEAST",dict(data=[dict(public,views=-1)]),NOW)


def test_lemmy_rejects_cross_post_counts_and_omits_removed_content():
    flags=dict(nsfw=False,deleted=False,removed=False)
    post=dict(**flags,id=42,name="Jake Paul",published=DAY,body="private")
    row=dict(post=post,community=flags,counts=dict(post_id=42,comments=8))
    def check(item):
        return sample("lemmy","JAKE",dict(type_="Posts",posts=[item]),NOW)
    assert check(row)["latest"][0]["comments"]==8
    assert "private" not in json.dumps(check(row))
    assert check(dict(row,community=dict(flags,removed=True)))["count"]==0
    assert check(dict(row,post=dict(post,nsfw=True)))["count"]==0
    with pytest.raises(FeedError):
        check(dict(row,counts=dict(post_id=1,comments=8)))


def test_hackernews_no_comment_text_or_author_retained():
    rows=[dict(_tags=["comment"],comment_text="<p>MrBeast</p>",created_at=DAY,objectID="1",author="private"),
          dict(_tags=["story"],title="not related",created_at=DAY,objectID="2")]
    result=sample("hackernews","MRBEAST",dict(hits=rows),NOW)
    assert result["count"]==1
    assert "private" not in json.dumps(result) and "<p>" not in json.dumps(result)


def test_ambiguous_name_requires_context():
    rows=[dict(VIDEO,title="Clavicular pain"),dict(VIDEO,id="a",title="Clavicular stream on Kick")]
    assert sample("dailymotion","CLAV",dict(list=rows,explicit=False),NOW)["count"]==1


def response(payload,status=200,headers=None):
    http=MagicMock()
    r=http.get.return_value.__enter__.return_value
    r.status_code=status
    r.headers=headers or {}
    r.iter_content.return_value=[payload]
    return http


@pytest.mark.parametrize("payload",[b"{}",b"null",b"[]",b"<html>",b'{"list":[], "explicit":true}',
                                   b'{"list":[{}],"explicit":false}',b"x"*1000001])
def test_invalid_sample_is_never_zero(payload):
    with pytest.raises(FeedError):
        fetch_sample("dailymotion","KAI",response(payload))


def test_honor_cooldown_and_bound_errors():
    with pytest.raises(FeedError) as exc:
        read(response(b"",429,{"Retry-After":"555"}),"https://example.org")
    assert exc.value.retry_after==555
    with pytest.raises(FeedError,match="stale_response"):
        read(response(b"",200,{"Age":"601"}),"https://example.org",max_age=300)
    with pytest.raises(FeedError,match="source_error"):
        read(Mock(get=Mock(side_effect=requests.Timeout())),"https://example.org")


def test_sample_persistence_without_upstream_on_read(monkeypatch,tmp_path):
    monkeypatch.setenv("DATABASE_URL",f"sqlite:///{tmp_path/'sample.db'}")
    monkeypatch.setattr(social_worker,"QUERIES",{"KAI":"Kai Cenat"})
    reset_engine()
    try:
        init_social()
        http=response(b'{"list":[], "explicit":false}')
        assert social_worker.refresh_provider("dailymotion",http,lambda _:None)
        assert social_worker.refresh_provider("dailymotion",http,lambda _:None)
        http.get.assert_called_once()
        def row(now):
            return social_feed(now)["creators"][1]["coverage"]["dailymotion"]
        now=datetime.now(UTC)
        assert row(now)["count"]==0 and row(now)["status"]=="fresh"
        assert row(now+timedelta(hours=13))["status"]=="stale"
        assert row(now+timedelta(days=8))["count"] is None
    finally:
        reset_engine()


def test_stale_http_response_never_gets_new_observation_time():
    with pytest.raises(FeedError,match="stale_response"):
        read(response(b"{}",200,{"Date":"Tue, 01 Jan 2019 10:00:00 GMT"}),"https://example.org")


@pytest.mark.parametrize("source,payload",[
    ("lemmy",b'{"type_":"Posts","posts":[{"post":{}, "community":{}}]}'),
    ("hackernews",b'{"hits":[{}]}'),
    ("peertube",b'{"data":[{}]}'),
])
def test_missing_visibility_and_type_fields(source,payload):
    with pytest.raises(FeedError):
        fetch_sample(source,"KAI",response(payload))
