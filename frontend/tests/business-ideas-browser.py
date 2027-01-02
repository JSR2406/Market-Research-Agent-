"""Synthetic local browser acceptance; no backend/provider access."""
import os, subprocess, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
ORIGIN="http://127.0.0.1:17682"
server=subprocess.Popen(["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","17682"],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env={**os.environ,"NEXT_TELEMETRY_DISABLED":"1"})
try:
    for _ in range(60):
        if server.poll() is not None: raise RuntimeError("Local server stopped")
        try:
            with urllib.request.urlopen(ORIGIN,timeout=1) as r:
                if r.status==200: break
        except OSError: time.sleep(.25)
    else: raise RuntimeError("Local server not ready")
    with sync_playwright() as p:
        kwargs={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--no-proxy-server"]}
        if os.getenv("CHROMIUM_PATH"): kwargs["executable_path"]=os.environ["CHROMIUM_PATH"]
        browser=p.chromium.launch(**kwargs)
        page=browser.new_page(viewport={"width":1280,"height":900},reduced_motion="reduce")
        external=[]; errors=[]
        page.on("pageerror", lambda err: errors.append(str(err)))
        def intercept(route):
            if route.request.url.startswith(ORIGIN+"/"): route.continue_()
            else: 
                external.append(route.request.url)
                route.abort()
        page.route("**/*",intercept)
        page.goto(ORIGIN)
        page.get_by_role("link",name="Find business ideas").click()
        expect(page.get_by_role("heading",name="Find a business you can start")).to_be_visible()
        expect(page.locator(".ideas-catalog article")).to_have_count(24)
        page.get_by_role("button",name="Show 24 more ideas").click()
        expect(page.locator(".ideas-catalog article")).to_have_count(48)
        page.get_by_label("Available startup budget").fill("50000")
        page.get_by_label("Business category").select_option("Retail")
        page.get_by_label("Preferred workspace").select_option("Home")
        page.get_by_label("Only within example budget").check()
        page.get_by_role("button",name="Remove Home tiffin service").click()
        page.get_by_label("Search ideas").fill("online")
        page.locator(".ideas-catalog article").filter(has_text="Curated online resale").get_by_role("button",name="Compare idea").click()
        seller=page.locator(".ideas-compare article").filter(has_text="Instagram / WhatsApp product seller")
        page.get_by_label("Sales scenario").select_option("1")
        expect(seller.get_by_text("₹13,500 · 30.0%",exact=True)).to_be_visible()
        seller.get_by_label("Shipping paid per unit").fill("300")
        seller.get_by_label("Packaging per unit").fill("25")
        seller.get_by_label("Monthly units sold").fill("40")
        expect(seller.get_by_text("-₹7,600 · -42.2%",exact=True)).to_be_visible()
        expect(seller.get_by_text("Not attainable at this unit contribution")).to_be_visible()
        page.get_by_label("Sales scenario").select_option("0.6")
        expect(seller.get_by_text("24",exact=True)).to_be_visible()
        page.get_by_label("State or union territory").select_option("Maharashtra")
        page.get_by_label("Business stage").select_option("Starting")
        expect(page.get_by_role("heading",name="Explore support for Maharashtra")).to_be_visible()
        expect(page.get_by_role("link",name="Find state policies and approval resources for Maharashtra")).to_have_attribute("href","https://www.nsws.gov.in/portal/maharashtra")
        expect(page.get_by_text("Prepare an itemized project estimate",exact=False)).to_be_visible()
        page.get_by_label("State or union territory").select_option("Kerala")
        expect(page.get_by_role("link",name="Find state policies and approval resources for Kerala")).to_have_attribute("href","https://www.nsws.gov.in/state-list")
        page.get_by_label("State or union territory").select_option("Maharashtra")
        page.get_by_label("Only within example budget").uncheck()
        page.get_by_label("Search ideas").fill("")
        page.get_by_label("Business category").select_option("Waste & circular economy")
        page.get_by_label("Planning format (not a cost estimate)").select_option("Existing tools / service-led")
        page.get_by_label("Unpriced ideas only").check()
        waste_card=page.locator(".ideas-catalog article").filter(has_text="Household dry recyclable pickup coordination")
        expect(waste_card.get_by_text("Enter local quotes",exact=True)).to_be_visible()
        expect(waste_card.get_by_text("Affordability unknown",exact=False)).to_be_visible()
        waste_card.get_by_role("button",name="Compare idea").click()
        waste_compare=page.locator(".ideas-compare article").filter(has_text="Household dry recyclable pickup coordination")
        expect(waste_compare.get_by_text("Unknown or invalid values",exact=False)).to_be_visible()
        expect(waste_compare.get_by_label("Equipment (₹)")).to_have_value("")
        assert waste_compare.get_by_text("Modeled operating profit / margin").count()==0
        out=ROOT/"review-screenshots";out.mkdir(exist_ok=True)
        page.screenshot(path=str(out/"business-discovery-desktop.png"),full_page=True)
        page.locator("#catalog-title").scroll_into_view_if_needed()
        page.screenshot(path=str(out/"waste-micro-desktop.png"))
        page.set_viewport_size({"width":360,"height":800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "Mobile horizontal overflow"
        expect(seller.get_by_role("heading",name="Instagram / WhatsApp product seller")).to_be_visible()
        page.screenshot(path=str(out/"business-discovery-mobile.png"),full_page=True)
        waste_card.scroll_into_view_if_needed()
        page.screenshot(path=str(out/"waste-micro-mobile.png"))
        page.get_by_role("link",name="Explore 1,243 official regional ODOP records and public payment context").click()
        expect(page.get_by_role("heading",name="Explore district product opportunities")).to_be_visible()
        expect(page.get_by_text("62,05,605 registered merchants on PhonePe",exact=True)).to_be_visible()
        page.get_by_label("State / UT").select_option("Andhra Pradesh")
        page.get_by_label("District search").fill("Bapatla")
        page.get_by_label("Product search").fill("Cotton Bags")
        regional=page.locator(".ideas-catalog article").filter(has_text="Cotton Bags")
        expect(regional.get_by_text("Source record #18 · PDF p. 2")).to_be_visible()
        regional.get_by_role("button",name="Explore lawful finished-goods resale quote").click()
        expect(page.get_by_text("Unknown or invalid values; no modeled profit",exact=False)).to_be_visible()
        page.get_by_label("State / UT").select_option("Gujarat")
        expect(page.get_by_text("21,66,642 registered merchants on PhonePe",exact=True)).to_be_visible()
        page.get_by_label("Product search").fill("")
        page.get_by_label("District search").fill("")
        page.set_viewport_size({"width":1280,"height":900})
        page.screenshot(path=str(out/"official-regional-desktop.png"),full_page=True)
        page.set_viewport_size({"width":360,"height":800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.get_by_role("heading",name="Digital-payment ecosystem context").scroll_into_view_if_needed()
        page.screenshot(path=str(out/"official-regional-mobile.png"))
        assert not errors,errors
        browser.close()
    print("PASS: home entry, search/filters, two ideas, budget, shipping/packaging/volume recalculation, loss and mobile viewport; external network intercepted.")
finally:
    server.terminate()
    try: server.wait(timeout=10)
    except subprocess.TimeoutExpired: server.kill()
