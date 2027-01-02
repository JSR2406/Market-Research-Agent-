"""Real-browser, synthetic-only Saarthi UI acceptance against a local API.

Run from repo root after building frontend with NEXT_PUBLIC_API_BASE=http://127.0.0.1:8123
and starting the backend/frontend on 8123/3211. Do not point this test at hosted systems.
"""
import os
import re
import uuid
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

FRONTEND = "http://127.0.0.1:3211"
API = "http://127.0.0.1:8123"
ARTIFACTS = Path(os.getenv("UI_ARTIFACTS", "/tmp/saathi-ui"))
ARTIFACTS.mkdir(parents=True, exist_ok=True)


def context(browser, width, reduced_motion="no-preference"):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion=reduced_motion)
    ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith((FRONTEND + "/", API + "/")) else route.abort())
    return ctx


def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        desktop = context(browser, 1440)
        page = desktop.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(FRONTEND)
        expect(page.get_by_role("heading", name="Your business. A clearer way forward.")).to_be_visible()
        expect(page.get_by_text("Illustrative workflow · not a live report")).to_be_visible()
        assert page.locator('link[rel="icon"]').count() >= 1
        no_overflow(page)
        page.screenshot(path=str(ARTIFACTS / "saathi-home-desktop.png"), full_page=True, animations="disabled")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement !== document.body")
        page.get_by_role("link", name="Start Research", exact=True).first.click()
        expect(page).to_have_url(FRONTEND + "/research")
        expect(page.get_by_role("button", name=re.compile("Business Check-up")).first).to_be_visible()
        example = page.get_by_text("Vegetable seller in rural Maharashtra, earning ₹15k/month", exact=True).first
        expect(example).to_be_visible()
        example.click()
        assert "Vegetable seller" in page.locator("textarea").first.input_value()
        no_overflow(page)
        page.goto(FRONTEND + "/schemes")
        expect(page.get_by_role("heading", name="Government Schemes for Small Businesses")).to_be_visible()
        no_overflow(page)
        page.goto(FRONTEND + "/workspace")
        expect(page).to_have_url(FRONTEND + "/workspace/login")
        assert desktop.request.get(API + "/api/advisor/auth/me").status == 401
        assert desktop.request.get(API + "/api/advisor/clients").status == 401
        email = "ui-review-" + uuid.uuid4().hex + "@example.invalid"
        password = "Test-Synthetic-" + uuid.uuid4().hex
        page.get_by_role("button", name="Create account", exact=True).first.click()
        page.locator("#advisor-email").fill(email)
        page.locator("#advisor-pass").fill(password)
        page.locator("#advisor-name").fill("Synthetic UI Review")
        page.get_by_role("button", name="Show password").click()
        expect(page.locator("#advisor-pass")).to_have_attribute("type", "text")
        page.get_by_role("button", name="Hide password").click()
        expect(page.locator("#advisor-pass")).to_have_attribute("type", "password")
        page.locator("form").get_by_role("button", name="Create account", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("Account created")
        page.locator("#advisor-pass").fill("wrong-password")
        page.locator("form").get_by_role("button", name="Sign in", exact=True).click()
        expect(page.locator(".saathi-auth-error")).to_contain_text("Invalid email or password")
        page.screenshot(path=str(ARTIFACTS / "saathi-login-desktop.png"), full_page=True, animations="disabled")
        page.locator("#advisor-pass").fill(password)
        page.locator("form").get_by_role("button", name="Sign in", exact=True).click()
        expect(page).to_have_url(FRONTEND + "/workspace")
        expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
        expect(page.get_by_text("No clients yet. Add your first client to get started.")).to_be_visible()
        token = page.evaluate("localStorage.getItem('advisor_token')")
        assert token and desktop.request.get(API + "/api/advisor/auth/me", headers={"Authorization": f"Bearer {token}"}).status == 200
        page.reload()
        expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
        no_overflow(page)
        page.screenshot(path=str(ARTIFACTS / "saathi-workspace-desktop.png"), full_page=True, animations="disabled")
        page.get_by_role("button", name="Sign out", exact=True).click()
        expect(page).to_have_url(FRONTEND + "/workspace/login")
        assert desktop.request.get(API + "/api/advisor/auth/me", headers={"Authorization": f"Bearer {token}"}).status == 401
        assert not page.evaluate("localStorage.getItem('advisor_token')")
        assert not errors, errors
        desktop.close()
        for width, motion in [(390, "no-preference"), (1440, "reduce")]:
            ctx = context(browser, width, motion)
            page = ctx.new_page()
            page.goto(FRONTEND)
            expect(page.get_by_role("heading", name="Your business. A clearer way forward.")).to_be_visible()
            no_overflow(page)
            if width == 390:
                page.screenshot(path=str(ARTIFACTS / "saathi-home-mobile.png"), full_page=True, animations="disabled")
                page.get_by_role("button", name="Open menu").click()
                expect(page.get_by_role("link", name="Schemes", exact=True).last).to_be_visible()
                page.locator("#site-mobile-menu").get_by_label("Project language").select_option("hi")
                expect(page.get_by_role("heading", name="आपका बिज़नेस। आगे का साफ़ रास्ता।")).to_be_visible()
                no_overflow(page)
                page.goto(FRONTEND + "/workspace/login")
                expect(page.locator("#advisor-email")).to_be_visible()
                no_overflow(page)
                page.screenshot(path=str(ARTIFACTS / "saathi-login-mobile.png"), full_page=True, animations="disabled")
            else:
                assert page.locator(".saathi-workflow-preview").evaluate("el => getComputedStyle(el).animationName") == "none"
            ctx.close()
        browser.close()
    print("PASS desktop/reduced-motion/mobile, navigation, quick example, real isolated signup/login/rejection/reload/logout/revocation")


if __name__ == "__main__":
    main()
