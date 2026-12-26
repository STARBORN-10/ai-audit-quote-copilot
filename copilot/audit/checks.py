"""Measured checks. Each one records what was measured, the target and where the target comes from."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

AgentName = Literal["ux", "seo", "speed", "accessibility", "content"]
AGENTS: dict[str, str] = {"ux": "UI and UX", "seo": "SEO", "speed": "Speed", "accessibility": "Accessibility", "content": "Content and conversion"}
Severity = Literal["high", "medium", "low"]

VITALS = "Google Core Web Vitals"
WCAG = "WCAG 2.2 AA"
GOOGLE = "Google Search guidance"
HOUSE = "Working limit set for this audit"


class Evidence(BaseModel):
    id: str
    agent: AgentName
    title: str
    passed: bool
    measured: str
    target: str
    source: str
    severity: Severity
    impact: str
    fix: str


def _seconds(ms: float) -> str:
    return f"{ms / 1000:.1f} s"


def run_checks(page: dict) -> list[Evidence]:
    desktop, mobile = page["views"]["desktop"], page["views"]["mobile"]
    files, out = page.get("files", {}), []
    counters: dict[str, int] = {}

    def add(agent, title, passed, measured, target, source, severity, impact, fix):
        counters[agent] = counters.get(agent, 0) + 1
        out.append(Evidence(id=f"{agent[:2].upper()}{counters[agent]}", agent=agent, title=title, passed=bool(passed), measured=str(measured),
                            target=target, source=source, severity=severity, impact=impact, fix=fix))

    # UI and UX
    add("ux", "Set up for phone screens", mobile["viewport"], mobile["viewport"] or "No viewport setting", "Viewport setting present", GOOGLE, "high",
        "Phones show a shrunken desktop page that visitors have to zoom.", "Add a responsive viewport setting and a mobile layout.")
    overflow = mobile["scrollWidth"] - mobile["width"]
    add("ux", "Fits the phone screen width", overflow <= 4, f"{max(overflow, 0)} px wider than the screen", "No sideways scrolling", WCAG, "high",
        "Visitors must scroll sideways to read the page.", "Let wide sections wrap or shrink on small screens.")
    add("ux", "Main action visible first on a phone", mobile["heroActions"], ", ".join(mobile["heroActions"]) or "No action found on the first screen",
        "At least one action on the first screen", HOUSE, "high", "Visitors who are ready to act have to hunt for the way to do it.",
        "Place one clear action, such as Call or Get a quote, on the first screen.")
    add("ux", "Buttons and links big enough to tap", mobile["smallTargets"] <= 2, f"{mobile['smallTargets']} of {mobile['actions']} are under 24 px", "24 by 24 px or larger",
        WCAG, "medium", "People tap the wrong thing or give up.", "Add padding around small links and icons.")
    share = mobile["smallText"] / max(mobile["textBlocks"], 1)
    add("ux", "Text large enough on a phone", share <= 0.1, f"{share:.0%} of text blocks are under 12 px", "10% or less", HOUSE, "medium",
        "Small text is hard to read outdoors and for older visitors.", "Raise body text to 16 px and labels to at least 12 px.")

    # SEO
    title = desktop["title"] or ""
    add("seo", "Page title", 15 <= len(title) <= 65, f"{len(title)} characters" if title else "Missing", "15 to 65 characters", HOUSE, "high" if not title else "low",
        "The title is the headline people see in Google results.", "Write a title with the service and the city.")
    description = desktop["description"] or ""
    add("seo", "Search description", 50 <= len(description) <= 170, f"{len(description)} characters" if description else "Missing", "50 to 170 characters", HOUSE,
        "medium" if not description else "low", "Google shows random page text when this is missing or cut off.", "Write one sentence on what you offer and why to choose you.")
    add("seo", "One main heading", len(desktop["h1"]) == 1, f"{len(desktop['h1'])} found", "Exactly 1", HOUSE, "medium" if not desktop["h1"] else "low",
        "Search engines and screen readers use it to understand the page.", "Use one main heading that names the service.")
    blocked = "noindex" in (desktop["robots"] or "").lower()
    add("seo", "Allowed in search results", not blocked, "Blocked by noindex" if blocked else "Allowed", "Not blocked", GOOGLE, "high",
        "The page cannot appear in Google at all.", "Remove the noindex setting.")
    sitemap = files.get("sitemap.xml", {}).get("status")
    listed = "sitemap:" in files.get("robots.txt", {}).get("text", "").lower()
    add("seo", "Sitemap", sitemap == 200 or listed, "Found" if sitemap == 200 or listed else "Not found", "Available", GOOGLE, "low",
        "New pages take longer to be discovered.", "Publish a sitemap and list it in robots.txt.")
    add("seo", "Business details for search engines", desktop["structuredData"], f"{desktop['structuredData']} structured data blocks", "At least 1", GOOGLE, "medium",
        "Google has less to show, such as address, hours and services.", "Add LocalBusiness or Organization structured data.")
    add("seo", "Preview image when shared", desktop["ogImage"], "Set" if desktop["ogImage"] else "Missing", "Set", HOUSE, "low",
        "Links shared on WhatsApp appear without a picture.", "Add a share image.")

    # Speed. One run from one machine on a fast line, so real phones will usually be slower.
    if mobile["lcp_ms"]:
        add("speed", "Main content appears", mobile["lcp_ms"] <= 2500, _seconds(mobile["lcp_ms"]), "2.5 s or less", VITALS, "high" if mobile["lcp_ms"] > 4000 else "medium",
            "Visitors leave before they see the offer.", "Compress the largest image and delay scripts that are not needed at first.")
    add("speed", "Server answers", mobile["ttfb_ms"] <= 800, _seconds(mobile["ttfb_ms"]), "0.8 s or less", "Google web.dev guidance", "medium",
        "Every page starts late, whatever its design.", "Add caching or move to faster hosting.")
    weight = mobile["bytes"] / 1_000_000
    add("speed", "Page size", weight <= 3, f"{weight:.1f} MB", "3 MB or less", HOUSE, "high" if weight > 6 else "medium",
        "The page is slow and costly on mobile data.", "Compress images and remove unused files.")
    add("speed", "Images sized for the screen", mobile["oversized"] <= 1, f"{mobile['oversized']} of {mobile['images']} far larger than shown", "1 or fewer", HOUSE, "medium",
        "Phones download detail nobody can see.", "Serve smaller versions of images to phones.")
    add("speed", "Layout stays still while loading", mobile["cls"] <= 0.1, f"{mobile['cls']:.2f}", "0.10 or less", VITALS, "medium",
        "Content jumps and people tap the wrong thing.", "Reserve space for images, banners and fonts.")

    # Accessibility
    add("accessibility", "Page language set", desktop["lang"], desktop["lang"] or "Missing", "Set", WCAG, "low", "Screen readers may use the wrong pronunciation.", "Set the page language.")
    add("accessibility", "Text contrast", desktop["lowContrast"] <= 2, f"{desktop['lowContrast']} of {desktop['contrastChecked']} text blocks too faint", "4.5:1, or 3:1 for large text",
        WCAG, "high" if desktop["lowContrast"] > 10 else "medium", "Text is hard to read, above all in sunlight.", "Darken faint text or change its background.")
    add("accessibility", "Images described", desktop["missingAlt"] == 0, f"{desktop['missingAlt']} of {desktop['images']} have no description", "All images", WCAG, "medium",
        "Blind visitors and image search cannot tell what is shown.", "Add a short description to each meaningful image.")
    if desktop["fields"]:
        add("accessibility", "Form fields labelled", desktop["unlabelled"] == 0, f"{desktop['unlabelled']} of {desktop['fields']} have no label", "All fields", WCAG, "medium",
            "People are unsure what to type, and screen readers cannot help.", "Give every field a visible label.")
    add("accessibility", "Buttons and links named", desktop["unnamed"] == 0, f"{desktop['unnamed']} of {desktop['actions']} have no name", "All", WCAG, "medium",
        "Icon buttons are announced only as 'button'.", "Add a text name to icon buttons.")
    locked = any(rule in (mobile["viewport"] or "").replace(" ", "").lower() for rule in ("user-scalable=no", "user-scalable=0", "maximum-scale=1,", "maximum-scale=1.0")) \
        or (mobile["viewport"] or "").replace(" ", "").lower().endswith("maximum-scale=1")
    add("accessibility", "Zoom allowed", not locked, "Blocked" if locked else "Allowed", "Allowed", WCAG, "medium", "People with weak eyesight cannot enlarge the text.", "Allow zoom in the viewport setting.")

    # Content and conversion
    ways = [name for name, there in (("phone", desktop["phone"]), ("email", desktop["email"]), ("WhatsApp", desktop["whatsapp"]), ("form", desktop["form"]),
                                     ("contact page", desktop["contactLink"])) if there]
    add("content", "Ways to get in touch", ways, ", ".join(ways) or "None found", "At least one direct link", HOUSE, "high", "Interested visitors have no way to reach the business.", "Add a phone link, WhatsApp link and short form.")
    add("content", "WhatsApp chat link", desktop["whatsapp"], "Found" if desktop["whatsapp"] else "Not found", "Present for businesses in India", HOUSE, "low",
        "Many Indian customers prefer WhatsApp to a form or a call.", "Add a click-to-chat WhatsApp link.")
    add("content", "Enough to read", desktop["words"] >= 150, f"{desktop['words']} words", "150 or more", HOUSE, "medium", "Visitors and Google cannot tell what is offered.", "Explain the service, who it is for and what happens next.")
    add("content", "Proof that others trust you", desktop["trust"], "Found" if desktop["trust"] else "Not found", "Reviews, clients or results", HOUSE, "medium",
        "New visitors have no reason to believe the claims.", "Add two or three real customer reviews.")
    add("content", "Secure connection", page.get("final_url", "").startswith("https"), "HTTPS" if page.get("final_url", "").startswith("https") else "Not secure", "HTTPS", GOOGLE, "high",
        "Browsers warn visitors that the site is not secure.", "Install a certificate and redirect to HTTPS.")
    add("content", "Privacy policy", desktop["privacy"], "Linked" if desktop["privacy"] else "Not found", "Linked", HOUSE, "low", "Visitors who share a phone number do not know how it is used.", "Link a privacy policy near forms.")
    return out
