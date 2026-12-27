"""Type or speak what you want in one go. The words land in the text box and tick the boxes they already answer."""
from __future__ import annotations

import re
from html import escape
from pathlib import Path

import streamlit as st

from copilot.speech import answers, tidy

from . import parts

LONGEST = 2000  # the size of the text boxes on the forms
HTML = """<div class="voice">{typing}<button type="button" class="mic" aria-pressed="false"><i aria-hidden="true"></i><span>Tap and speak</span></button>
<div class="tongues" role="group" aria-label="The language you will speak"><button type="button" data-lang="hinglish" aria-pressed="true">Hinglish</button><button type="button" data-lang="hindi" aria-pressed="false" lang="hi">हिन्दी</button><button type="button" data-lang="english" aria-pressed="false">English</button></div>
<p class="words" aria-live="polite">{hint}</p><p class="who">Your browser writes down what you say. Chrome and Edge send the sound to their own speech service. We only receive the text.</p></div>"""
TYPING = """<form class="typed"><label for="typed_{name}">Tell us what you want</label><textarea id="typed_{name}" rows="3" maxlength="2000" placeholder="{example}"></textarea><button type="submit">Fill in my form</button><span>or say it</span></form>"""
EXAMPLES = {
    "new": "I run a bakery in Jaipur. I want to sell cakes online, with a WhatsApp button. My budget is 25,000.",
    "upgrade": "My website looks old and is slow on phones. I also want customers to book online.",
}  # the team screen has its own large text box, so it needs no second one
_mic = {name: st.components.v2.component(f"voice_{name}", html=HTML.replace("{hint}", hint).replace("{typing}", TYPING.format(name=name, example=EXAMPLES[name]) if name in EXAMPLES else ""), js=(Path(__file__).parent / "voice.js").read_text(encoding="utf-8"), isolate_styles=False) for name, hint in {
    "new": "“Meri saree ki dukaan hai. Online store chahiye, WhatsApp button ke saath. Budget 30 hazaar hai.”",
    "upgrade": "“Hamari website purani hai aur mobile par slow chalti hai. Booking bhi chahiye.”",
    "paste": "Read out the client's message, or let the client speak.",
}.items()}


FILLS = {"new": ("kind", "goals", "products", "size", "budget"), "upgrade": ("fixes", "up_budget")}


def fill(name: str, said: dict, box: str, limit: int = LONGEST) -> None:
    """Add the words to the text box, then tick what they answer. Nothing the visitor filled in is changed."""
    typed, text = bool(said.get("typed")), str(said.get("text", ""))[:limit]
    text = re.sub(r"[ \t]+", " ", text).strip() if typed else tidy(text, said.get("lang", "hinglish"))  # typed words stay as they were written
    if not text:
        return
    state = st.session_state
    old = {box: state.get(box) or "", **{key: list(state.get(key) or []) if key in ("goals", "fixes") else state.get(key) for key in FILLS.get(name, ())}}
    before = (state.get(box) or "").strip()
    state[box] = f"{before} {text}".strip()[:limit]  # one box holds everything typed and spoken
    got, ticked = answers(text), []

    def set_once(key: str, value, shown: str) -> None:
        if value and not state.get(key):
            state[key] = value
            ticked.append(shown)

    def add(key: str, labels: list[str]) -> None:
        new = [x for x in labels if x not in (state.get(key) or [])]
        if new:
            state[key] = [*(state.get(key) or []), *new]
            ticked.extend(new)

    if name == "new":
        set_once("kind", got["kind"], got["kind"])
        add("goals", got["goals"])
        if "Sell products online" in (state.get("goals") or []):
            set_once("products", got["products"], f"{got['products']} products")
        if got["size"]:
            state["size"] = got["size"]
            ticked.append(got["size"])
        set_once("budget", got["budget"], f"Budget ₹{got['budget'] or 0:,}")
    elif name == "upgrade":
        add("fixes", got["fixes"])
        set_once("up_budget", got["budget"], f"Budget ₹{got['budget'] or 0:,}")
    state["heard"] = {"name": name, "text": text, "ticked": ticked, "old": old, "typed": typed}


def undo() -> None:
    """Put the form back to how it was before the last recording, for when the browser misheard."""
    last = st.session_state.get("heard")
    if last:
        st.session_state.update(last["old"], heard=None)


def voice(name: str, box: str, limit: int = LONGEST) -> None:
    def heard() -> None:
        said = st.session_state[f"voice_{name}"].said
        if isinstance(said, dict):
            fill(name, said, box, limit)

    with st.container(key=f"mic_{name}"):
        last = st.session_state.get("heard")
        _mic[name](key=f"voice_{name}", data={"heard": bool(last)}, on_said_change=heard)
        if last and last["name"] == name:
            ticks = f'<p>Filled in for you. You can change anything below.</p><ul>{"".join(f"<li>{escape(t)}</li>" for t in last["ticked"])}</ul>' if last["ticked"] else "<p>Your words are saved for the quote. Tap what fits below.</p>" if name in FILLS else ""
            st.html(parts.wrap(f'<div class="heard"><p><b>{"You wrote" if last["typed"] else "You said"}</b> {escape(last["text"])}</p>{ticks}</div>'))
            st.button("Not right? Undo and try again", key=f"undo_{name}", icon=":material/undo:", type="tertiary", on_click=undo)
