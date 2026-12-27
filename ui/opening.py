"""Moving parts of the start page: the picture at the top and the two choices."""
from pathlib import Path

import streamlit as st

HTML = """<div class="morph"><canvas aria-hidden="true"></canvas><div class="spot"></div>
<div class="shows" role="group" aria-label="Show in the picture"><button type="button">Your old website</button><button type="button">Your new one</button><button type="button">Its price</button></div></div>"""

_morph = st.components.v2.component("opening_morph", html=HTML, js=(Path(__file__).parent / "opening.js").read_text(encoding="utf-8"), isolate_styles=False)
_cards = st.components.v2.component("choice_cards", js=(Path(__file__).parent / "cards.js").read_text(encoding="utf-8"), isolate_styles=False)


def cards() -> None:
    """Brings the two choice cards to life. It draws nothing itself."""
    with st.container(key="cards_script"):
        _cards(key="cards")


def opening() -> None:
    with st.container(key="opening"):
        st.html('<div class="ui"><div class="opening"><h1><span>See your new website</span> <span>before you pay for it</span></h1><p>Answer a few easy questions, or show us the website you have. You get a first design, honest advice and a clear price.</p></div></div>')
        _morph(key="morph")
