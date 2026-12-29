import os,sys
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page=browser.new_page(base_url=sys.argv[1])
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto("/",wait_until="networkidle")
    page.get_by_role("link",name="Trade V4").click()
    def click(name):
        page.get_by_role("button",name=name,exact=True).click()
    panel=page.locator(".v4-ticket")
    expect(panel).to_contain_text("$1,000.00")
    page.get_by_text("Check this hour’s math").click()
    expect(page.locator(".v4-panel").first).to_contain_text("17,400")
    expect(page.locator(".v4-panel").first).to_contain_text("5,200")
    before=page.locator(".mo-stats strong").first.inner_text()
    page.locator(".v4-open").first.click()
    expect(panel).to_contain_text("$900.00")
    expect(panel).to_contain_text("$9,900.00")
    assert page.locator(".mo-stats strong").first.inner_text()!=before
    click("+1h")
    expect(panel).to_contain_text("Held 1h")
    click("Close position")
    expect(page.locator("table").first).to_contain_text("Closed")
    click("Reset")
    page.locator(".v4-open").last.click()
    click("+24h")
    expect(page.locator("table").first).to_contain_text("Loss cap")
    expect(panel).to_contain_text("$900.00")
    click("30 days")
    click("Play")
    expect(page.locator(".v4-panel").first).to_contain_text("H13 / 720")
    click("Pause")
    for name in ["Twitch","YouTube"]:
        click(name)
        click("$250")
        page.locator(".v4-open").first.click()
        click("+24h")
        expect(page.locator("table").first).to_contain_text("Long $250")
    for w in [320,390,712,780,900,1000,1280]:
        page.set_viewport_size({"width":w,"height":850})
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"),w
    assert not errors,errors
    browser.close()
    print("V4 mark impact, trade lifecycle, caps, autoplay, archives and layout passed.")
