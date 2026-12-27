import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from copilot.pricing import catalog
from ui import parts

EVALS = Path(__file__).resolve().parent.parent / "evals"
read = lambda name: json.loads((EVALS / name).read_text(encoding="utf-8"))
final, first, selection, retrieval = read("final_results.json"), read("round1/final_results.json"), read("selection.json"), read("retrieval_results.json")
names = {**{k: v["name"] for k, v in catalog()["packages"].items()}, "needs_human": "Custom quote"}
CHOSEN = "Rules + trained model (in the app)"
app, handoff = final["results"][CHOSEN], final["handoff"]
INK = "#12302f"


st.title(f"Right package for {round(app['accuracy'] * final['size'])} of {final['size']} unseen messages")
st.html(parts.wrap('<p class="lede">The test messages were written separately and opened only after the system was frozen. They are synthetic and AI-written, because we have no access to Cynbit\'s real leads.</p>'))
st.html(parts.wrap(f"""<div class="big"><div><b>{app['accuracy']:.1%}</b><span>right package. The 95% range is {app['interval'][0]:.1%} to {app['interval'][1]:.1%}</span></div>
<div><b>{handoff['automatic_accuracy']:.1%}</b><span>right when it decides alone, which it does for {handoff['automatic_share']:.0%} of messages</span></div>
<div><b>{handoff['mistakes_flagged']} of {handoff['mistakes']}</b><span>mistakes were passed to a person instead of sent</span></div></div>"""))

st.header("The trained model beats keyword rules")
rows = [{"Approach": k, "Accuracy": v["accuracy"], "Low": v["interval"][0], "High": v["interval"][1], "Macro F1": v["macro_f1"]} for k, v in final["results"].items()]
st.html(parts.wrap(parts.ranges([(r["Approach"], r["Accuracy"], r["Low"], r["High"]) for r in rows], CHOSEN)))
st.caption("Dots are accuracy. Lines are 95% ranges, which are wide because the test has 98 messages. On this test, adding rules to the model did not change its accuracy.")
if not any("Claude" in k for k in final["results"]):
    st.caption("Claude has not been scored yet. Run `python -m evals.final_test --claude` with an API key to add it.")

left, right = st.columns(2, gap="large")
with left:
    before = first["results"][CHOSEN]
    st.header("The first test found a real weakness")
    st.write(f"Round one scored {before['accuracy']:.1%}, although cross-validation had promised {read('round1/selection.json')['cross_validation']['Rules + chosen model']['accuracy']:.1%}. Most misses came from negatives such as 'not selling online'. "
             f"After fixing that, a second set of new messages scored {app['accuracy']:.1%}. Both sets were written from the same instructions, so real messages may score lower.")
with right:
    st.header("Accuracy by language")
    st.html(parts.wrap(parts.bars([(f"{k.capitalize()} ({v['n']} messages)", v["accuracy"]) for k, v in final["languages"].items()])))
    st.caption("Only 12 test messages are in Hindi, so that figure is a rough guide.")

st.header("The simplest strong model won")
st.write(f"Five-fold cross-validation on {selection['sizes']['hand_written']} development messages. The rule was fixed in advance: within one point, the lighter model wins.")
st.html(parts.wrap(parts.bars([(k, v["accuracy"]) for k, v in selection["cross_validation"].items() if k != "Rules + chosen model"], selection["chosen"])))
st.caption(f"Together with the rules, the chosen model reached {selection['cross_validation']['Rules + chosen model']['accuracy']:.1%} in cross-validation.")

left, right = st.columns(2, gap="large")
with left:
    st.header("Where it goes wrong")
    labels = [names[k] for k in final["labels"]]
    cells = pd.DataFrame([{"Correct": labels[r], "Chosen": labels[c], "Messages": n} for r, row in enumerate(final["confusion"]) for c, n in enumerate(row)])
    grid = alt.Chart(cells).encode(x=alt.X("Chosen:N", sort=None, axis=alt.Axis(labelAngle=-40, labelOverlap=False, title="What the system chose", domain=False, ticks=False, labelLimit=160)),
                                   y=alt.Y("Correct:N", sort=None, axis=alt.Axis(title="Correct package", domain=False, ticks=False, labelLimit=160)), tooltip=["Correct", "Chosen", "Messages"])
    heat = grid.mark_rect(stroke="white", strokeWidth=2).encode(color=alt.Color("Messages:Q", scale=alt.Scale(range=["#eff5f4", "#0b5d5e"]), legend=None))
    count = grid.transform_filter("datum.Messages > 0").mark_text(fontSize=14).encode(text="Messages:Q", color=alt.condition("datum.Messages > 6", alt.value("white"), alt.value(INK)))
    st.altair_chart((heat + count).properties(height=430).configure_view(strokeWidth=0), width="stretch")
with right:
    x = final["extraction"]
    st.header("Reading details from messages")
    st.html(parts.wrap(parts.bars([("Page count", x["pages_exact"]), ("Budget", x["budget_exact"]), ("Product count", x["products_exact"]), ("Listed features that are right", x["feature_precision"]),
                                   ("Requested features found", x["feature_recall"]), (f"Relevant past project ({retrieval['answerable']} cases)", retrieval["in_app_correct"])])))
    st.caption("Built-in rules miss about a quarter of requested features. This is the gap Claude is meant to close.")

with st.expander(f"The {len(final['errors'])} messages it got wrong"):
    st.dataframe(pd.DataFrame([{"Message": e["text"], "Correct": names[e["expected"]], "Chosen": names[e["got"]], "Passed to a person": "Yes" if e["flagged"] else "No"} for e in final["errors"]]), hide_index=True, width="stretch")
with st.expander("All scores as tables"):
    st.dataframe(pd.DataFrame(rows).style.format({"Accuracy": "{:.1%}", "Low": "{:.1%}", "High": "{:.1%}", "Macro F1": "{:.2f}"}), hide_index=True, width="stretch")
    st.dataframe(pd.DataFrame([{"Model": k, "Accuracy": v["accuracy"], "Macro F1": v["macro_f1"]} for k, v in selection["cross_validation"].items()]).style.format({"Accuracy": "{:.1%}", "Macro F1": "{:.2f}"}), hide_index=True, width="stretch")
