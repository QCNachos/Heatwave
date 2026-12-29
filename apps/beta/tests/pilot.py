"""Run against a refreshed, disposable pilot database with Atom enabled."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page=browser.new_page(base_url=sys.argv[1],viewport={"width":390,"height":820})
    data=page.request.get("/api/social").json()
    assert data["community"] is False
    current=[c for c in data["creators"] if c["youtube"]["status"]=="fresh"]
    assert current, "Wait for the first successful Atom response."
    sample=current[0]
    page.goto("/social?creator="+sample["symbol"])
    page.get_by_role("button",name="YouTube",exact=True).click()
    expect(page.locator(".videos")).to_contain_text("Public feed")
    expect(page.locator(".videos .video-row a, .videos a.video-row").first).to_have_attribute("href",sample["youtube"]["videos"][0]["url"])
    expect(page.locator(".other-sources,.secondary-data")).to_have_count(0)
    for w in (320,390,768,1280):
        page.set_viewport_size({"width":w,"height":860})
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"),w
    page.goto("/credits#coverage")
    expect(page.locator(".coverage-table a")).to_have_count(2)
    browser.close()
    print("Pilot routing, real YouTube uploads, layout and coverage passed.",len(current),"current channels.")
