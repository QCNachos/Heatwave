import os, sys
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page=b.new_page(base_url=sys.argv[1])
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto("/",wait_until="networkidle")
    page.get_by_role("link",name="Try Momentum V2",exact=False).click()
    expect(page.get_by_text("Longs pay shorts in the first",exact=False)).to_be_visible()
    page.get_by_label("Entry pressure").fill("-40")
    expect(page.get_by_text("Shorts pay longs in the first",exact=False)).to_be_visible()
    for name in ["Twitch","YouTube"]:
        page.get_by_role("button",name=name+" · archive").click()
        page.get_by_label("Entry hour").fill("12")
        expect(page.get_by_label("Hours held")).to_have_value("1")
        page.get_by_label("Entry hour").fill("4")
        page.get_by_label("Hours held").fill("6")
    page.get_by_text("Show hourly receipts").click()
    page.get_by_role("button",name="60 / 35 / 5").click()
    answer=page.locator('[aria-live="polite"].accent')
    expect(answer).to_contain_text("25.85000")
    page.get_by_label("YouTube reading 2").fill("90000")
    expect(answer).to_contain_text("Check whole weights")
    page.get_by_role("button",name="Reset",exact=True).click()
    expect(answer).to_contain_text("26.00000")
    for width in [1280,770,390,320]:
        page.set_viewport_size({"width":width,"height":850})
        assert not page.evaluate('document.documentElement.scrollWidth>window.innerWidth'),width
    assert not errors,errors
    b.close()
    print("Momentum paper quotes, archived inputs, calculator and mobile layout passed.")
