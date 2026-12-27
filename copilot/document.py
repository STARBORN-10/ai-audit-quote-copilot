"""Proposal as HTML and PDF. Chrome prints the PDF, so ₹ and Hindi text render correctly."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from datetime import date
from html import escape
from pathlib import Path

from .proposal import Draft
from .schemas import Quote, price_label, rupees

ROOT = Path(__file__).resolve().parent.parent
PAGE = "@page{size:A4;margin:15mm 16mm}body{margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}"
# Scoped to .sheet, so the app can show exactly the document that gets printed.
STYLE = """.sheet{font:10.5pt/1.5 Hind,'Noto Sans','Noto Sans Devanagari','Nirmala UI','Segoe UI',sans-serif;color:#12302f}.sheet *{box-sizing:border-box}
.sheet h1{font-size:23pt;line-height:1.12;letter-spacing:-.01em;font-weight:700;margin:0 0 9pt;padding:0;max-width:15cm;text-wrap:balance}.sheet h2{font-size:12.5pt;font-weight:700;margin:17pt 0 5pt;padding:0;color:#0b5d5e;break-after:avoid}
.sheet p{margin:0 0 7pt;max-width:16cm}.sheet ol,.sheet ul{margin:0;padding-left:16pt}.sheet li{margin:2pt 0;break-inside:avoid}
.sheet .top{display:flex;justify-content:space-between;gap:12pt;border-bottom:2pt solid #0b5d5e;padding-bottom:6pt;margin-bottom:15pt;font-weight:600}.sheet .top span:last-child{color:#4a6462;font-weight:400}
.sheet .state{background:#fff3d1;color:#6b4700;padding:5pt 9pt;margin:0 0 15pt;font-weight:600}.sheet .state.ok{background:#e3f1ef;color:#0b5d5e}
.sheet table{width:100%;border-collapse:collapse;margin-top:4pt}.sheet td{border:0;border-bottom:.5pt solid #cddcda;padding:6pt 6pt 6pt 0;vertical-align:top}.sheet tr{break-inside:avoid}
.sheet .n{text-align:right;white-space:nowrap;padding-right:0;font-weight:600}.sheet .total td{font-weight:700;font-size:13pt;background:#083f40;color:#fff;padding:8pt 9pt;border:0}.sheet small{color:#4a6462;display:block;font-size:9pt}
.sheet .said{background:#ffd866;color:#12302f;padding:0 3pt}"""


def body(draft: Draft, quote: Quote, approved: bool, audit=None, case: dict | None = None, on: date | None = None, look: str | None = None, scope: list | None = None) -> str:
    """The proposal itself, without the page around it. All text is escaped."""
    rows = "".join(f"<tr><td>{escape(i.name)}{f' × {i.quantity}' if i.quantity > 1 else ''}<small>{escape(i.reason)}"
                   + (f'. You wrote: <span class="said">{escape(i.client_words)}</span>' if i.client_words else "")
                   + f'</small></td><td class="n">{price_label(i.low, i.high, i.open_ended)}</td></tr>' for i in quote.items)
    parts = [f"<h1>{escape(draft.title)}</h1>", f"<p>{escape(draft.summary)}</p>"]
    if audit and audit.findings:
        parts.append("<h2>What we found on the current website</h2><ul>" + "".join(f"<li>{escape(f.title)}. {escape(f.fix)}</li>" for f in audit.findings[:5]) + "</ul>")
    parts.append("<h2>How we will work</h2><ol>" + "".join(f"<li>{escape(s)}</li>" for s in draft.plan) + "</ol>")
    if look:
        parts.append(f"<h2>Look and feel</h2><p>{escape(look)}</p>")
    if quote.items:
        parts.append(f"<h2>Price</h2><table>{rows}<tr class='total'><td>Total, before GST</td><td class='n'>{quote.total_label}</td></tr></table>")
        parts.append("<h2>Included in the package</h2><ul>" + "".join(f"<li>{escape(i)}</li>" for i in quote.included) + "</ul>")
        note = " on the starting price" if quote.open_ended or quote.total_high != quote.total_low else ""
        parts.append(f"<h2>Payments{note}</h2><table>" + "".join(f"<tr><td>{m['share']}% {escape(m['when'])}</td><td class='n'>{rupees(m['amount'])}</td></tr>" for m in quote.milestones) + "</table>")
        if quote.care_plan:
            parts.append(f"<h2>After launch</h2><p>{escape(quote.care_plan)}</p>")
    if scope:
        verdicts = {"yes": "In this price", "extra": "Added to this price", "agree": "To agree first", "no": "Not in this price"}
        parts.append("<h2>Your requests, one by one</h2><table>" + "".join(f"<tr><td>{escape(r.asked[0].upper() + r.asked[1:])}<small>{escape(r.why)}</small></td><td class='n'>{verdicts[r.verdict]}</td></tr>" for r in scope) + "</table>")
    if quote.questions:
        parts.append("<h2>Questions for you</h2><ul>" + "".join(f"<li>{escape(q)}</li>" for q in quote.questions) + "</ul>")
    parts.append("<h2>Terms</h2><ul>" + "".join(f"<li>{escape(t)}</li>" for t in quote.terms) + "</ul>")
    parts.append(f"<h2>Next step</h2><p>{escape(draft.next_step)}</p>")
    state = '<div class="state ok">Approved by a team member in the demo. Not an official Cynbit quotation.</div>' if approved else '<div class="state">Draft for review. Not a quotation until a team member approves it.</div>'
    day = on or date.today()
    top = f'<div class="top"><span>Website proposal</span><span>{day.day} {day:%B %Y}</span></div>'
    return top + state + "".join(parts)


def to_html(draft: Draft, quote: Quote, approved: bool, audit=None, case: dict | None = None, look: str | None = None, scope: list | None = None) -> str:
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{escape(draft.title)}</title><style>{PAGE}{STYLE}</style>'
            f'<body><div class="sheet">{body(draft, quote, approved, audit, case, look=look, scope=scope)}</div></body></html>')


def print_pdf(source: str, target: str) -> None:
    from playwright.sync_api import sync_playwright

    from .audit.collector import _launch
    with sync_playwright() as playwright:
        browser = _launch(playwright)
        page = browser.new_context(java_script_enabled=False, offline=True).new_page()
        page.set_content(Path(source).read_text(encoding="utf-8"))
        page.pdf(path=target, prefer_css_page_size=True, print_background=True)
        browser.close()


def to_pdf(html: str) -> bytes | None:
    """PDF bytes, or None when no browser is available. The app then offers the HTML file."""
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "p.html", Path(folder) / "p.pdf"
        source.write_text(html, encoding="utf-8")
        try:
            subprocess.run([sys.executable, "-m", "copilot.document", str(source), str(target)], cwd=ROOT, timeout=60, capture_output=True, check=False)
        except subprocess.TimeoutExpired:
            return None
        return target.read_bytes() if target.exists() else None


if __name__ == "__main__":
    print_pdf(sys.argv[1], sys.argv[2])
