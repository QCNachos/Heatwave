"""Run with python tests/practice.py http://localhost:3000 and a refreshed beta API."""
import argparse
import os
import shutil

from playwright.sync_api import expect, sync_playwright


def check(base_url: str) -> None:
    with sync_playwright() as playwright:
        chromium = os.getenv("CHROMIUM_PATH") or shutil.which("chromium")
        browser = playwright.chromium.launch(executable_path=chromium, headless=True)
        account = browser.new_context(base_url=base_url, viewport={"width": 390, "height": 844})
        response = account.request.get("/api/attention")
        assert response.ok, f"Cannot read attention feed (HTTP {response.status})"
        feed = response.json()
        symbol = next((
            item["symbol"] for item in feed["markets"]
            if item["status"] == "fresh" and item["views"] and item["views"] > 0
        ), None)
        assert symbol, "No fresh view counts. Run the attention worker before the practice smoke test."

        # Pin the actual response so a new UTC print mid-test cannot change the expected P&L.
        account.route("**/api/attention", lambda route: route.fulfill(json=feed))
        page = account.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"/markets/{symbol}")
        trade = page.get_by_role("form", name="Practice trade")
        stake = trade.get_by_label("Stake in practice credits")
        submit = trade.get_by_role("button", name=f"Open long on {symbol}")
        expect(submit).to_be_enabled()
        for invalid in ["-1", "0", "1e3", "2.012", "10000"]:
            stake.fill(invalid)
            expect(submit).to_be_disabled()
        stake.fill("1000")
        expect(submit).to_be_enabled()
        submit.click()
        expect(trade.get_by_role("status")).to_contain_text(f"Opened long on {symbol}")
        page.reload()
        expect(trade).to_contain_text("8,999.75")
        trade.get_by_role("link", name="Portfolio").click()
        close = page.get_by_role("button", name="Close", exact=True)
        expect(close).to_be_enabled()
        expect(page.get_by_text("-0.50", exact=True).first).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile overflow"

        guest_browser = playwright.chromium.launch(executable_path=chromium, headless=True)
        other = guest_browser.new_context(base_url=base_url)
        guest = other.new_page()
        guest.goto("/portfolio")
        expect(guest.get_by_role("heading", name="No open positions")).to_be_visible()
        expect(guest.get_by_text("10,000.00", exact=True)).to_have_count(2)

        close.click()
        confirm = page.get_by_role("dialog")
        expect(confirm).to_contain_text("999.75")
        confirm.get_by_role("button", name="Confirm close").click()
        expect(page.get_by_role("heading", name="No open positions")).to_be_visible()
        page.reload()
        expect(page.get_by_text("9,999.50", exact=True)).to_have_count(2)

        page.goto(f"/markets/{symbol}")
        trade.get_by_role("button", name="Short", exact=True).click()
        stake.fill("1000")
        trade.get_by_role("button", name=f"Open short on {symbol}").click()
        expect(trade.get_by_role("status")).to_contain_text(f"Opened short on {symbol}")

        # Simulate loss of freshness without changing the counts. An exit needs extra consent.
        for market in feed["markets"]:
            if market["symbol"] == symbol:
                market["status"] = "stale"
        page.reload()
        expect(submit).to_be_disabled()
        expect(trade.get_by_role("alert")).to_contain_text("paused")
        trade.get_by_role("link", name="Portfolio").click()
        close.click()
        confirm.get_by_role("button", name="Close at stale count").click()
        expect(page.get_by_text("9,999.00", exact=True)).to_have_count(2)
        page.get_by_role("button", name="Reset portfolio").click()
        confirm.get_by_role("button", name="Erase and reset").click()
        expect(page.get_by_text("10,000.00", exact=True)).to_have_count(2)
        assert not errors, errors
        guest_browser.close()
        browser.close()
        print(f"Practice smoke passed for {symbol}: validation, persistence, isolation, both sides, stale exits, reset.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url")
    check(parser.parse_args().base_url)
