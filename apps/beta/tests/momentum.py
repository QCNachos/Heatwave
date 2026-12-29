"""Browser fixtures for counter histories and measured changes."""
import json
import os
import sys
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page=browser.new_page(base_url=sys.argv[1],viewport={"width":375,"height":850})
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    data=page.request.get("/api/social").json()
    y=data["creators"][0]["youtube"]
    vid="abcdef12345"
    y.update(status="fresh",mode="atom",channelName="Example",
             videos=[dict(id=vid,views=56125,publishedAt="2026-12-18T00:00:00Z",title="Fixture",
                          likes=None,comments=None,url="https://www.youtube.com/watch?v="+vid)],
             observations={vid:[[1798500000,40010],[1798503600,51000],[1798514400,56125]]})
    page.route("**/api/social",lambda r:r.fulfill(json=data))
    page.goto("/social")
    page.get_by_role("button",name="YouTube",exact=True).click()
    page.locator(".video-history summary").click()
    expect(page.locator(".counter-table .source-line")).to_have_count(3)
    expect(page.locator(".video-history line")).to_have_count(1)
    expect(page.locator(".counter-table .source-line").first).to_contain_text("56,125")
    def upload(clips):
        profile={"userInfo":dict(id="54321",uniqueId="testexample",followerCount=15000,
                                 heartCount=62120,privateAccount=False),
                 "videoList":[dict(id=k,authorUniqueId="testexample",privateItem=False,playCount=n) for k,n in clips]}
        body=json.dumps({"source":{"data":{"/embed/@testexample":profile}}})
        raw='<script id="__FRONTITY_CONNECT_STATE__" type="application/json">'+body+'</script>'
        page.get_by_label("Profile HTML").set_input_files(dict(name="fixture.html",mimeType="text/html",buffer=raw.encode()))
    upload([("1234567",100),("2222222",680),("3333333",520)])
    expect(page.get_by_text("Compare newer file")).to_be_visible()
    upload([("2222222",650),("4444444",21200),("1234567",300)])
    page.get_by_label("Hours between captures").fill("2")
    expect(page.locator(".clip-summary")).to_contain_text("2 matched")
    expect(page.locator(".inspector .clip-row").first).to_contain_text("100/h")
    expect(page.locator(".inspector .clip-row").last).to_contain_text("Newer file only")
    page.get_by_text("Use latest as baseline").click()
    expect(page.get_by_text("Compare newer file")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    def channel(name,counts):
        points=[dict(at=100+i*300,session="123",viewers=n,followers=300,started=10,
                     check="close",secondary=n) for i,n in enumerate(counts)]
        return dict(name=name,login=name.lower(),account=str(counts[0]),symbol=None,status="fresh",history=points)
    feed=dict(asOf=1010,channels=[channel("Large",[8000,7910,7900,7800]),channel("Growing",[100,110,120,152])])
    page.route("**/api/streams",lambda r:r.fulfill(json=feed))
    page.goto("/streams")
    expect(page.locator(".channel-list button").first).to_contain_text("Large")
    page.get_by_role("button",name="15m change").click()
    expect(page.locator(".channel-list button").first).to_contain_text("+52")
    page.locator(".channel-list button").first.click()
    expect(page.locator(".audience-stats")).to_contain_text("+52 in 15 min")
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    assert not errors,errors
    browser.close()
    print("Video history, gap rendering, matched plays, baseline rollover and Twitch movement passed.")
