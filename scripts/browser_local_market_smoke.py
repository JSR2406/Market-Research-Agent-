"""Mobile browser smoke for a running Saathi frontend and its normal API.

Use a test deployment or local instance. The shop and map point are synthetic
demo inputs (the point is a public location), never a user's private location.
Default mocks map tiles and can test configured or unavailable provider states.
Set SAATHI_LIVE_MAP=1 to load the real OpenStreetMap embed once.
"""
import os
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = os.getenv("SAATHI_WEB_URL", "http://localhost:3000").rstrip("/")
BROWSER = os.getenv("SAATHI_CHROMIUM")
LIVE_MAP = os.getenv("SAATHI_LIVE_MAP") == "1"
MOCK_API = os.getenv("SAATHI_MOCK_MAP_API") == "1"
expect.set_options(timeout=25_000)

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        **({"executable_path": BROWSER} if BROWSER else {}),
        headless=True,
    )
    page = browser.new_page(viewport={"width": 390, "height": 844}, locale="en-IN")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.add_init_script("""localStorage.setItem('grameenai_profile', JSON.stringify({
      location: 'Pune, Maharashtra', business: 'Shop / stall', offering: 'tea stall'
    }));""")
    if not LIVE_MAP:
        page.route("https://www.openstreetmap.org/export/embed.html?*", lambda route: route.fulfill(
            status=200, content_type="text/html", body="<h1>OpenStreetMap embed fixture</h1>",
        ))
    if MOCK_API:
        page.route("**/api/local-market/status", lambda route: route.fulfill(
            json={"nearby_enabled": True}, headers={"access-control-allow-origin": "*"},
        ))
        page.route("**/api/local-market/nearby", lambda route: route.fulfill(
            status=503, headers={"access-control-allow-origin": "*"}, json={},
        ))
    map_requests = []
    page.on("request", lambda request: map_requests.append(request.url)
            if request.url.startswith("https://www.openstreetmap.org/export/") else None)
    page.goto(BASE + "/research", wait_until="domcontentloaded")
    page.get_by_role("link", name="Local Market Explorer", exact=True).click()
    market = page.locator("#local-market")
    expect(market.get_by_label("Area to explore")).to_have_value("pune")
    expect(market.get_by_label("Business type")).to_have_value("food")
    expect(market.get_by_role("heading", name="What to check near Pune, Maharashtra")).to_be_visible()
    assert not map_requests, "Map should only load after an explicit action"
    if os.getenv("SAATHI_EXPECT_NEARBY") == "1":
        market.get_by_role("button", name="Find mapped places · food outlets").click()
        expect(market.get_by_role("link", name="Fixture Café")).to_be_visible()
    market.get_by_label("What is this area like?").select_option("residential")
    expect(market.get_by_text("Count visits during a weekday evening", exact=False)).to_be_visible()
    market.get_by_label("What is this area like?").select_option("rural")
    expect(market.get_by_text("Check the weekly market day", exact=False)).to_be_visible()
    market.get_by_label("Business type").select_option("farm")
    expect(market.get_by_text("Visit a mandi or collection point", exact=False)).to_be_visible()
    market.get_by_label("What do you want to check?").select_option("supplies")
    expect(market.get_by_text("Compare written quotes from two agricultural input suppliers", exact=False)).to_be_visible()
    market.get_by_label("Area to explore").select_option("jaipur")
    expect(market.get_by_role("heading", name="What to check near Jaipur, Rajasthan")).to_be_visible()
    show = market.get_by_role("button", name="Show map here")
    if LIVE_MAP:
        with page.expect_response(lambda response: response.url.startswith(
            "https://www.openstreetmap.org/export/embed.html?"
        )) as check:
            show.click()
        assert check.value.ok, check.value.status
    else:
        show.click()
    frame = market.locator("iframe")
    expect(frame).to_be_visible()
    url = urlsplit(frame.get_attribute("src"))
    assert url.hostname == "www.openstreetmap.org"
    assert parse_qs(url.query)["marker"] == ["26.912,75.787"]
    if not LIVE_MAP:
        expect(market.frame_locator("iframe").get_by_role("heading", name="OpenStreetMap embed fixture")).to_be_visible()
    expect(market.get_by_role("link", name="© OpenStreetMap contributors")).to_be_visible()
    market.get_by_label("Area to explore").select_option("custom")
    expect(frame).to_have_count(0)
    market.get_by_label("OpenStreetMap share link (optional)").fill("https://example.org/#map=15/26.912/75.787")
    market.get_by_role("button", name="Use this public pin").click()
    expect(market.get_by_role("alert")).to_contain_text("Paste a full OpenStreetMap link")
    market.get_by_label("OpenStreetMap share link (optional)").fill("https://www.openstreetmap.org/#map=15/18.52012/73.85722")
    market.get_by_role("button", name="Use this public pin").click()
    expect(market.get_by_label("Latitude")).to_have_value("18.52")
    expect(market.get_by_label("Longitude")).to_have_value("73.857")
    expect(market.get_by_role("alert")).to_have_count(0)
    if MOCK_API:
        market.get_by_role("button", name="Find mapped places", exact=False).click()
        expect(market.get_by_text("Nearby listings are temporarily unavailable.", exact=False)).to_be_visible()
    expect(market.get_by_role("link", name="Open in OpenStreetMap")).to_be_visible()
    assert not errors, errors

    hindi = browser.new_page(viewport={"width": 390, "height": 844})
    hindi.add_init_script("localStorage.setItem('grameenai_locale', 'hi')")
    hindi.goto(BASE + "/research", wait_until="domcontentloaded")
    expect(hindi.locator("#local-market").get_by_role("heading", name="आस-पास का बाज़ार")).to_be_visible()
    browser.close()
print("Local Market mobile browser smoke passed.")
