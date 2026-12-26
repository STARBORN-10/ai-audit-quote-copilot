from __future__ import annotations

import base64
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from copilot import feedback
from copilot.audit import safety
from copilot.audit.checks import AGENTS
from copilot.audit.collector import AuditError, collect_isolated
from copilot.document import to_html, to_pdf
from copilot.llm import has_key
from copilot.pipeline import MAX_INQUIRY, Result, read_pdf, run
from copilot.pricing import build_quote, catalog
from copilot.proposal import Draft
from copilot.schemas import FEATURE_LABELS, price_label, rupees

ROOT = Path(__file__).resolve().parent.parent
SHOWN = 5
EXAMPLES = {
    "Saree shop in Hinglish": ("Namaste, meri kapdo ki dukaan hai. Online store chahiye, 20 products hai, UPI payment aur order updates WhatsApp par automatic jaye. Budget 30 hazaar.", None),
    "Store on a small budget": ("I want an online shop for my bakery so people can order cakes. I can only spend 10,000 right now.", None),
    "Dealer portal": ("We need a portal where our dealers log in, place stock requests, and our admin approves them. It should connect to our ERP API.", None),
    "Old shop website": ("Our website looks old and nobody contacts us through it. Please make it better.", "demo_shop"),
    "Cynbit's own homepage": ("", "cynbit"),
}
SAVED = {"demo_shop": "Gulmohar Sarees, a fictional shop made for this demo", "cynbit": "cynbit.in homepage, saved on 27 December 2026"}


def safe(text: str) -> str:
    """Stop typed text from being read as Markdown or LaTeX."""
    return "".join("\\" + c if c in "\\`*_{}[]()#+-!|<>$~:" else c for c in str(text)).replace("\n", " ")


def use_example(name: str) -> None:
    text, sample = EXAMPLES[name]
    # A new uploader key also removes a PDF left over from the previous client.
    st.session_state.update(inquiry=text, sample=sample, website="", upload_round=st.session_state.get("upload_round", 0) + 1)
    st.session_state.pop("result", None)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_site(url: str) -> dict:
    return collect_isolated(url)


def load_page(url: str, sample: str | None) -> dict | None:
    if sample:
        return json.loads((ROOT / "samples" / f"{sample}.json").read_text(encoding="utf-8"))
    return fetch_site(url) if url else None


def start(inquiry: str, url: str, sample: str | None, use_ai: bool) -> None:
    problem = None
    with st.status("Working on it", expanded=True) as status:
        try:
            if url:
                safety.check(url)
                st.write("Opening the website on a computer and a phone screen. This takes about 30 seconds.")
            page = load_page(url, sample)
            result = run(inquiry, page, use_ai=use_ai, progress=st.write)
        except (safety.UnsafeURL, AuditError) as error:
            status.update(label="The website could not be checked", state="error")
            problem = str(error)
        else:
            status.update(label="Quote ready", state="complete", expanded=False)
    if problem:  # outside the status box, which collapses when it fails
        st.error(f"{problem} You can clear the website box and still get a quote from the message.")
        return
    st.session_state.update(result=result, page=page, approved=False, pdf=None, package=result.quote.package,
                            draft_title=result.draft.title, draft_summary=result.draft.summary, draft_plan="\n".join(result.draft.plan), draft_next=result.draft.next_step)
    st.rerun()


def form() -> None:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown("Try an example", width="content")
        for name in EXAMPLES:
            st.button(name, on_click=use_example, args=(name,))
    if not has_key():
        st.caption("No AI key is set, so this runs on the trained model, rules and measured website checks. Claude adds screenshot review and custom writing.")
    with st.container():
        inquiry = st.text_area("Client message", key="inquiry", height=150, max_chars=MAX_INQUIRY, placeholder="English, Hindi or Hinglish")
        sample = st.session_state.get("sample")
        if sample:
            box, clear = st.columns([4, 1], vertical_alignment="center")
            box.info(f"Using a saved website check: {SAVED[sample]}.", icon=":material/language:")
            clear.button("Remove", on_click=lambda: st.session_state.update(sample=None), width="stretch")
            url = ""
        else:
            url = st.text_input("Current website (optional)", key="website", placeholder="www.clientsite.com", help="Only check sites you own or have permission to review.")
        upload = st.file_uploader("Brief as PDF (optional)", type="pdf", key=f"brief_{st.session_state.get('upload_round', 0)}")
        use_ai = st.toggle("Use Claude for reading, reviewing and writing", value=True) if has_key() else False
        if st.button("Prepare quote", type="primary", icon=":material/arrow_forward:"):
            text = inquiry
            if upload:
                try:
                    text = f"{inquiry}\n{read_pdf(upload.getvalue())}".strip()
                except ValueError as error:
                    st.error(str(error))
                    return
            if not text.strip() and not url.strip() and not sample:
                st.warning("Add a client message, a website or a PDF first.")
                return
            start(text, url.strip(), sample, use_ai)


def show_proposal(result: Result, quote) -> None:
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.text_input("Title", key="draft_title")
        st.text_area("Summary", key="draft_summary", height=130)
        st.text_area("Steps, one per line", key="draft_plan", height=150)
        st.text_input("Next step", key="draft_next")
        st.caption("Written by Claude. Prices are added separately." if result.draft_by == "claude" else "Written from a template. Prices are added separately.")
    draft = Draft(title=st.session_state.draft_title, summary=st.session_state.draft_summary, plan=[s.strip() for s in st.session_state.draft_plan.splitlines() if s.strip()], next_step=st.session_state.draft_next)
    with right:
        if quote.questions:
            st.subheader("Ask the client")
            st.markdown("\n".join(f"- {q}" for q in quote.questions))
        if result.case:
            st.subheader("Related Cynbit project")
            st.markdown(f"[{result.case['client']}: {result.case['title']}]({result.case['url']})")
            st.caption(f"Result stated on cynbit.in: {result.case['outcome']}")
        st.subheader("Approve")
        if st.session_state.approved:
            st.success("Approved. The PDF no longer says draft.", icon=":material/check:")
        elif st.button("Approve proposal", type="primary", icon=":material/check:"):
            edited = [draft.title, draft.summary, draft.plan, draft.next_step] != [result.draft.title, result.draft.summary, result.draft.plan, result.draft.next_step]
            record = feedback.make_record(result, quote.package, edited)
            st.session_state.setdefault("decisions", []).append(record)
            if feedback.saving_enabled():
                feedback.save(record)
            st.session_state.update(approved=True, pdf=None)
            st.rerun()
        html = to_html(draft, quote, st.session_state.approved, result.audit, result.case)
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


def show_price(quote) -> None:
    if not quote.items:
        st.info("This request has no published price. A person should scope it first.")
        return
    st.dataframe(pd.DataFrame([{
        "Item": i.name + (f" × {i.quantity}" if i.quantity > 1 else ""), "Price": price_label(i.low, i.high, i.open_ended), "Why it is here": i.reason,
        "Client's words": i.client_words or "Not stated", "Cynbit price rule": i.rule} for i in quote.items]), hide_index=True, width="stretch")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Included")
        st.markdown("\n".join(f"- {i}" for i in quote.included))
        for line in quote.not_charged:
            st.markdown(f"**Not charged twice.** {line}")
        if quote.care_plan:
            st.markdown(f"**Care plan.** {quote.care_plan}")
    with right:
        st.subheader("Payments")
        st.dataframe(pd.DataFrame([{"Share": f"{m['share']}%", "When": m["when"], "Amount": rupees(m["amount"])} for m in quote.milestones]), hide_index=True, width="stretch")
        if quote.open_ended or quote.total_low != quote.total_high:
            st.caption("Worked out on the starting price.")
        for option in quote.alternatives:
            st.markdown(f"**Cheaper option: {option.title}, {price_label(option.low, option.high, False)}.** {option.detail}")


def show_audit(result: Result) -> None:
    report, page = result.audit, st.session_state.page
    if report is None:
        st.info("Add the client's website to get a UI/UX, SEO, speed, accessibility and content check.")
        return
    st.subheader(report.headline)
    st.write(report.pitch)
    st.markdown("**Checks passed**")
    with st.container(horizontal=True, gap="medium"):
        for agent, label in AGENTS.items():
            passed, total = report.tally(agent)
            st.metric(label, f"{passed} of {total}", width=150)
    left, right = st.columns([3, 2], gap="large")
    evidence = {e.id: e for e in report.evidence}
    with left:
        for position, finding in enumerate(report.findings):
            if position == SHOWN:
                rest = st.expander(f"{len(report.findings) - SHOWN} more improvements")
            with (rest if position >= SHOWN else st).container(border=True):
                st.markdown(f"**{safe(finding.title)}**")
                st.write(safe(f"{finding.why_it_matters} {finding.fix}"))
                proof = "; ".join(f"{evidence[i].title}: {evidence[i].measured} (target: {evidence[i].target}, {evidence[i].source})" for i in finding.evidence_ids if i in evidence) \
                    or f"Seen by AI in the {finding.seen_in} screenshot, {finding.where}. Please confirm by eye."
                st.caption(safe(f"{AGENTS[finding.agent]}, {finding.severity} priority. {proof}"))
        if not report.findings:
            st.success("Every check passed.")
    with right:
        st.image(base64.b64decode(page["screenshots"]["mobile"]), caption="Phone screen", width=260)
        st.image(base64.b64decode(page["screenshots"]["desktop"]), caption="Computer screen")
        st.caption(f"Checked {report.collected_at}. Speed is the median of three loads from one connection, so a real phone on mobile data will usually be slower.")
    with st.expander("All checks"):
        st.dataframe(pd.DataFrame([{"Area": AGENTS[e.agent], "Check": e.title, "Result": "Pass" if e.passed else "Needs work", "Measured": e.measured, "Target": e.target, "Target from": e.source}
                                   for e in report.evidence]), hide_index=True, width="stretch")


def show_reading(result: Result) -> None:
    req, decision = result.requirements, result.decision
    facts = [("Business", req.business_type, None), ("Pages", req.pages, req.pages_quote), ("Products", req.products, req.products_quote),
             ("Budget", rupees(req.budget_inr) if req.budget_inr else None, req.budget_quote), ("Timeline", req.timeline, None)]
    rows = [{"Detail": k, "Understood as": str(v), "Client's words": q or ""} for k, v, q in facts if v]
    rows += [{"Detail": "Wants", "Understood as": FEATURE_LABELS[f.feature], "Client's words": f.quote} for f in req.features]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.write("The message gives no pages, products, budget or features.")
    names = {**{k: v["name"] for k, v in catalog()["packages"].items()}, "needs_human": "Needs a custom quote"}
    st.markdown(f"**Why this package.** {decision.why}")
    if decision.source != "website":
        st.markdown(f"Trained model: {names[decision.model_choice]}. Explicit details: {names[decision.rule_choice] if decision.rule_choice else 'no clear signal'}. "
                    f"Model's confidence in the suggested package: {decision.confidence:.0%}.")
    st.caption(("Read by Claude, with every claim checked against the message." if result.extracted_by == "claude" else "Read with built-in rules.")
               + (f" {result.ai_calls} AI calls, about ${result.cost_usd:.3f}." if result.cost_usd else ""))


def show(result: Result) -> None:
    cat = catalog()["packages"]
    options = [*cat, "needs_human"]
    left, right = st.columns([3, 2], gap="large", vertical_alignment="bottom")
    package = right.selectbox("Package", options, key="package", format_func=lambda k: cat[k]["name"] if k in cat else "Needs a custom quote", help="Change it if the suggestion is wrong. Your correction becomes training data.",
                              on_change=lambda: st.session_state.update(approved=False, pdf=None))
    quote = result.quote if package == result.quote.package else build_quote(result.requirements, package)
    left.header(f"{quote.package_name}: {quote.total_label}" if quote.items else quote.package_name)
    left.caption("Before GST. Published starting price for a redesign." if quote.package == "redesign" else f"Before GST. {quote.price_basis.capitalize()} prices." if quote.items else "Outside the published price list.")
    if result.needs_person and package == result.quote.package:
        st.warning(f"A person should check this one. {result.decision.why}", icon=":material/person_alert:")
    if quote.budget_message:
        (st.success if quote.budget_message.startswith("Fits") else st.warning)(quote.budget_message, icon=":material/account_balance_wallet:")
    if quote.needs_review:
        st.info("**Confirm before sending**\n" + "\n".join(f"- {line}" for line in quote.needs_review), icon=":material/checklist:")
    for notice in result.notices:
        st.caption(notice)
    titles = ["Proposal", "Price", "Website check", "What we understood"]
    proposal, price, audit, reading = st.tabs(titles, default="Website check" if result.audit else "Proposal")
    with proposal:
        show_proposal(result, quote)
    with price:
        show_price(quote)
    with audit:
        show_audit(result)
    with reading:
        show_reading(result)


st.title("Turn an inquiry into a priced proposal")
if st.session_state.get("result"):
    with st.expander("Change the inquiry or start another", icon=":material/edit:"):
        form()
    show(st.session_state.result)
else:
    st.write("Paste what the client wrote, add their website if they have one, and get a draft that your team can check and send.")
    form()
