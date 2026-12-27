"""Check that every quote in site_facts.json is still on cynbit.in, word for word. Usage: python scripts/check_facts.py"""
import json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
FACTS = json.loads((Path(__file__).resolve().parent.parent / "copilot" / "data" / "site_facts.json").read_text(encoding="utf-8"))
plain = lambda text: re.sub(r"\s+", " ", text.replace("’", "'").replace("‘", "'")).lower()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page, missing = browser.new_page(), []
    page.route("**/*", lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_())
    for path in dict.fromkeys(f["page"] for f in FACTS):
        page.goto(f"https://cynbit.in/{path}", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2500)
        text = plain(page.evaluate("document.body.textContent") + " " + page.inner_text("body"))
        missing += [f["id"] for f in FACTS if f["page"] == path and plain(f["quote"]) not in text]
    browser.close()
print(f"{len(FACTS) - len(missing)} of {len(FACTS)} quotes found on cynbit.in", *(["Missing:", *missing] if missing else []))
sys.exit(bool(missing))
