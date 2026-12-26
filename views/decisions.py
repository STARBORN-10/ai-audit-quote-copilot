import pandas as pd
import streamlit as st

from copilot.feedback import saving_enabled, to_training_rows
from copilot.pricing import catalog

st.title("Decisions")
st.write("Every approval is a labelled example. When the team changes the suggested package, the model can learn from that correction.")
records = st.session_state.get("decisions", [])
if not records:
    st.info("Nothing approved yet. Prepare a quote and approve it to see it here.")
else:
    names = {**{k: v["name"] for k, v in catalog()["packages"].items()}, "needs_human": "Needs a custom quote"}
    changed = sum(r["suggested"] != r["final"] for r in records)
    left, right = st.columns(2)
    left.metric("Approved", len(records))
    right.metric("Package corrected", changed)
    st.dataframe(pd.DataFrame([{"Time": r["decided_at"], "Message": r["inquiry"] or "Website only", "Suggested": names[r["suggested"]], "Final": names[r["final"]],
                                "Text edited": "Yes" if r["text_edited"] else "No"} for r in records]), hide_index=True, width="stretch")
    st.download_button("Download as training data", to_training_rows(records), "feedback_inquiries.psv", "text/plain", icon=":material/download:")
    st.caption("Save the file in the data folder and run `python -m evals.select_model` to retrain. Phone numbers and emails are removed first.")
if not saving_enabled():
    st.caption("This public demo keeps decisions only in your browser session.")
