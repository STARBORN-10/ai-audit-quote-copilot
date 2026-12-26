"""Proposal as HTML and PDF. Chrome prints the PDF, so ₹ and Hindi text render correctly."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

from .proposal import Draft
from .schemas import Quote, price_label, rupees

ROOT = Path(__file__).resolve().parent.parent
STYLE = """@page{size:A4;margin:18mm 17mm}*{box-sizing:border-box}body{font:10.5pt/1.5 Hind,'Noto Sans','Noto Sans Devanagari','Nirmala UI','Segoe UI',sans-serif;color:#17302f;margin:0}
h1{font-size:21pt;line-height:1.2;margin:0 0 10pt;max-width:15cm}h2{font-size:12.5pt;margin:18pt 0 5pt;color:#0b5d5e}p{margin:0 0 7pt;max-width:16cm}ol,ul{margin:0;padding-left:16pt}li{margin:2pt 0}
.state{border:1pt solid #b86b00;color:#8a4f00;padding:5pt 9pt;margin:0 0 16pt;font-weight:600}.state.ok{border-color:#0b5d5e;color:#0b5d5e}
table{width:100%;border-collapse:collapse;margin-top:4pt}th{text-align:left;font-weight:600;border-bottom:1pt solid #17302f;padding:4pt 6pt 4pt 0}td{border-bottom:.5pt solid #cddcda;padding:5pt 6pt 5pt 0;vertical-align:top}
.n{text-align:right;white-space:nowrap;padding-right:0}.total td{font-weight:700;font-size:12pt;border-bottom:1pt solid #17302f}small{color:#4c6664;display:block}tr,li{break-inside:avoid}h2{break-after:avoid}"""


def to_html(draft: Draft, quote: Quote, approved: bool, audit=None, case: dict | None = None) -> str:
    rows = "".join(f"<tr><td>{escape(i.name)}{f' × {i.quantity}' if i.quantity > 1 else ''}<small>{escape(i.reason)}</small></td><td class=n>{price_label(i.low, i.high, i.open_ended)}</td></tr>" for i in quote.items)
    parts = [f"<h1>{escape(draft.title)}</h1>", f"<p>{escape(draft.summary)}</p>"]
    if audit and audit.findings:
        parts.append("<h2>What we found on the current website</h2><ul>" + "".join(f"<li>{escape(f.title)}. {escape(f.fix)}</li>" for f in audit.findings[:5]) + "</ul>")
    parts.append("<h2>How we will work</h2><ol>" + "".join(f"<li>{escape(s)}</li>" for s in draft.plan) + "</ol>")
    if quote.items:
        parts.append(f"<h2>Price</h2><table><tr><th>Item</th><th class=n>Amount</th></tr>{rows}<tr class=total><td>Total, before GST</td><td class=n>{quote.total_label}</td></tr></table>")
        parts.append("<h2>Included in the package</h2><ul>" + "".join(f"<li>{escape(i)}</li>" for i in quote.included) + "</ul>")
        note = " on the starting price" if quote.open_ended or quote.total_high != quote.total_low else ""
        parts.append(f"<h2>Payments{note}</h2><table>" + "".join(f"<tr><td>{m['share']}% {escape(m['when'])}</td><td class=n>{rupees(m['amount'])}</td></tr>" for m in quote.milestones) + "</table>")
        if quote.care_plan:
            parts.append(f"<h2>After launch</h2><p>{escape(quote.care_plan)}</p>")
    if quote.questions:
        parts.append("<h2>Questions for you</h2><ul>" + "".join(f"<li>{escape(q)}</li>" for q in quote.questions) + "</ul>")
    parts.append("<h2>Terms</h2><ul>" + "".join(f"<li>{escape(t)}</li>" for t in quote.terms) + "</ul>")
    parts.append(f"<h2>Next step</h2><p>{escape(draft.next_step)}</p>")
    state = '<div class="state ok">Approved by a team member in the demo. Not an official Cynbit quotation.</div>' if approved else '<div class="state">Draft for review. Not a quotation until a team member approves it.</div>'
    return f"<!doctype html><html lang=en><meta charset=utf-8><title>{escape(draft.title)}</title><style>{STYLE}</style><body>{state}{''.join(parts)}</body></html>"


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
