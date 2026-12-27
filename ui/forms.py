"""Start screen and the three ways in: a new website, an upgrade, or a message the team already has."""
from __future__ import annotations

import json

import streamlit as st

from copilot.audit import safety
from copilot.audit.collector import AuditError
from copilot.brief import FIXES, GOALS, SIZES, WHEN, new_website, upgrade
from copilot.concept import FEELS, KINDS, Brief, homepage, kind_of
from copilot.llm import has_key
from copilot.pipeline import MAX_INQUIRY, read_pdf, run
from copilot.scope import motion

from . import parts
from .opening import cards, opening
from .state import EXAMPLES, ROOT, fetch_style, go, keep, remember, saved_page, submit
from .voice import voice

KIND_BY_LABEL = {k.label: key for key, k in KINDS.items()}
NEW = ("kind", "name", "trade", "goals", "products", "size", "feel", "liked", "budget", "when", "words")
UP = ("site", "fixes", "up_budget", "up_when", "up_words")
STORE = "Sell products online"


def ai_switch() -> bool:
    return st.toggle("Use Claude AI for reading, reviewing and writing", value=True, key="use_ai") if has_key() else False


def open_example(name: str) -> None:
    text, sample, mode = EXAMPLES[name]
    st.session_state.update(mode=mode, inquiry=text, problem=None)
    submit(text, sample=sample, use_ai=has_key() and st.session_state.get("use_ai", True))


def back() -> None:
    st.button("Back to start", icon=":material/arrow_back:", type="tertiary", on_click=go, args=(None,))
    if st.session_state.get("problem"):
        st.error(st.session_state.problem)


# ---------- start ----------
SAMPLES = [("Saree shop", Brief("Gulmohar Sarees", "fashion", frozenset({"online_store", "whatsapp_chat"})), "I need an online store for my saree shop with a WhatsApp button"),
           ("Bakery", Brief("Kesar Bakery", "food", frozenset({"online_store"})), "I need an online store for my bakery"),
           ("Clinic", Brief("Aarogya Clinic", "health", frozenset({"booking"})), "I need a website for my clinic with online appointment booking"),
           ("Interior studio", Brief("Studio Aangan", "build", frozenset({"animations"})), "I need a website for my interior design studio with 3D animation")]

# Short names for the faults marked on the start page.
FAULTS = {"Some text is too faint to read": "Text too faint to read", "Images have no description": "Images not described"}


@st.cache_data(show_spinner=False)
def art_new() -> str:
    """Four sample businesses. Each price comes from the same steps a real client goes through."""
    chips, slides, phones, prices = [], [], [], []
    for n, (label, brief, text) in enumerate(SAMPLES):
        quote, first = run(text, use_ai=False).quote, n == 0
        on = " on" if first else ""
        chips.append(f'<button type="button" data-n="{n}" aria-pressed="{str(first).lower()}">{label}</button>')
        slides.append(f'<div class="slide{on}" data-n="{n}">{homepage(brief, f"h{n}")}</div>')
        phones.append(f'<div class="slide{on}" data-n="{n}">{homepage(brief, f"q{n}", phone=True)}</div>')
        prices.append(f'<div class="fee{on}" data-n="{n}"><span>{quote.package_name}</span><b>{quote.total_label}</b></div>')
    return parts.wrap(f'<div class="try"><div class="picks" role="group" aria-label="Show a sample for">{"".join(chips)}</div><div class="show">{parts.browser("".join(slides), "yourbusiness.in", "crop reel")}'
                      f'<div class="mini" aria-hidden="true"><div class="screen">{"".join(phones)}</div></div><div class="fees">{"".join(prices)}</div></div></div>')


@st.cache_data(show_spinner=False)
def art_upgrade() -> str:
    """The demo shop as the app really judges it: the same faults, design and price as in the finished example."""
    page = saved_page("demo_shop")
    result = run(EXAMPLES["Old shop website"][0], page, use_ai=False)
    # Named on the picture itself, at the exact place the browser measured them.
    faults = "".join(f'<b class="fault" style="left:{float(b["x"]):.1f}%;top:{float(b["y"] + min(b["h"], 12) / 2):.1f}%">{FAULTS[result.audit.findings[n - 1].title]}</b>' for n, b in parts.pins(result.audit.findings, result.audit, page, "desktop"))
    failed, total = sum(not e.passed for e in result.audit.evidence), len(result.audit.evidence)
    inside = (f'<div class="compare"><div class="before"><img alt="" src="data:image/jpeg;base64,{page["screenshots"]["desktop"]}">{faults}</div><div class="after">{homepage(result.brief, "u")}</div><i class="wipe"></i>'
              '<input type="range" min="4" max="96" value="50" aria-label="Compare the old website with the new design"></div>')
    return parts.wrap(f'<div class="versus" data-side="both"><div class="sides"><p class="old"><span>Today</span><b>{failed} of {total} checks need work</b></p><p class="new"><span>New website</span><b>{result.rebuild.total_label}</b></p></div>'
                      f'{parts.browser(inside, "gulmohar-sarees.example", "crop")}</div>')


@st.cache_data(show_spinner=False)
def how_it_works() -> str:
    final = json.loads((ROOT / "evals" / "final_results.json").read_text(encoding="utf-8"))
    right = round(final["results"]["Rules + trained model (in the app)"]["accuracy"] * final["size"])
    steps = [("Read", "Rules or Claude", "Your words are read in English, Hindi or Hinglish. Nothing is guessed without a quote from you."),
             ("Check", "Five agents", "Your current site is reviewed for design, Google search, speed, accessibility and content."),
             ("Choose", "Trained model", f"The right package is picked. It was right for {right} of {final['size']} unseen test messages."),
             ("Price", "Plain code", "Published prices are added up by fixed rules. AI never writes an amount."),
             ("Approve", "A person", "The Cynbit team confirms the design, the scope and the final price.")]
    return parts.wrap('<div class="steps">' + "".join(f"<div><b>{n}. {a}</b><em>{b}</em><p>{c}</p></div>" for n, (a, b, c) in enumerate(steps, 1)) + "</div>")


def home() -> None:
    opening()
    left, right = st.columns(2, gap="medium")
    with left.container(key="path_new"):
        st.html(parts.wrap('<div class="path"><h2>Build a new website</h2><p>Tell us what you do and watch your homepage take shape.</p></div>'))
        st.button("Start my new website", key="go_new", icon=":material/arrow_forward:", icon_position="right", on_click=go, args=("new",), width="stretch")
        st.html(art_new())
    with right.container(key="path_upgrade"):
        st.html(parts.wrap('<div class="path"><h2>Upgrade my website</h2><p>Paste your link. See what is wrong and what a better one costs.</p></div>'))
        st.button("Check my website", key="go_upgrade", icon=":material/arrow_forward:", icon_position="right", on_click=go, args=("upgrade",), width="stretch")
        st.html(art_upgrade())
    cards()
    st.space("small")
    with st.container(horizontal=True, vertical_alignment="center", key="examples"):
        st.markdown("**See a finished example**", width="content")
        for name in EXAMPLES:
            st.button(name, on_click=open_example, args=(name,))
    st.space("medium")
    st.header("What happens behind the screen")
    st.html(how_it_works())
    st.space("small")
    st.button("Cynbit team: turn a client's message into a quote", icon=":material/forward_to_inbox:", type="tertiary", on_click=go, args=("paste",))
    estimate("I need a website")  # loads the trained model now, so the first answer on the next screen is quick


# ---------- a new website ----------
def fill_example() -> None:
    st.session_state.update(kind=KINDS["fashion"].label, name="Gulmohar Sarees", trade="saree shop in Jaipur", goals=[STORE, "Take payments", "WhatsApp button"], products=40, size="Medium, up to 7", feel="Elegant", budget=30000,
                            when="Within 3 months", words="Customers abroad should also be able to see the sarees.")


@st.cache_data(show_spinner=False)
def estimate(text: str) -> tuple[str, str]:
    quote = run(text, use_ai=False).quote
    return quote.package_name, quote.total_label if quote.items else "Custom quote"


def borrow_look(link: str) -> None:
    try:
        safety.check(link)
        with st.spinner("Looking at its colours and lettering. This can take up to 30 seconds."):
            st.session_state.style = {**fetch_style(link), "link": link}
    except (safety.UnsafeURL, AuditError) as error:
        st.session_state.style = None
        st.warning(f"{error} We will use our own colours for now.")


def new_form() -> None:
    back()
    remember(*NEW)
    left, right = st.columns([6, 7], gap="large")
    with left:
        st.title("Build a new website")
        st.html(parts.wrap('<p class="lede">Say it in your own words, or tap what fits. Skip anything you are not sure about. The design changes as you go.</p>'))
        voice("new", "words")
        st.button("Fill in an example for me", icon=":material/magic_button:", type="tertiary", on_click=fill_example)
        st.subheader("1. Your business")
        kind = st.pills("What kind of business is it?", list(KIND_BY_LABEL), key="kind", wrap=True)
        a, b = st.columns(2)
        name = a.text_input("Business name", key="name", max_chars=40, placeholder="Gulmohar Sarees")
        trade = b.text_input("What do you do, and where?", key="trade", max_chars=80, placeholder="Saree shop in Jaipur")
        st.subheader("2. What should it do?")
        goals = st.pills("Choose as many as you like", list(GOALS), selection_mode="multi", key="goals", format_func=lambda g: f"{GOALS[g][0]} {g}", wrap=True)
        products = st.number_input("How many products will you sell?", key="products", min_value=1, max_value=9999, value=None, step=1, placeholder="For example 40", width=260) if STORE in goals else None
        if "size" not in st.session_state:
            st.session_state.size = next(iter(SIZES))
        size = st.pills("How big?", list(SIZES), key="size", wrap=True)
        st.subheader("3. How should it look?")
        feel = st.pills("Pick a feel, or leave it to us", list(FEELS), key="feel", wrap=True)
        liked, use = st.columns([3, 1], vertical_alignment="bottom")
        link = liked.text_input("A website you like, or your own (optional)", key="liked", placeholder="www.example.com", help="We borrow its colours and lettering style, never its words or pictures.")
        if use.button("Use its look", width="stretch", disabled=not link):
            borrow_look(link)
        style = st.session_state.get("style")
        if style and style.get("link") == link:
            st.html(parts.wrap(parts.swatches(style)))
        else:
            style = None
        st.subheader("4. Budget and timing")
        a, b = st.columns(2)
        budget = a.number_input("Budget in rupees (optional)", key="budget", min_value=500, max_value=10_000_000, value=None, step=1000, placeholder="For example 30000")
        when = b.selectbox("When do you need it?", list(WHEN), key="when")
        words = st.text_area("Anything else? Write it your way (optional)", key="words", max_chars=2000, height=100, placeholder="English, Hindi or Hinglish. Hindi mein bhi likh sakte hain.")
        use_ai = ai_switch()
        keep(*NEW)
        text = new_website(name, trade or (kind or "").lower(), goals, size, products, budget, when, words)
        started = bool(kind or name or trade or goals or words)
        brief = Brief(name=name or "Your business", kind=KIND_BY_LABEL.get(kind or "") or kind_of(f"{trade} {name} {words}"), feel=feel, style=style)
        if st.button("Show my website and price", type="primary", icon=":material/arrow_forward:", icon_position="right", width="stretch"):
            if not started:
                st.warning("Tell us at least what kind of business it is.")
            else:
                if link and not style:  # they pasted a link but did not press the button
                    borrow_look(link)
                    if st.session_state.get("style"):
                        brief = Brief(name=brief.name, kind=brief.kind, feel=feel, style=st.session_state.style)
                submit(text, use_ai=use_ai, brief=brief)
                st.rerun()
    with right.container(key="live"):
        features = frozenset(f.feature for f in run_features(text)) if started else frozenset()
        sketch = homepage(Brief(brief.name, brief.kind, features, feel, style, motion=motion(text)), "live")
        st.html(parts.wrap(parts.browser(sketch, parts.address(name), "tall")))
        if started:
            package, price = estimate(text)
            st.html(parts.wrap(f'<div class="ticker"><span>{package}</span><b>{price}</b></div>'))
        st.caption("A first sketch with sample words and drawn pictures. The real design is made with you.")


@st.cache_data(show_spinner=False)
def run_features(text: str):
    return run(text, use_ai=False).requirements.features


# ---------- upgrade ----------
def upgrade_form() -> None:
    back()
    remember(*UP)
    left, right = st.columns([6, 7], gap="large")
    with left:
        st.title("Upgrade my website")
        st.html(parts.wrap('<p class="lede">We open your website like a visitor would, on a computer and a phone. Then you see what to fix, a fresh design and the cost.</p>'))
        site = st.text_input("Your website", key="site", placeholder="www.yourbusiness.in", help="Only check websites you own or have permission to review.")
        voice("upgrade", "up_words")
        fixes = st.pills("What bothers you most? (optional)", list(FIXES), selection_mode="multi", key="fixes", wrap=True)
        a, b = st.columns(2)
        budget = a.number_input("Budget in rupees (optional)", key="up_budget", min_value=500, max_value=10_000_000, value=None, step=1000, placeholder="For example 20000")
        when = b.selectbox("When do you need it?", list(WHEN), key="up_when")
        words = st.text_area("Anything else? (optional)", key="up_words", max_chars=2000, height=90, placeholder="English, Hindi or Hinglish")
        use_ai = ai_switch()
        keep(*UP)
        if st.button("Check my website", type="primary", icon=":material/arrow_forward:", icon_position="right", width="stretch"):
            if not site.strip():
                st.warning("Paste your website link first.")
            else:
                submit(upgrade(fixes, budget, when, words), url=site, use_ai=use_ai)
                st.rerun()
        st.button("No link at hand? See an old shop website checked", type="tertiary", on_click=open_example, args=("Old shop website",))
    with right:
        st.container(key="sample_upgrade").html(art_upgrade())
        cards()
        st.caption("Example: a fictional shop, before and after.")


# ---------- a message the team already has ----------
@st.cache_data(show_spinner=False)
def exhibit() -> str:
    """A real run of the first example, shown beside the form."""
    result = run(EXAMPLES["Saree shop in Hinglish"][0], use_ai=False)
    return parts.wrap('<div class="exhibit"><h4>The client writes</h4>' + parts.marked(result.inquiry, result.requirements)
                      + '<div class="gap"></div><h4>You get a price with reasons</h4>' + parts.slip(result.quote, detail=False) + "</div>")


def paste_form() -> None:
    back()
    remember("inquiry", "website")
    left, right = st.columns([6, 5], gap="large")
    with left:
        st.title("Turn a client's message into a quote")
        voice("paste", "inquiry", MAX_INQUIRY)
        inquiry = st.text_area("Client message", key="inquiry", height=170, max_chars=MAX_INQUIRY, placeholder="Paste what the client wrote, in English, Hindi or Hinglish")
        url = st.text_input("Their current website (optional)", key="website", placeholder="www.clientsite.com", help="Only check sites you have permission to review.")
        upload = st.file_uploader("Brief as PDF (optional)", type="pdf", key=f"brief_{st.session_state.get('runs', 0)}")
        use_ai = ai_switch()
        keep("inquiry", "website")
        if st.button("Prepare quote", type="primary", icon=":material/arrow_forward:", icon_position="right"):
            text = inquiry
            if upload:
                try:
                    text = f"{inquiry}\n{read_pdf(upload.getvalue())}".strip()
                except ValueError as error:
                    st.error(str(error))
                    return
            if not text.strip() and not url.strip():
                st.warning("Add a client message, a website or a PDF first.")
                return
            submit(text, url=url, use_ai=use_ai)
            st.rerun()
        if not has_key():
            st.caption("No AI key is set, so this runs on the trained model, rules and measured website checks. Claude adds screenshot review and custom writing.")
    right.html(exhibit())
