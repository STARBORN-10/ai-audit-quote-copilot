"""The main page: start screen, forms, progress and results."""
import streamlit as st

from ui import forms, results, state

if job := st.session_state.pop("job", None):
    state.work(job)
elif st.session_state.get("result"):
    results.show()
else:
    {"new": forms.new_form, "upgrade": forms.upgrade_form, "paste": forms.paste_form}.get(st.session_state.get("mode"), forms.home)()
