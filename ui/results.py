"""The finished result: website check, first look, price and proposal."""
from __future__ import annotations

import re
from dataclasses import replace
from urllib.parse import urlsplit

import pandas as pd
import streamlit as st

from copilot import ask, feedback
from copilot.audit.checks import AGENTS
from copilot.concept import FEELS, homepage, look_for
from copilot.document import STYLE, body, to_html, to_pdf
from copilot.pipeline import Result
from copilot.llm import Claude, has_key
from copilot.pricing import build_quote, catalog
from copilot.proposal import Draft
from copilot.schemas import FEATURE_LABELS, price_label

from . import parts
from .state import RESULT_KEYS, SAVED, draft_fields, go

SHOWN = 5
CONTACT = "https://cynbit.in/contact"


def in_words(features: list[str]) -> str:
    names = [FEATURE_LABELS[f] if FEATURE_LABELS[f].split()[0] in ("WhatsApp", "AI") else FEATURE_LABELS[f][0].lower() + FEATURE_LABELS[f][1:] for f in features]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def ours() -> bool:
    """True when a team member pasted a client's message. Otherwise the visitor is the client."""
    return st.session_state.get("mode") == "paste"


def choose(package: str | None = None) -> None:
    """Switch package. The proposal text follows, unless someone has edited it."""
    result, before = st.session_state.result, st.session_state.kept
    package = package or st.session_state.package
    written = draft_fields(result.draft_for(quote_for(result, before["package"])))
    if all(st.session_state.get(key) == text for key, text in written.items()):
        st.session_state.update(draft_fields(result.draft_for(quote_for(result, package))))
    st.session_state.update(package=package, approved=False, pdf=None)


def quote_for(result: Result, package: str):
    if package == result.quote.package:
        return result.quote
    if result.rebuild and package == result.rebuild.package:
        return result.rebuild
    return build_quote(result.requirements, package)


def shown_brief(result: Result):
    return replace(result.brief, feel=st.session_state.get("feel_shown"))


def covers_motion(rows) -> bool:
    """False when the shown price leaves the client's animation out, so that no text promises it."""
    return not any(r.verdict == "no" and r.feature == "animations" for r in rows)


def motion_words(brief) -> str:
    return "a particle morph" if brief.motion == "particles" else "a moving 3D picture"


def look_sentence(result: Result, rows) -> str | None:
    if st.session_state.package == "needs_human":
        return None
    look = look_for(shown_brief(result))
    style = f"{'An' if look.name[0] in 'AEIO' else 'A'} {look.name.lower()} design" + (f" with {motion_words(result.brief)} on the homepage" if result.requirements.wants("animations") and covers_motion(rows) else "")
    if look.source and result.audit:
        return f"{style} that keeps the colours of the current website."
    return style + (f", with colours inspired by {look.source}." if look.source else ".")


# ---------- first look ----------
def first_look(result: Result, quote, rows) -> None:
    if result.quote.package == "needs_human":
        st.info("This request needs a conversation before a design makes sense.")
        return
    if not result.new_look:
        st.header("This website does not need a new design")
        st.write("It passes most of our checks, so fixing the listed problems is better value than starting again.")
        return
    page = st.session_state.page
    st.header("From this, to this" if page else "A first look at your homepage")
    if result.healthy:
        st.write("Your current website is already in good shape. This shows how the new look you asked for could be.")
    st.pills("Try another feel", list(FEELS), key="feel_shown", wrap=True)
    sketch, address = shown_brief(result), (urlsplit(result.audit.url).hostname if page else None) or parts.address(result.brief.name)
    if result.requirements.wants("animations"):
        thing = "A" + motion_words(sketch)[1:]
        st.markdown(f"**{thing} is shown because it was asked for.** " + (f"The {quote.package_name} price does not cover it. See Price." if not covers_motion(rows) else "How detailed it gets must be agreed before work starts. See Price."))
    if page:
        left, right = st.columns(2, gap="medium")
        left.html(parts.wrap('<p class="tag">Today</p>' + parts.browser(f'<img alt="The current website" src="data:image/jpeg;base64,{page["screenshots"]["desktop"]}">', address, "crop")))
        right.html(parts.wrap('<p class="tag">Our first sketch</p>' + parts.browser(homepage(sketch, "a"), address, "crop")))
        st.space("small")
    left, right = st.columns([10, 3], gap="medium")
    left.html(parts.wrap(('<p class="tag">The whole page</p>' if page else "") + parts.browser(homepage(sketch, "d"), address)))
    right.html(parts.wrap(('<p class="tag">On a phone</p>' if page else "") + f'<div class="handset"><div class="screen" tabindex="0" aria-label="Phone version, scrollable">{homepage(sketch, "p", phone=True)}</div></div>'))
    look = look_for(sketch)
    source = "" if not look.source else " The colours come from your current website." if page else f" The colours come from {look.source}."
    st.caption(f"{'Words by Claude' if sketch.words else 'Sample words'} and drawn pictures.{source} The real design is made with you, using your own photos.")


# ---------- price ----------
def options(result: Result) -> None:
    """Fix the current website or replace it: both prices, side by side."""
    fix, new = result.quote, result.rebuild
    st.header("Fix it, or build a new one?")
    extra = in_words(result.only_in_rebuild)
    cards = ((fix, "Improve this website", "Keeps your pages and words. We redesign what is there and fix the problems we found." + (f" Does not include {extra}. That needs a separate quote." if extra else "")),
             (new, "Build a new website", (f"Includes {extra}. " if extra else "") + new.items[0].reason + "."))
    for column, (quote, title, why) in zip(st.columns(2, gap="medium"), cards):
        picked = st.session_state.package == quote.package
        with column.container(key=f"option_{'on' if picked else 'off'}_{quote.package}"):
            st.html(parts.wrap(parts.option(quote, title, why, quote.package == result.advice)))
            st.button("Chosen" if picked else "Choose this", key=f"choose_{quote.package}", icon=":material/check:" if picked else None, type="primary" if picked else "secondary", disabled=picked, on_click=choose, args=(quote.package,), width="stretch")


def other_points(quote) -> list[str]:
    """Open points about size. Points about a single request are in the request list."""
    return [line for line in quote.needs_review if re.search(r"products asked|homepage links|leaves out", line)]


def show_price(result: Result, quote, rows) -> None:
    req, decision = result.requirements, result.decision
    if result.rebuild:
        options(result)
        st.space("small")
    if rows:
        st.header("Your requests, one by one" if not ours() else "Requests, one by one")
        st.html(parts.wrap(parts.scope(rows)))
        st.space("small")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("What the client wrote" if ours() else "What you asked for")
        if result.inquiry:
            st.html(parts.wrap(parts.marked(result.inquiry, req)))
            st.caption(("Read by Claude, with every claim checked against the message." if result.extracted_by == "claude" else "Highlights show what was understood.")
                       + (f" {result.ai_calls} AI calls, about ${result.cost_usd:.3f}." if result.cost_usd else ""))
        else:
            st.write("No message, only a website.")
        if quote.included:
            st.subheader("What you get")
            st.html(parts.wrap(parts.tick_list(quote.included)))
        if quote.care_plan:
            st.markdown(f"**Care plan.** {quote.care_plan}")
    with right:
        st.subheader("What it costs, and why")
        if quote.items:
            slip = parts.slip(quote)
            st.html(parts.wrap(slip if ours() else slip.replace("Client's words:", "You wrote:")))
            for line in quote.not_charged:
                st.markdown(f"**Not charged twice.** {line}")
            if (points := other_points(quote)) and not ours():
                st.markdown("**Agree with our team first**\n" + "\n".join(f"- {line}" for line in points))
            for option in quote.alternatives:
                st.markdown(f"**Cheaper option: {option.title}, {price_label(option.low, option.high, False)}.** {option.detail}")
            st.subheader("When you pay")
            st.html(parts.wrap(parts.payments(quote)))
            if quote.open_ended or quote.total_low != quote.total_high:
                st.caption("Worked out on the starting price.")
        else:
            st.info("This request has no published price. A person should scope it first.")
    with st.expander("How the package was chosen", icon=":material/account_tree:"):
        st.write(decision.why)
        cat = catalog()["packages"]
        names = {**{k: v["name"] for k, v in cat.items()}, "needs_human": "Needs a custom quote"}
        if decision.source != "website":
            st.html(parts.wrap(parts.pairs([("Trained model", names[decision.model_choice]), ("Explicit details", names[decision.rule_choice] if decision.rule_choice else "No clear signal"),
                                            ("Confidence", f"{decision.confidence:.0%}")])))
        st.selectbox("Package", list(names), key="package", format_func=names.get, help="For the Cynbit team: change it if the suggestion is wrong. The correction becomes training data.",
                     on_change=choose, width=340)


# ---------- questions ----------
def questions(result: Result, quote) -> None:
    st.header("Ask anything about this price")
    st.write("Answers come only from this quote, Cynbit's price list and what cynbit.in says. If none of them has the answer, we say so.")
    with st.form("ask", border=False, clear_on_submit=True):
        left, right = st.columns([5, 1], vertical_alignment="bottom")
        text = left.text_input("Your question", key="question", placeholder="Does this include a particle morph? Kitne din lagenge?", max_chars=400)
        sent = right.form_submit_button("Ask", type="primary", width="stretch")
    if sent and text.strip():
        claude = Claude() if has_key() and st.session_state.get("job_ai") else None
        with st.spinner("Checking the quote and cynbit.in"):
            st.session_state.setdefault("asked", []).insert(0, (quote.package, ask.answer(text, result, quote, claude)))
    for package, item in st.session_state.get("asked", [])[:10]:
        old = f" (asked about {catalog()['packages'][package]['name']})" if package != quote.package and package in catalog()["packages"] else ""
        st.subheader(item.question + old)
        st.html(parts.wrap(parts.reply(item)))
    st.subheader("Questions people are likely to ask")
    for number, question in enumerate(ask.likely_questions(result, quote)):
        with st.expander(question, expanded=number == 0):
            st.html(parts.wrap(parts.reply(ask.answer(question, result, quote))))


# ---------- website check ----------
def show_audit(result: Result) -> None:
    report, page = result.audit, st.session_state.page
    st.header(report.headline)
    st.write(report.pitch)
    st.html(parts.wrap(parts.scoreboard(report)))
    top, rest = report.findings[:SHOWN], report.findings[SHOWN:]
    left, right = st.columns([1, 1], gap="large")
    with left:
        if top:
            st.html(parts.wrap(parts.findings(top, report)))
        else:
            st.success("Every check passed.")
        if rest:
            with st.expander(f"{len(rest)} more improvements"):
                st.html(parts.wrap(parts.findings(rest, report, SHOWN + 1)))
    with right:
        marks = {view: parts.pins(report.findings, report, page, view) for view in ("desktop", "mobile")}
        st.html(parts.wrap("".join(parts.screenshot(page, view, marks[view], label + (" Numbers match the list." if marks[view] else "")) for view, label in (("desktop", "Computer screen."), ("mobile", "Phone screen.")))))
        st.caption(f"Checked {report.collected_at}. Speed is the median of three loads from one connection, so a real phone on mobile data will usually be slower.")
    with st.expander(f"All {len(report.evidence)} checks"):
        st.dataframe(pd.DataFrame([{"Area": AGENTS[e.agent], "Check": e.title, "Result": "Pass" if e.passed else "Needs work", "Measured": e.measured, "Target": e.target, "Target from": e.source}
                                   for e in report.evidence]), hide_index=True, width="stretch")


# ---------- proposal ----------
def approve(result: Result, quote, draft: Draft) -> None:
    edited = draft != result.draft_for(quote)
    record = feedback.make_record(result, quote.package, edited)
    st.session_state.setdefault("decisions", []).append(record)
    if feedback.saving_enabled():
        feedback.save(record)
    st.session_state.update(approved=True, pdf=None)
    st.rerun()


def show_proposal(result: Result, quote, rows) -> None:
    left, right = st.columns([3, 2], gap="large")
    with right:
        if st.session_state.approved:
            st.success("Approved. The PDF no longer says draft.", icon=":material/check:")
        actions = st.container()
        if quote.questions:
            st.subheader("Ask the client" if ours() else "Have these answers ready")
            st.markdown("\n".join(f"- {q}" for q in quote.questions))
        if result.case:
            st.subheader("Related Cynbit project")
            st.markdown(f"[{result.case['client']}: {result.case['title']}]({result.case['url']})")
            st.caption(f"Result stated on cynbit.in: {result.case['outcome']}")
        with st.expander("For the Cynbit team", icon=":material/edit:", expanded=ours()):
            if quote.needs_review:
                st.markdown("**Confirm before sending**\n" + "\n".join(f"- {line}" for line in quote.needs_review))
            sign = st.container()
            st.text_input("Title", key="draft_title")
            st.text_area("Summary", key="draft_summary", height=130)
            st.text_area("Steps, one per line", key="draft_plan", height=150)
            st.text_input("Next step", key="draft_next")
            st.caption("Written by Claude. Prices are added separately." if result.draft_by == "claude" and quote.package == result.quote.package else "Written from a template. Prices are added separately.")
    draft = Draft(title=st.session_state.draft_title, summary=st.session_state.draft_summary, plan=[s.strip() for s in st.session_state.draft_plan.splitlines() if s.strip()], next_step=st.session_state.draft_next)
    look, approved = look_sentence(result, rows) if result.new_look else None, st.session_state.approved
    html = to_html(draft, quote, approved, result.audit, result.case, look, rows)
    with left:
        st.html(f'<style>{STYLE}</style><div class="sheet-wrap"><div class="sheet">{body(draft, quote, approved, result.audit, result.case, look=look, scope=rows)}</div></div>')
    with sign:
        if not approved and st.button("Approve proposal", type="primary" if ours() else "secondary", icon=":material/check:", width="stretch"):
            approve(result, quote, draft)
    with actions:
        ready = st.session_state.pdf
        if ready and ready["html"] == html:
            if ready["pdf"]:
                st.download_button("Download PDF", ready["pdf"], "proposal.pdf", "application/pdf", icon=":material/download:", width="stretch")
            else:
                st.download_button("Download as web page", html, "proposal.html", "text/html", icon=":material/download:", width="stretch")
                st.caption("PDF printing is not available on this server.")
        elif st.button("Make PDF", icon=":material/picture_as_pdf:", width="stretch"):
            with st.spinner("Making the PDF"):
                st.session_state.pdf = {"html": html, "pdf": to_pdf(html)}
            st.rerun()
        if not ours():
            st.link_button("Talk to Cynbit", CONTACT, type="primary", icon=":material/chat:", width="stretch")


def show() -> None:
    result: Result = st.session_state.result
    # Streamlit forgets widget values while another page is open, so keep a copy.
    for key in RESULT_KEYS:
        if key not in st.session_state:
            st.session_state[key] = st.session_state.kept.get(key)
    quote = quote_for(result, st.session_state.package)
    with st.container(horizontal=True):
        st.button("Change my answers" if not ours() else "Change the message", icon=":material/arrow_back:", type="tertiary", on_click=go, args=(st.session_state.get("mode") or "paste",))
        st.button("Start over", icon=":material/restart_alt:", type="tertiary", on_click=go, args=(None,))
    basis = "Before GST. Published starting price for a redesign." if quote.package == "redesign" else f"Before GST. {quote.price_basis.capitalize()} prices." if quote.items else "Outside the published price list."
    rows = result.coverage(quote)
    failed = [e for e in result.audit.evidence if not e.passed] if result.audit else []
    if missing := [r.asked for r in rows if r.verdict == "no"]:
        note = ("warn", f"Not in this price: {', '.join(missing)}")
    elif quote is result.rebuild:
        note = ("", f"Includes the {in_words(result.only_in_rebuild)} you asked for" if result.only_in_rebuild else f"{len(failed)} of {len(result.audit.evidence)} checks need work, so a fresh start makes sense" if result.failing else "A new website instead of a redesign")
    elif result.needs_person and quote.package == result.quote.package:
        note = ("warn", "A person should check this one. " + (result.decision.why if result.decision.needs_review else "It asks for something the price list does not name.") if ours() else "Our team will confirm this package with you")
    else:
        note = ("", "Clear match for this package" if quote.package == result.quote.package else "Package chosen by hand")
    st.html(parts.wrap(parts.total(quote, basis, note, ours(), sum(r.verdict == 'agree' for r in rows) + len(other_points(quote)))))
    if result.notices and not ours():
        st.caption("Claude was not available for every step, so our trained model, rules and measured checks did that part.")
    else:
        for notice in result.notices:
            st.caption(notice)
    if result.audit and result.audit.url.startswith("https://gulmohar"):
        st.caption(f"Using a saved website check: {SAVED['demo_shop']}.")
    names = [*(["What to fix"] if result.audit else []), "First look", "Price", "Questions", "Proposal"]
    start = "What to fix" if result.audit else "Price" if ours() or result.quote.package == "needs_human" else "First look"
    tabs = dict(zip(names, st.tabs(names, default=start)))
    if result.audit:
        with tabs["What to fix"]:
            show_audit(result)
    with tabs["First look"]:
        first_look(result, quote, rows)
    with tabs["Price"]:
        show_price(result, quote, rows)
    with tabs["Questions"]:
        questions(result, quote)
    with tabs["Proposal"]:
        show_proposal(result, quote, rows)
    st.session_state.kept = {key: st.session_state.get(key) for key in RESULT_KEYS}
