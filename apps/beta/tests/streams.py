"""Check actual feeds and exercise call scoring with deterministic browser-only fixtures."""
import os
import shutil
import sys
from playwright.sync_api import expect, sync_playwright


def check(origin):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or shutil.which("chromium"))
        page=browser.new_page(base_url=origin,viewport={"width":1350,"height":950})
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        for url in ("/api/live","/api/streams","/api/coverage"):
            assert page.request.get(url).ok
            assert page.request.post(url).status==405
        assert page.request.get("/api/streams-ready").status==404
        page.goto("/credits#coverage")
        expect(page.locator(".coverage-table a")).to_have_count(9)
        page.locator(".coverage-table").get_by_role("link",name="Twitch").click()
        expect(page.locator(".channel-list button")).to_have_count(45)
        page.goto("/streams?channel=duke")
        expect(page.locator(".stream-focus h2")).to_have_text("Duke Dennis")
        expect(page.locator(".channel-list button")).to_have_count(45)
        page.get_by_role("button",name="Followers",exact=True).click()
        page.get_by_role("searchbox").fill("clavicular")
        page.locator(".channel-list button").click()
        page.locator(".stream-focus .see-all").click()
        expect(page.locator(".selected-creator")).to_contain_text("Clavicular")
        page.locator(".other-sources summary").click()
        page.locator(".secondary-data>summary").click()
        for name in ("Lemmy","Hacker News","Dailymotion","PeerTube"):
            page.get_by_role("button",name=name,exact=True).click()
            expect(page.get_by_role("button",name=name,exact=True)).to_have_attribute("aria-pressed","true")
        page.locator(".coverage-panel summary").first.click()
        expect(page.locator(".coverage-panel details").first.get_by_text("Search data")).to_be_visible()
        page.locator(".coverage-panel .see-all").click()
        expect(page.locator(".stream-focus h2")).to_have_text("Clavicular")

        def point(t,count):
            return dict(at=t,session="11",viewers=count,secondary=count,followers=503,check="close",started=90)

        sample=dict(login="sample",name="Sample",account="22",symbol=None,status="fresh",history=[point(100,1300)])
        data=dict(asOf=110,channels=[sample])
        page.route("**/api/streams",lambda r:r.fulfill(json=data))
        page.set_viewport_size({"width":360,"height":800})
        page.goto("/streams")
        page.get_by_role("button",name="Higher",exact=True).click()
        expect(page.locator(".call-history")).to_contain_text("Pending")
        page.reload()
        expect(page.locator(".call-box")).to_contain_text("You called higher")
        sample["history"].extend([point(t,1400) for t in (400,700,1000,1300)])
        data["asOf"]=1320
        page.reload()
        expect(page.locator(".saved-call")).to_contain_text("Correct")
        expect(page.locator(".view-trail")).to_be_visible()
        page.get_by_role("button",name="Lower",exact=True).click()
        sample["history"].append(dict(point(1600,1100),check="diverged",secondary=9999))
        data["asOf"]=1610
        page.reload()
        expect(page.locator(".saved-call").first).to_contain_text("Void")
        expect(page.locator(".call-history")).to_contain_text("1 / 1 correct")
        expect(page.get_by_role("button",name="Higher",exact=True)).to_be_disabled()
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        page.once("dialog",lambda d:d.accept())
        page.get_by_role("button",name="Clear call history").click()
        expect(page.locator(".saved-call")).to_have_count(0)
        page.unroute("**/api/streams")
        page.route("**/api/streams",lambda r:r.fulfill(status=503,json={}))
        page.reload()
        expect(page.locator("main [role=alert]")).to_contain_text("unavailable")
        page.unroute("**/api/streams")
        page.get_by_role("button",name="Retry").click()
        expect(page.locator(".channel-list button")).to_have_count(45)
        assert not errors,errors
        print("Stream selection, source navigation, fixture scoring, voids, reset and recovery passed.")
        browser.close()


if __name__=="__main__":
    check(sys.argv[1])
