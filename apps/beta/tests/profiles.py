import os,sys
from playwright.sync_api import sync_playwright, expect
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    p=b.new_page(base_url=sys.argv[1],viewport={"width":390,"height":820})
    requests=[]
    p.on("request",lambda r: requests.append(r.url+(r.post_data or "")))
    p.goto("/social",wait_until="networkidle")
    expect(p.locator(".leading-platforms")).to_contain_text("60,957,939")
    assert not any("tiktok.com" in r for r in requests)
    p.route("https://www.tiktok.com/**",lambda r:r.fulfill(body="Profile fixture"))
    p.get_by_text("Load TikTok profile").click()
    expect(p.locator("iframe")).to_have_attribute("src","https://www.tiktok.com/embed/@mrbeast")
    p.get_by_text("Close TikTok").click()
    def load(n):
        html=f'<head><meta property="og:url" content="https://www.facebook.com/PrivateTest"><meta property="al:android:url" content="fb://profile/98765987655"><meta property="og:description" content="Name. {n} followers · 12 talking about this."></head><img src="https://example.com/PrivateTest"><script>alert(1)</script>'
        p.get_by_label("Profile HTML").set_input_files({"name":"source.html","mimeType":"text/html","buffer":html.encode()})
    load("1,000")
    expect(p.locator(".inspector")).to_contain_text("1,000")
    load("1,021")
    expect(p.locator(".inspector")).to_contain_text("Change +21")
    assert not any("privatetest" in r.lower() or "98765987655" in r for r in requests)
    assert "privatetest" not in p.evaluate("JSON.stringify([sessionStorage,localStorage])").lower()
    p.get_by_text("Clear profiles").click()
    expect(p.locator(".inspector .profile-result")).to_have_count(0)
    p.locator(".reports summary").click()
    p.get_by_text("Sort by reported views").click()
    expect(p.locator(".reports .video-row").nth(7)).to_contain_text("#6")
    assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    b.close()
    print("Profile privacy, deltas, opt-in embeds and rankings passed.")
