"""Test the public beta on a throwaway stack. This inserts an example.org signup."""
import argparse
import os
import shutil

from playwright.sync_api import expect, sync_playwright


def check(base_url: str) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or shutil.which("chromium")
        )
        page = browser.new_page(base_url=base_url, viewport={"width": 1440, "height": 920})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto("/")
        expect(page.get_by_role("slider")).to_be_visible()
        page.get_by_role("button", name="Next creator").click()
        expect(page.get_by_role("heading", name="Kai Cenat")).to_be_visible()
        page.get_by_role("button", name="7D").click()
        plot = page.get_by_role("slider")
        expect(plot).to_have_attribute("aria-valuemax", "6")
        plot.press("ArrowLeft")
        expect(plot).to_have_attribute("aria-valuenow", "5")
        page.get_by_role("link", name="View market", exact=True).click()
        expect(page.get_by_role("heading", name="Kai Cenat")).to_be_visible()
        page.get_by_role("button", name="Save Kai Cenat to watchlist").click()
        page.get_by_role("link", name="All markets").click()
        expect(page.get_by_role("searchbox")).to_be_visible()
        page.reload(wait_until="networkidle")
        page.get_by_role("button", name="Watchlist", exact=True).click()
        expect(page.locator(".market-link")).to_have_count(1)
        page.get_by_role("button", name="Most viewed").click()
        expect(page.locator(".market-link")).to_have_count(20)
        page.get_by_role("searchbox").fill("MRBEAST")
        expect(page.locator(".market-link")).to_have_count(1)
        page.get_by_role("searchbox").fill("no results")
        page.get_by_role("button", name="Clear filters").click()
        page.get_by_role("button", name="Gainers").click()
        expect(page.locator(".market .down")).to_have_count(0)
        page.get_by_role("button", name="Losers").click()
        expect(page.locator(".market .up")).to_have_count(0)

        page.set_viewport_size({"width": 375, "height": 812})
        page.locator("header").get_by_role("button", name="Join waitlist").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Email address").fill("heatwave-tests@example.org")
        dialog.get_by_role("checkbox").check()
        dialog.get_by_role("button", name="Join waitlist").click()
        expect(dialog.get_by_text("You’re on the list.")).to_be_visible()
        dialog.get_by_role("button", name="Close").click()
        page.get_by_role("button", name="Menu").click()
        page.get_by_role("link", name="Replay", exact=True).click()
        for i in range(5):
            expect(page.get_by_text("Hidden creator")).to_be_visible()
            page.get_by_role("button", name="Short · Fall" if i % 2 else "Long · Rise").click()
            expect(page.get_by_role("link", name="Verify data")).to_be_visible()
            page.get_by_role("button", name="Next round" if i < 4 else "See results").click()
        expect(page.get_by_text("Final score")).to_be_visible()
        expect(page.locator('main a[href^="/markets/"]')).to_have_count(5)
        page.get_by_role("button", name="Play again").click()
        expect(page.get_by_text("Round 1 / 5")).to_be_visible()
        for url in ("/", "/markets", "/replay", "/portfolio", "/markets/ADDISON", "/guide", "/credits"):
            page.goto(url, wait_until="networkidle")
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), url
            assert page.evaluate("Array.from(document.images).every(img => img.naturalWidth > 0)"), url

        page.route("**/api/attention", lambda route: route.fulfill(status=503, json={"error": "down"}))
        page.goto("/markets")
        expect(page.locator(".offline")).to_contain_text("paused")
        page.unroute("**/api/attention")
        page.get_by_role("button", name="Retry").click()
        expect(page.locator(".market-link")).to_have_count(20)
        assert not errors, errors
        browser.close()
        print("Discovery, watchlist, mobile signup, replay, images and offline recovery passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url")
    check(parser.parse_args().base_url)
