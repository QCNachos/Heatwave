"""Read-only browser checks against the public app. A CSV must never leave this tab."""
import os
import shutil
import sys

from playwright.sync_api import expect, sync_playwright


def check(origin):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or shutil.which("chromium"))
        page = browser.new_page(base_url=origin, viewport={"width": 1440, "height": 950})
        errors, outgoing = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda req: outgoing.append(req.url + (req.post_data or "")))
        r = page.request.get("/api/social")
        assert r.ok and len(r.json()["creators"]) == 20
        assert page.request.post("/api/social").status == 405
        assert page.request.get("/api/social-ready").status == 404
        page.goto("/social", wait_until="networkidle")
        expect(page.locator(".creator-list a")).to_have_count(20)
        expect(page.locator(".selected-creator")).to_contain_text("MrBeast")
        if page.locator(".videos .more").count():
            page.locator(".videos .more").click()
            assert page.locator(".videos a.video-row").count() > 3
            page.get_by_role("button", name="Show fewer").click()
        page.locator(".other-sources summary").click()
        page.get_by_role("button", name="Bluesky").click()
        page.get_by_role("searchbox").fill("sophie")
        expect(page.locator(".creator-list a")).to_have_count(1)
        page.locator(".creator-list a").click()
        expect(page.locator(".selected-creator")).to_contain_text("Sophie Rain")
        expect(page.locator(".videos")).to_contain_text("No verified channel")
        page.locator(".secondary-data>summary").click()
        page.locator(".trend summary").click()
        expect(page.locator(".signal-lines div")).to_have_count(2)
        page.get_by_role("link", name="Article practice market").click()
        expect(page.locator(".social-brief")).to_contain_text("Social feeds")
        page.locator(".social-brief a").click()
        expect(page.locator(".selected-creator")).to_contain_text("Sophie Rain")
        page.set_viewport_size({"width": 375, "height": 812})
        csv = page.get_by_label("X post CSV")
        def load(body):
            csv.set_input_files({"name":"analytics.csv","mimeType":"text/csv","buffer":body.encode()})
        load("Post id,Views,Text\n1942000045661112223,4321,OnlyMyTab")
        expect(page.locator(".x-results")).to_contain_text("4,321")
        expect(page.locator(".x-results a")).to_have_attribute("href","https://x.com/i/status/1942000045661112223")
        assert "OnlyMyTab" not in page.content()
        assert not any("OnlyMyTab" in url or "1942000045661112223" in url for url in outgoing)
        assert "1942000045661112223" not in page.evaluate("JSON.stringify([localStorage,sessionStorage])")
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
        page.get_by_role("button", name="Clear",exact=True).click()
        expect(page.locator(".x-results")).to_have_count(0)
        load("Post ID,Views\n1,-3")
        expect(page.locator(".x-import [role=alert]")).to_be_visible()
        page.route("**/api/social", lambda route: route.fulfill(status=503, json={"error":"down"}))
        page.reload()
        expect(page.locator(".social .warning")).to_contain_text("unavailable")
        expect(page.locator(".creator-list")).to_have_count(0)
        expect(page.get_by_role("button", name="Import X CSV")).to_be_enabled()
        page.unroute("**/api/social")
        page.locator(".social .warning button").click()
        expect(page.locator(".creator-list a")).to_have_count(20)
        page.get_by_role("link", name="How we measure").click()
        expect(page.locator("#social")).to_be_visible()
        assert not errors, errors
        browser.close()
        print("Social selection, counts, mobile, X import privacy, error handling and recovery passed.")


if __name__ == "__main__":
    check(sys.argv[1])
