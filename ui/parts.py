"""HTML for the custom parts of the screens. Everything that comes from outside is escaped here."""
from __future__ import annotations

import re
from html import escape

from copilot.audit.agents import AuditReport, Finding
from copilot.audit.checks import AGENTS
from copilot.schemas import FEATURE_LABELS, Quote, Requirements, price_label, rupees
from copilot.scope import VERDICTS, Row

SEVERITY = {"high": "Fix first", "medium": "Fix soon", "low": "Small improvement"}
# Checks whose problems have a position on the screenshot: view and key in the page's `boxes`.
PLACES = {"Buttons and links big enough to tap": ("mobile", "smallTargets"), "Text large enough on a phone": ("mobile", "smallText"), "Images sized for the screen": ("mobile", "oversized"),
          "Text contrast": ("desktop", "lowContrast"), "Images described": ("desktop", "missingAlt"), "Form fields labelled": ("mobile", "unlabelled"), "Buttons and links named": ("mobile", "unnamed")}
PINS_PER_VIEW = 6


def wrap(html: str) -> str:
    return f'<div class="ui">{html}</div>'


def spans(text: str, req: Requirements) -> list[tuple[int, int, str]]:
    """Where the client's message supports what was understood. Longer quotes win when two overlap."""
    claims = [(req.pages_quote, "Pages"), (req.products_quote, "Products"), (req.budget_quote, "Budget"), (req.timeline, "Timeline")]
    claims += [(f.quote, FEATURE_LABELS[f.feature]) for f in req.features]
    found: list[tuple[int, int, str]] = []
    for quote, label in sorted((c for c in claims if c[0]), key=lambda c: -len(c[0])):
        for match in re.finditer(re.escape(quote), text, re.IGNORECASE):
            if all(match.end() <= a or match.start() >= b for a, b, _ in found):
                found.append((match.start(), match.end(), label))
                break
    return sorted(found)


def marked(text: str, req: Requirements) -> str:
    out, at = [], 0
    for start, end, label in spans(text, req):
        out += [escape(text[at:start]), f"<mark>{escape(text[start:end])}<small>{escape(label)}</small></mark>"]
        at = end
    return f'<div class="words">{"".join([*out, escape(text[at:])])}</div>'


def slip(quote: Quote, detail: bool = True) -> str:
    rows = []
    for item in quote.items:
        name = escape(item.name) + (f" × {item.quantity}" if item.quantity > 1 else "")
        words = f'<p>Client\'s words: <span class="chip">{escape(item.client_words)}</span></p>' if item.client_words else ""
        why = f"<p>{escape(item.reason)}. {escape(item.rule)}</p>" if detail else ""
        rows.append(f'<div class="row"><b>{name}</b><span class="amount">{price_label(item.low, item.high, item.open_ended)}</span>{words}{why}</div>')
    return f'<div class="slip">{"".join(rows)}<div class="sum"><span>Total before GST</span><span>{quote.total_label}</span></div></div>'


def total(quote: Quote, basis: str, note: tuple[str, str], for_team: bool, open_points: int = 0) -> str:
    notes = [note]
    if quote.budget_message:
        notes.append(("" if quote.budget_message.startswith("Fits") else "warn", quote.budget_message if for_team else quote.budget_message.replace("the stated budget", "your budget")))
    if open_points:
        notes.append(("warn", f"{open_points} point{'s' if open_points > 1 else ''} to {'confirm before sending' if for_team else 'agree first, explained under Price'}"))
    lines = "".join(f'<li class="{kind}">{escape(text)}</li>' for kind, text in notes)
    price = quote.total_label if quote.items else "Custom quote"
    return f'<div class="quote-head"><div><div class="name">{escape(quote.package_name)}</div><div class="price">{price}</div><div class="basis">{escape(basis)}</div></div><ul>{lines}</ul></div>'


def option(quote: Quote, title: str, why: str, better: bool) -> str:
    advice = '<span class="advice">Our advice</span>' if better else ""
    return f'<div class="option"><h3>{escape(title)}{advice}</h3><div class="price">{quote.total_label}</div><p>{escape(quote.package_name)}. {escape(why)}</p></div>'


def browser(inside: str, address: str, kind: str = "") -> str:
    """A browser window around a screenshot or a homepage sketch."""
    return f'<div class="browser"><div class="bar"><i></i><i></i><i></i><span>{escape(address)}</span></div><div class="screen {kind}">{inside}</div></div>'


def address(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "", (name or "").lower())[:28]
    return f"{slug or 'yourbusiness'}.in"


def swatches(style: dict) -> str:
    """What was taken from a website the client likes."""
    colours = [c for c in [style.get("background"), *style.get("accents", [])] if c and re.fullmatch(r"#[0-9a-f]{6}", c)]
    if len(colours) < 2:
        return f'<p class="proof">{escape(style.get("host", "That website"))} keeps its colours in photos, so we use our own.</p>'
    return f'<div class="swatches">{"".join(f"<i style=background:{c}></i>" for c in colours[:6])}<span>Colours from {escape(style.get("host", ""))}</span></div>'


def _sources(facts: list[dict]) -> str:
    return "".join(f'<blockquote>{escape(f["quote"])} <a href="{escape(f["url"], quote=True)}" target="_blank" rel="noopener">{escape(f["url"].removeprefix("https://"))}</a></blockquote>' for f in facts)


def verdict(kind: str, words: str) -> str:
    return f'<span class="verdict v-{kind}">{escape(words)}</span>'


def scope(rows: list[Row]) -> str:
    """Each request, whether the price covers it, and what Cynbit's own site says."""
    out = []
    for r in rows:
        told = " ".join(escape(x) for x in (r.why, r.on_site) if x)
        out.append(f'<div class="ask"><div><h4>{escape(r.asked[0].upper() + r.asked[1:])}</h4>' + (f"<p class=\"proof\">{escape(r.plain)}</p>" if r.plain else "") + f'</div><div>{verdict(r.verdict, VERDICTS[r.verdict])}<p>{told}</p>{_sources(r.facts[:2])}</div></div>')
    return "".join(out)


def reply(item) -> str:
    words = {**VERDICTS, "info": "Answer", "no": "Not in this price"}[item.verdict]
    return f'<div class="reply">{verdict(item.verdict, words)}<p>{escape(item.text)}</p>{_sources(item.sources)}</div>'


def payments(quote: Quote) -> str:
    return '<div class="slip">' + "".join(f'<div class="row"><span>{m["share"]}% {escape(m["when"][0].lower() + m["when"][1:])}</span><span class="amount">{rupees(m["amount"])}</span></div>' for m in quote.milestones) + "</div>"


def tick_list(items: list[str]) -> str:
    return '<ul class="tick-list">' + "".join(f"<li>{escape(i)}</li>" for i in items) + "</ul>"


def pairs(rows: list[tuple[str, str]]) -> str:
    return '<dl class="pair">' + "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in rows) + "</dl>"


def progress(steps: list[str], agents: dict[str, tuple[str, int]] | None) -> str:
    """Live view while a quote is prepared. `agents` maps an agent to its state and number of problems."""
    said = {"waiting": "Waiting for the page", "checking": "Checking"}
    cards = ""
    if agents:
        ticks = "".join(f'<i style="--n:{n}"></i>' for n in range(6))
        cards = '<div class="agents">' + "".join(
            f'<div class="agent {state}"><b>{escape(AGENTS[a])}</b><span>{said.get(state) or problems(count)}</span>' + (f'<div class="ticks">{ticks}</div>' if state != "done" else "") + "</div>"
            for a, (state, count) in agents.items()) + "</div>"
    return wrap('<ul class="work">' + "".join(f"<li>{escape(s)}</li>" for s in steps) + f"</ul>{cards}")


def problems(count: int) -> str:
    return "No problems found" if not count else f"Found {count} problem{'s' if count > 1 else ''}"


def scoreboard(report: AuditReport) -> str:
    cards = []
    for position, (agent, label) in enumerate(AGENTS.items()):
        passed, count = report.tally(agent)
        mine = sorted((e for e in report.evidence if e.agent == agent), key=lambda e: not e.passed)
        ticks = "".join(f'<i class="{"ok" if e.passed else "miss"}" title="{escape(e.title)}: {escape(e.measured)}"></i>' for e in mine)
        cards.append(f'<div class="agent done" style="--i:{position}"><b>{escape(label)}</b><span>{passed} of {count} checks passed</span><div class="ticks">{ticks}</div></div>')
    return f'<div class="agents">{"".join(cards)}</div>'


def findings(items: list[Finding], report: AuditReport, first: int = 1) -> str:
    evidence, rows = {e.id: e for e in report.evidence}, []
    for number, f in enumerate(items, first):
        proof = " ".join(f"{evidence[i].title}: {evidence[i].measured}. Target: {evidence[i].target} ({evidence[i].source})." for i in f.evidence_ids if i in evidence) \
            or f"Seen by AI in the {f.seen_in} screenshot, {f.where}. Please confirm by eye."
        rows.append(f'<div class="finding"><span class="no">{number}</span><div><h4>{escape(f.title)}</h4><p>{escape(f.why_it_matters)} {escape(f.fix)}</p>'
                    f'<p class="proof">{SEVERITY[f.severity]}, {escape(AGENTS[f.agent])}. {escape(proof)}</p></div></div>')
    return "".join(rows)


def pins(items: list[Finding], report: AuditReport, page: dict, view: str) -> list[tuple[int, dict]]:
    evidence, out = {e.id: e for e in report.evidence}, []
    for number, f in enumerate(items, 1):
        for i in f.evidence_ids:
            place = PLACES.get(evidence[i].title) if i in evidence else None
            if place and place[0] == view:
                # One mark per finding, at the first spot where its number does not cover another number.
                spots = page["views"][view].get("boxes", {}).get(place[1], [])
                free = next((s for s in spots if all(abs(s["x"] - b["x"]) > 7 or abs(s["y"] - b["y"]) > 5 for _, b in out)), None)
                if free and len(out) < PINS_PER_VIEW:
                    out.append((number, free))
                    break
    return out


def screenshot(page: dict, view: str, marks: list[tuple[int, dict]], caption: str) -> str:
    boxes = "".join(f'<div class="pin{" wide" if b["x"] + b["w"] > 88 else ""}" style="left:{float(b["x"])}%;top:{float(b["y"])}%;width:{float(b["w"])}%;height:{float(b["h"])}%"><b>{n}</b></div>' for n, b in marks)
    return (f'<figure class="shot {"phone" if view == "mobile" else ""}"><div class="frame"><img alt="{escape(caption)}" src="data:image/jpeg;base64,{page["screenshots"][view]}">{boxes}</div>'
            f"<figcaption>{escape(caption)}</figcaption></figure>")


def bars(rows: list[tuple[str, float]], chosen: str | None = None) -> str:
    """Bars from zero to 100%. With `chosen`, only that row gets full colour."""
    return '<div class="bars">' + "".join(
        f'<div class="bar {"pick" if label == chosen else ""}" title="{escape(label)}: {value:.1%}"><span class="label">{escape(label)}</span><div class="track {"" if chosen else "all"}"><i style="width:{value:.1%}"></i></div><span class="value">{value:.1%}</span></div>'
        for label, value in rows) + "</div>"


def ranges(rows: list[tuple[str, float, float, float]], chosen: str) -> str:
    """A dot for the score and a line for its 95% range, from zero to 100%."""
    return '<div class="bars">' + "".join(
        f'<div class="bar {"pick" if label == chosen else ""}"><span class="label">{escape(label)}</span><div class="track range" title="95% range: {low:.1%} to {high:.1%}"><i style="left:{low:.1%};right:{1 - high:.1%}"></i><u style="left:{value:.1%}"></u></div><span class="value">{value:.1%}</span></div>'
        for label, value, low, high in rows) + "</div>"
