import os,sys
from playwright.sync_api import sync_playwright,expect
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page=browser.new_page(base_url=sys.argv[1])
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto("/research",wait_until="networkidle")
    stats=page.locator(".mo-stats").first
    expect(stats).to_contain_text("-0.81%")
    page.get_by_role("button",name="One index unit").click()
    expect(stats).to_contain_text("+3.63%")
    page.get_by_role("button",name="6 hours").click()
    expect(stats).to_contain_text("-2.33%")
    page.get_by_role("button",name="Trim both ends").click()
    expect(stats).to_contain_text("+4.44%")
    page.get_by_role("button",name="YouTube").click()
    expect(stats).to_contain_text("+12.95%")
    page.get_by_label("YouTube weight",exact=False).fill("0")
    expect(page.get_by_text("YouTube 0.0% · Twitch 100.0%")).to_be_visible()
    expect(page.locator(".mo-stats").last).to_contain_text("26")
    page.get_by_label("Find a creator").fill("Poki")
    expect(page.locator("table").last.locator("tbody tr")).to_have_count(1)
    expect(page.locator("table").last).to_contain_text("Pokimane")
    for w in [320,390,760,1024,1350]:
        page.set_viewport_size({"width":w,"height":850})
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"),w
    assert not errors,errors
    browser.close()
    print("V3 research, sizing, threshold controls, paired identities and mobile layout passed.")
