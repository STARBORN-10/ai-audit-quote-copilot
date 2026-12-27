"""Open one page like a visitor would and record measurements and screenshots.

Runs as its own process (`python -m copilot.audit.collector URL OUTPUT`), so a slow or broken site
cannot hang the app.
"""
from __future__ import annotations

import base64
import ipaddress
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from statistics import median
from urllib.parse import urljoin

from . import safety

ROOT = Path(__file__).resolve().parent.parent.parent
PROBE = (Path(__file__).parent / "probe.js").read_text(encoding="utf-8")
STYLE = (Path(__file__).parent / "style.js").read_text(encoding="utf-8")
AGENT = "Mozilla/5.0 (compatible; QuoteCopilotAudit/1.0)"
DESKTOP, MOBILE = {"width": 1440, "height": 900}, {"width": 390, "height": 844}
VITALS = """window.__v = {lcp: null, cls: 0};
new PerformanceObserver(l => { for (const e of l.getEntries()) window.__v.lcp = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true});
new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__v.cls += e.value; }).observe({type: 'layout-shift', buffered: true});"""


def reached_private_network(responses) -> bool:
    """True when any answer came from a private address. Catches redirects and DNS tricks that pass the first check."""
    for response in responses:
        try:
            address = response.server_addr()
        except Exception:  # cached and synthetic responses have no address
            continue
        if address and not ipaddress.ip_address(address["ipAddress"].strip("[]")).is_global:
            return True
    return False


class AuditError(RuntimeError):
    """Message is safe to show to the user."""


def _launch(playwright):
    attempts = [{}, {"channel": "chrome"}, {"channel": "msedge"}]
    attempts += [{"executable_path": p} for p in ("/usr/bin/chromium", "/usr/bin/chromium-browser") if Path(p).exists()]
    for options in attempts:
        try:
            return playwright.chromium.launch(args=["--disable-dev-shm-usage"], **options)
        except Exception:  # try the next installed browser
            continue
    raise AuditError("No browser is installed on this machine.")


def _side_files(context, url: str, allow_private: bool) -> dict:
    found = {}
    for name in ("robots.txt", "sitemap.xml"):
        target = urljoin(url, "/" + name)
        try:
            if not allow_private:
                safety.check(target)
            reply = context.request.get(target, timeout=8000, max_redirects=0)
            found[name] = {"status": reply.status, "text": reply.text()[:3000] if reply.ok else ""}
        except Exception:
            found[name] = {"status": None, "text": ""}
    return found


def collect(url: str, allow_private: bool = False, style_only: bool = False) -> dict:
    """Measure a page on a computer and a phone. With `style_only`, just note how it looks on a computer."""
    from playwright.sync_api import Error, TimeoutError, sync_playwright
    if not allow_private:
        url = safety.check(url)
    result: dict = {"requested_url": url, "collected_at": time.strftime("%Y-%m-%d %H:%M"), "views": {}, "screenshots": {}}

    def guard(route):
        target = route.request.url
        if style_only and route.request.resource_type in ("image", "media", "font"):
            return route.abort()  # colours and layout are enough
        if target.startswith(("data:", "blob:")) or allow_private:
            return route.continue_()
        try:
            safety.check(target)
        except safety.UnsafeURL:
            return route.abort()
        return route.continue_()

    with sync_playwright() as playwright:
        browser = _launch(playwright)
        for label, size in (("desktop", DESKTOP), ("mobile", MOBILE))[: 1 if style_only else 2]:
            phone = label == "mobile"
            context = browser.new_context(viewport=size, is_mobile=phone, has_touch=phone, device_scale_factor=1,
                                          user_agent=None if allow_private else AGENT + (" Mobile" if phone else ""))
            context.route("**/*", guard)
            context.add_init_script(VITALS)
            page = context.new_page()
            traffic = {"bytes": 0, "requests": 0, "errors": 0}
            session = context.new_cdp_session(page)
            session.send("Network.enable")
            session.on("Network.loadingFinished", lambda e: traffic.update(bytes=traffic["bytes"] + e["encodedDataLength"], requests=traffic["requests"] + 1))
            responses: list = []
            page.on("response", responses.append)
            page.on("pageerror", lambda _: traffic.update(errors=traffic["errors"] + 1))
            try:
                reply = page.goto(url, wait_until="domcontentloaded" if style_only else "load", timeout=30000)
            except TimeoutError:
                raise AuditError("The website took too long to load.") from None
            except Error:
                raise AuditError("The website could not be opened.") from None
            if reply is None or reply.status >= 400:
                raise AuditError(f"The website answered with error {reply.status if reply else 'unknown'}, so there is nothing to audit.")
            try:
                page.wait_for_load_state("networkidle", timeout=2500 if style_only else 6000)
            except TimeoutError:
                pass
            page.wait_for_timeout(500)
            if not allow_private and reached_private_network(responses):
                raise AuditError("The website redirects to a private network, so the audit was stopped.")
            vitals = page.evaluate("window.__v")
            timing = page.evaluate("(() => { const n = performance.getEntriesByType('navigation')[0]; return {ttfb: n.responseStart, load: n.loadEventEnd}; })()")
            shot = page.screenshot(type="jpeg", quality=72)
            if not phone:
                result["style"] = page.evaluate(STYLE)
            view = page.evaluate(PROBE)
            result["views"][label] = {**view, **traffic, "ttfb_ms": round(timing["ttfb"]), "load_ms": round(timing["load"]),
                                      "lcp_ms": round(vitals["lcp"]) if vitals["lcp"] else None, "cls": round(vitals["cls"], 3)}
            result["screenshots"][label] = base64.b64encode(shot).decode()
            if phone:  # One load is noisy, so speed is the median of three.
                runs = [(view_speed := result["views"]["mobile"])["lcp_ms"]], [view_speed["ttfb_ms"]]
                for _ in range(2):
                    context.clear_cookies()
                    session.send("Network.clearBrowserCache")
                    try:
                        page.goto(url, wait_until="load", timeout=20000)
                        page.wait_for_timeout(1200)
                    except Error:
                        break
                    runs[0].append(page.evaluate("window.__v.lcp"))
                    runs[1].append(page.evaluate("performance.getEntriesByType('navigation')[0].responseStart"))
                lcp = [v for v in runs[0] if v]
                view_speed.update(lcp_ms=round(median(lcp)) if lcp else None, ttfb_ms=round(median(runs[1])), speed_runs=len(runs[1]))
            if not allow_private and reached_private_network(responses):
                raise AuditError("The website redirects to a private network, so the audit was stopped.")
            if label == "desktop":
                result["final_url"] = page.url
                result["files"] = {} if style_only else _side_files(context, page.url, allow_private)
            context.close()
        browser.close()
    return result


def collect_isolated(url: str, timeout: int = 110, style_only: bool = False) -> dict:
    """Run `collect` in a child process with a hard time limit."""
    url = safety.check(url)
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder) / "page.json"
        try:
            subprocess.run([sys.executable, "-m", "copilot.audit.collector", url, str(output), *(["--style-only"] if style_only else [])], cwd=ROOT, timeout=timeout,
                           capture_output=True, check=False)
        except subprocess.TimeoutExpired:
            raise AuditError("The audit took too long and was stopped.") from None
        if not output.exists():
            raise AuditError("The audit browser could not start.")
        payload = json.loads(output.read_text(encoding="utf-8"))
    if "error" in payload:
        raise AuditError(payload["error"])
    return payload


if __name__ == "__main__":
    try:
        data = collect(sys.argv[1], allow_private="--allow-private" in sys.argv[3:], style_only="--style-only" in sys.argv[3:])
    except (AuditError, safety.UnsafeURL) as error:
        data = {"error": str(error)}
    Path(sys.argv[2]).write_text(json.dumps(data), encoding="utf-8")
