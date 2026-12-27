"""AI Audit & Quote Copilot: Streamlit entry point."""
from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="AI Audit & Quote Copilot", page_icon=":material/request_quote:", layout="wide")
for sheet in ("theme.css", "concept.css"):
    st.html(Path(__file__).parent / "ui" / sheet)

for name in ("ANTHROPIC_API_KEY", "COPILOT_MODEL", "COPILOT_DAILY_CALLS", "COPILOT_SAVE_FEEDBACK"):
    try:
        if name in st.secrets and not os.getenv(name):
            os.environ[name] = str(st.secrets[name])
    except FileNotFoundError:
        break

pages = {"": [st.Page("views/quote.py", title="Start", icon=":material/home:", default=True)],
         "Behind the scenes": [st.Page("views/results.py", title="Test results", icon=":material/monitoring:"),
                               st.Page("views/decisions.py", title="Team decisions", icon=":material/fact_check:")]}
st.navigation(pages, position="top").run()
st.space("large")
st.caption("Concept made for Cynbit's AI/ML intern task. Not an official Cynbit product. Prices come from cynbit.in/website-development, captured on 27 December 2026.")
