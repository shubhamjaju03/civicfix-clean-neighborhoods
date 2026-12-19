"""Run after npm run build. Only sample records are used."""
import sys
import atexit
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

if len(sys.argv) > 1:
    url = sys.argv[1].rstrip("/")
else:
    preview = subprocess.Popen(["node", "tests/preview.mjs"], stdout=subprocess.PIPE, text=True)
    atexit.register(preview.terminate)
    url = preview.stdout.readline().strip()
    assert url.startswith("http://127.0.0.1:")
output = Path("tmp/pdfs")
output.mkdir(parents=True, exist_ok=True)
with sync_playwright() as engine:
    browser = engine.chromium.launch()
    page = browser.new_page(viewport=dict(width=1440, height=1050))
    page.set_default_timeout(10000)
    page.on("pageerror", lambda exc: print(str(exc),flush=True))
    page.on("console", lambda msg: print(msg.text[:160],flush=True) if msg.type=="error" and "ERR_FAILED" not in msg.text else None)
    page.route("https://*.tile.openstreetmap.org/**", lambda route: route.abort())
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    def go(path):
        page.goto(url + path, wait_until="domcontentloaded")
        expect(page.locator("h1").first).to_be_visible()
        assert page.url == url + path, page.url

    def click(text):
        page.get_by_text(text, exact=True).first.click()

    def shot(name):
        page.screenshot(path=output / (name + ".png"), full_page=True, animations="disabled")

    go("/")
    expect(page.locator("article")).to_have_count(9)
    expect(page.locator("article").filter(has_text="Open manhole").locator(".cardEnd b")).to_have_text("75")
    shot("desktop")
    page.screenshot(path=output/"cover.png")
    for width in [320, 390, 768, 1024, 1440]:
        page.set_viewport_size(dict(width=width, height=900))
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width
        if width == 390:
            shot("mobile")
            page.screenshot(path=output/"phone.png")
            page.get_by_label("Menu",exact=True).click()
            click("Rewards")
            expect(page.locator("h1")).to_have_text("CivicRewards")
            page.go_back()
            page.locator("article").first.wait_for()
    for category in ["Pothole", "Streetlight", "Garbage", "Water", "Drainage", "Safety"]:
        go("/issues/" + category.lower())
        cards = page.locator("article .category").all_text_contents()
        assert cards and set(cards) == {category}, (category, cards)
    print("six direct category pages and five viewport widths OK", flush=True)
    click("Water")
    click("Map")
    expect(page.locator(".pin")).to_have_count(1)
    page.go_back()
    expect(page.locator("article .category")).to_have_text("Water")
    page.go_forward()
    expect(page.locator(".pin")).to_have_count(1)
    go("/map")
    expect(page.locator(".pin")).to_have_count(9)
    click("List")
    page.get_by_label("Search reports").fill("nonexistent")
    click("Clear filters")
    expect(page.locator("article")).to_have_count(9)
    go("/mission-control")
    click("Riverfront")
    expect(page.locator(".chart div")).to_have_count(6)
    shot("mission")
    go("/public-impact")
    expect(page.locator(".ring")).to_contain_text("83.1%")
    go("/rewards")
    click("Open sample wallet")
    click("Request ₹10")
    expect(page.get_by_text("Pending review")).to_be_visible()
    go("/report")
    click("Try a sample report")
    click("Submit report")
    expect(page.locator("h1")).to_have_text("Loose paving near the park")
    page.get_by_label("Community update").fill("Temporary cones are in place.")
    click("Post update")
    page.get_by_text("Temporary cones are in place.", exact=True).wait_for()
    page.reload()
    expect(page.locator(".updates")).to_contain_text("Temporary cones")
    go("/operations")
    expect(page.locator("h1")).to_have_text("Operations sign-in")
    go("/issues/40404")
    expect(page.locator("h1")).to_have_text("Report unavailable")
    go("/report")
    page.context.set_offline(True)
    page.reload()
    page.get_by_label("Short title").fill("Offline sample")
    click("Save draft")
    page.reload()
    expect(page.get_by_label("Short title")).to_have_value("Offline sample")
    page.context.set_offline(False)
    print("missing report and offline draft OK",flush=True)
    go("/operations")
    print("navigation, forms, insights, wallet and reload OK", flush=True)
    for key in ["volunteer", "officer", "admin", "finance", "manager", "moderator", "auditor"]:
        go("/sign-in")
        expect(page.locator("[name=email]")).to_have_value("")
        page.locator("[name=email]").fill(key + "@civicfix.demo")
        page.locator("[name=password]").fill(key+"123")
        page.get_by_role("button", name="Sign in", exact=True).click()
        page.wait_for_url(url + "/operations")
        page.locator(".queue").first.wait_for()
        if key=="volunteer":
            page.reload()
            click("Open manhole near the crossing")
            click("Simulate GPS check-in")
            page.get_by_label("Local witnesses").select_option("4")
            page.get_by_label("Witness finding").select_option("pre_existing")
            click("Record verification")
            expect(page.locator(".badge")).to_have_text("Verified")
            go("/operations")
        if key=="officer":
            click("Open manhole near the crossing")
            for action in ("Start work", "Mark resolved"):
                page.get_by_label("Reason").fill("Demo site reviewed")
                click(action)
            expect(page.locator(".badge")).to_have_text("Resolved")
            shot("resolved")
            go("/operations")
        if key=="admin":
            with page.expect_download() as download:
                click("Export CSV")
            assert "priority" in download.value.path().read_text(encoding="utf-8")
        page.get_by_role("main").get_by_text("Sign out", exact=True).click()
        page.wait_for_url(url+"/")
    assert not errors, errors
    print("all seven sign-ins, sign-out, verification, closure and CSV OK",flush=True)
    browser.close()
