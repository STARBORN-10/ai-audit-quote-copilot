"""Things every screen shares: where the visitor is, their answers, and running a job."""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from copilot.audit import safety
from copilot.audit.checks import AGENTS
from copilot.audit.collector import AuditError, collect_isolated
from copilot.pipeline import run

from . import parts

ROOT = Path(__file__).resolve().parent.parent
RESULT_KEYS = ("package", "draft_title", "draft_summary", "draft_plan", "draft_next", "feel_shown")
SAVED = {"demo_shop": "Gulmohar Sarees, a fictional shop made for this demo", "cynbit": "cynbit.in homepage, saved on 27 December 2026"}
# One click shows a finished result: message, saved website, screen it belongs to.
EXAMPLES = {
    "Saree shop in Hinglish": ("Namaste, meri kapdo ki dukaan hai. Online store chahiye, 20 products hai, UPI payment aur order updates WhatsApp par automatic jaye. Budget 30 hazaar.", None, "paste"),
    "Store on a small budget": ("I want an online shop for my bakery so people can order cakes. I can only spend 10,000 right now.", None, "paste"),
    "Dealer portal": ("We need a portal where our dealers log in, place stock requests, and our admin approves them. It should connect to our ERP API.", None, "paste"),
    "Old shop website": ("Our website looks old and nobody contacts us through it. Please make it better.", "demo_shop", "upgrade"),
    "Cynbit's own homepage": ("", "cynbit", "upgrade"),
}


@st.cache_data(ttl=900, show_spinner=False)
def fetch_site(url: str) -> dict:
    return collect_isolated(url)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_style(url: str) -> dict:
    return collect_isolated(url, timeout=60, style_only=True)["style"]


@st.cache_data(show_spinner=False)
def saved_page(name: str) -> dict:
    return json.loads((ROOT / "samples" / f"{name}.json").read_text(encoding="utf-8"))


def go(mode: str | None) -> None:
    """Open a screen. `None` is the start screen."""
    st.session_state.update(mode=mode, result=None, problem=None, heard=None)
    if mode is None:
        st.session_state.update(answers={}, style=None)


def remember(*keys: str) -> None:
    """Streamlit forgets a field while its screen is closed, so put the saved answers back before drawing it."""
    saved = st.session_state.setdefault("answers", {})
    for key in keys:
        if key not in st.session_state and saved.get(key) is not None:
            st.session_state[key] = saved[key]


def keep(*keys: str) -> None:
    st.session_state.setdefault("answers", {}).update({key: st.session_state.get(key) for key in keys})


def draft_fields(draft) -> dict:
    return {"draft_title": draft.title, "draft_summary": draft.summary, "draft_plan": "\n".join(draft.plan), "draft_next": draft.next_step}


def submit(text: str, url: str = "", sample: str | None = None, use_ai: bool = False, brief=None) -> None:
    st.session_state.job = {"text": text, "url": url.strip(), "sample": sample, "use_ai": use_ai, "brief": brief}


def work(job: dict) -> None:
    """Prepare the result while showing what each step and agent is doing."""
    st.title("Checking your website" if job["url"] or job["sample"] else "Designing your website" if st.session_state.get("mode") == "new" else "Preparing the quote")
    board, steps = st.empty(), []
    agents = {a: ("waiting", 0) for a in AGENTS} if job["url"] or job["sample"] else None

    def say(step: str) -> None:
        steps.append(step)
        if agents and step.startswith("Five agents"):
            agents.update({a: ("checking", 0) for a in AGENTS})
        board.html(parts.progress(steps, agents))

    def finished(agent: str, found: int) -> None:
        agents[agent] = ("done", found)
        board.html(parts.progress(steps, agents))

    st.session_state.problem = None
    try:
        page = None
        if job["url"]:
            safety.check(job["url"])
            say("Opening the website on a computer and a phone screen, which usually takes 30 to 60 seconds")
            page = fetch_site(job["url"])
        elif job["sample"]:
            page = saved_page(job["sample"])
        result = run(job["text"], page, use_ai=job["use_ai"], brief=job["brief"], progress=say, on_agent=finished)
    except (safety.UnsafeURL, AuditError) as error:
        st.session_state.update(problem=str(error), result=None)
    else:
        for key in RESULT_KEYS:
            st.session_state.pop(key, None)
        package = result.advice if st.session_state.get("mode") == "upgrade" else result.quote.package
        draft = result.draft_for(result.rebuild) if package != result.quote.package else result.draft
        st.session_state.update(result=result, page=page, approved=False, pdf=None, asked=[], job_ai=job["use_ai"], runs=st.session_state.get("runs", 0) + 1,
                                kept={"package": package, **draft_fields(draft), "feel_shown": result.brief.feel})
    st.rerun()
