from datetime import UTC,datetime
from types import SimpleNamespace
import pytest
from heatwave.cohort import PAIRS,stream_window,video_window
from heatwave.video_feed import PILOT_CHANNELS,CHANNELS,with_history
from heatwave.streams import ROSTER
from heatwave.db import reset_engine

NOW=1800000000
TIMES=list(range(NOW-14400,NOW+1,3600))

def snapshot(t,views=10,vid="a"):
    return dict(observedAt=datetime.fromtimestamp(t,UTC).isoformat(),channelId="channel",
                videos=[dict(id=vid,publishedAt="same",views=views)])

def test_identifiers():
    assert len(PAIRS)==len(set(PAIRS.values()))==26
    assert len(set((CHANNELS|PILOT_CHANNELS).values()))==len(CHANNELS)+len(PILOT_CHANNELS)
    assert all(key.lower() in ROSTER for key in PILOT_CHANNELS)
    assert "clavicular" not in PAIRS

def test_same_video_ids_required():
    row=SimpleNamespace(mode="atom",snapshot=None,error=None)
    for t in TIMES:
        row.snapshot=with_history(row.snapshot,snapshot(t))
    assert video_window(row,"channel",NOW)==("complete",TIMES)
    assert video_window(row,"wrong",NOW)[0]=="unavailable"
    assert video_window(row,"channel",NOW+4200)[0]=="stale"
    original=row.snapshot
    for change,result in [(snapshot(NOW+3600,1),"revision"),(snapshot(NOW+3600,None),"missing views"),
                          (snapshot(NOW+3600,vid="new"),"1/5"),(snapshot(NOW+7200),"poll gap")]:
        row.snapshot=with_history(original,change)
        assert video_window(row,"channel",NOW+7200)[0]==result

def test_full_stream_required():
    row=SimpleNamespace(account="id",reason=None,history=[
        dict(at=t,session="123",viewers=30,check="close") for t in range(TIMES[0],NOW+1,300)])
    assert stream_window(row,"id",NOW,TIMES)=="complete"
    assert stream_window(row,"id",NOW+600,TIMES)=="stale"
    row.history[10]["session"]="456"
    assert stream_window(row,"id",NOW,TIMES)=="interrupted"
    row.history[10].update(session="123",check="diverged")
    assert stream_window(row,"id",NOW,TIMES)=="unconfirmed"
    row.history.pop(10)
    assert stream_window(row,"id",NOW,TIMES)=="sample gap"
    row.history[-1]["session"]=None
    assert stream_window(row,"id",NOW,TIMES)=="offline"

@pytest.mark.parametrize("mode,enabled", [("atom",True),("off",False),("data_api",False)])
def test_coverage_route(tmp_path,monkeypatch,mode,enabled):
    from beta import create_app
    monkeypatch.setenv("DATABASE_URL",f"sqlite:///{tmp_path}/test.db")
    monkeypatch.setenv("HEATWAVE_COHORT","on")
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE",mode)
    reset_engine()
    try:
        client=create_app().test_client()
        response=client.get("/api/cohort")
        assert response.json["enabled"] is enabled
        assert len(response.json["creators"])==26
        assert not any(row["matched"] for row in response.json["creators"])
        assert client.post("/api/cohort").status_code==405
    finally:
        reset_engine()


def test_matched_worker_to_browser(monkeypatch,tmp_path):
    import social_worker as worker
    from beta import create_app
    from heatwave import streams,cohort
    from heatwave.db import session_scope
    from heatwave.social import SocialCache
    from sqlalchemy import select

    reset_engine()
    monkeypatch.setenv("DATABASE_URL",f"sqlite:///{tmp_path}/paired.db")
    monkeypatch.setenv("HEATWAVE_COHORT","on")
    monkeypatch.setenv("HEATWAVE_YOUTUBE_MODE","atom")
    monkeypatch.setattr(worker,"CHANNELS",{})
    monkeypatch.setattr(worker,"PILOT_CHANNELS",{"XQC":PILOT_CHANNELS["XQC"]})
    try:
        client=create_app().test_client()
        def sample(*args):
            return dict(snapshot(clock[0]),channelId=PILOT_CHANNELS["XQC"])
        clock=[TIMES[0]]
        monkeypatch.setattr(worker,"_fetch",sample)
        monkeypatch.setattr(cohort.time,"time",lambda:clock[0])
        for t in range(TIMES[0],NOW+1,300):
            clock[0]=t
            if t in TIMES:
                assert worker.refresh_provider("youtube",None,pause=lambda _:None)
            streams.save("xqc",t,dict(at=t,session="123",viewers=30,check="close"))
        rows=client.get("/api/cohort").json["creators"]
        assert [r["login"] for r in rows if r["matched"]]==["xqc"]
        monkeypatch.setenv("HEATWAVE_COHORT","off")
        assert worker.refresh_provider("youtube",None,pause=lambda _:None)
        with session_scope() as db:
            assert not db.scalar(select(SocialCache))
        assert not any(r["matched"] for r in client.get("/api/cohort").json["creators"])
    finally:
        reset_engine()
