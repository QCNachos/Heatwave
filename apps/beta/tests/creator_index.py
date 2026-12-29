"""Direct calculator examples and proof the index is independent of article traffic."""
import os, sys
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page=browser.new_page(base_url=sys.argv[1],viewport={"width":1340,"height":920})
    requests=[]
    page.on("request",lambda r:requests.append(r.url))
    page.on("pageerror",lambda e:requests.append("error/"+str(e)))
    page.goto("/",wait_until="networkidle")
    expect(page.locator(".ix-board")).to_be_visible()
    page.get_by_role("link",name="Check the math").click()
    expect(page.locator(".ix-answer")).to_contain_text("115.00")
    page.get_by_label("Twitch end").fill("8,000")
    expect(page.locator(".ix-answer")).to_contain_text("95.00")
    page.get_by_label("YouTube start").fill("")
    expect(page.locator(".ix-answer")).to_contain_text("Fill every")
    page.get_by_role("button",name="YouTube",exact=True).click()
    expect(page.locator(".ix-answer")).to_contain_text("80.00")
    page.get_by_text("Reset example").click()
    expect(page.locator(".ix-answer")).to_contain_text("115.00")
    page.get_by_text("Check a creator in two tabs").click()
    page.get_by_label("Creator links").select_option("1")
    expect(page.locator(".ix-manual a").first).to_have_attribute("href","https://www.twitch.tv/ishowspeed")
    page.get_by_text("Lock start & time 15 minutes").click()
    expect(page.get_by_label("Twitch start")).to_be_disabled()
    expect(page.get_by_label("Twitch end")).to_have_value("")
    expect(page.get_by_label("Twitch end")).to_be_disabled()
    page.get_by_text("Unlock").click()
    expect(page.get_by_label("Twitch start")).to_be_enabled()
    for route in ("/creator-index","/"):
        page.goto(route,wait_until="networkidle")
        for w in [1340,930,800,720,390,320]:
            page.set_viewport_size({"width":w,"height":910})
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"),(route,w)
    def point(t,v):
        return dict(at=t,viewers=v,secondary=v,session="10",started=80,check="close",followers=12345)
    channel=dict(status="fresh",name="Test Channel",login="example",account="19",symbol=None,
                 history=[point(100,100),point(400,105),point(700,110),point(1000,120)])
    data=dict(asOf=1010,channels=[channel])
    page.route("**/api/streams",lambda r:r.fulfill(json=data))
    page.goto("/creator-index")
    expect(page.locator(".ix-row b")).to_have_text("120.00")
    page.locator(".ix-board summary").click()
    expect(page.locator(".ix-receipt")).to_contain_text("120 ÷ 100 × 100")
    channel["history"][2]["check"]="diverged"
    page.reload()
    expect(page.locator(".ix-row b")).to_have_text("—")
    assert not any("/api/attention" in url or url.startswith("error/") for url in requests),requests
    browser.close()
    print("Index calculation, missing sources, receipts, mobile sizing and article isolation passed.")
