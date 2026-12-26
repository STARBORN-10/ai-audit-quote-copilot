import json
from pathlib import Path

import pandas as pd
import streamlit as st

from copilot.pricing import catalog

EVALS = Path(__file__).resolve().parent.parent / "evals"
read = lambda name: json.loads((EVALS / name).read_text(encoding="utf-8"))
final, first, selection, retrieval = read("final_results.json"), read("round1/final_results.json"), read("selection.json"), read("retrieval_results.json")
names = {**{k: v["name"] for k, v in catalog()["packages"].items()}, "needs_human": "Custom quote"}
app = final["results"]["Rules + trained model (in the app)"]
handoff = final["handoff"]

st.title("Test results")
st.write(f"Scores on {final['size']} inquiries that were written separately and opened only after the system was frozen. All inquiries are synthetic and AI-written, because we have no access to Cynbit's real leads.")
a, b, c = st.columns(3)
a.metric("Right package", f"{app['accuracy']:.1%}", help=f"95% range: {app['interval'][0]:.1%} to {app['interval'][1]:.1%}")
b.metric("Right when it decides alone", f"{handoff['automatic_accuracy']:.1%}", help=f"It decides alone for {handoff['automatic_share']:.0%} of inquiries")
c.metric("Mistakes passed to a person", f"{handoff['mistakes_flagged']} of {handoff['mistakes']}")

st.subheader("Compared with simpler approaches")
st.dataframe(pd.DataFrame([{"Approach": k, "Accuracy": v["accuracy"], "95% range": f"{v['interval'][0]:.0%} to {v['interval'][1]:.0%}", "Macro F1": v["macro_f1"]} for k, v in final["results"].items()]),
             hide_index=True, width="stretch", column_config={"Accuracy": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1), "Macro F1": st.column_config.NumberColumn(format="%.2f")})
if not any("Claude" in k for k in final["results"]):
    st.caption("Claude has not been scored yet. Run `python -m evals.final_test --claude` with an API key to add it.")

st.subheader("What changed between the two rounds")
before = first["results"]["Rules + trained model (in the app)"]
st.write(f"Round one scored {before['accuracy']:.1%}, although cross-validation had promised {read('round1/selection.json')['cross_validation']['Rules + chosen model']['accuracy']:.1%}. Most misses came from negatives such as 'not selling online'. "
         f"After fixing that, a second set of new inquiries scored {app['accuracy']:.1%}. Both sets were written from the same instructions, so real messages may score lower.")

st.subheader("Choosing the model")
st.write(f"Five-fold cross-validation on {selection['sizes']['hand_written']} development inquiries. The rule was fixed in advance: within one point, the lighter model wins.")
st.dataframe(pd.DataFrame([{"Model": k, "Accuracy": v["accuracy"], "Macro F1": v["macro_f1"]} for k, v in selection["cross_validation"].items()]), hide_index=True, width="stretch",
             column_config={"Accuracy": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1), "Macro F1": st.column_config.NumberColumn(format="%.2f")})

st.subheader("Where it goes wrong")
labels = [names[k] for k in final["labels"]]
matrix = pd.DataFrame(final["confusion"], index=pd.Index(labels, name="Correct package"), columns=labels)
st.dataframe(matrix, width="stretch")
st.caption("Rows are the correct package. Columns are what the system chose.")
st.dataframe(pd.DataFrame([{"Message": e["text"], "Correct": names[e["expected"]], "Chosen": names[e["got"]], "Passed to a person": "Yes" if e["flagged"] else "No"} for e in final["errors"]]), hide_index=True, width="stretch")

st.subheader("Reading details from messages")
x = final["extraction"]
st.dataframe(pd.DataFrame([{"Detail": "Page count", "Score": x["pages_exact"]}, {"Detail": "Product count", "Score": x["products_exact"]}, {"Detail": "Budget", "Score": x["budget_exact"]},
                           {"Detail": "Features found that were really asked for", "Score": x["feature_precision"]}, {"Detail": "Requested features that were found", "Score": x["feature_recall"]},
                           {"Detail": f"Related project is relevant ({retrieval['answerable']} cases)", "Score": retrieval["in_app_correct"]}]), hide_index=True, width="stretch",
             column_config={"Score": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1)})
st.caption("Built-in rules miss about a quarter of requested features. This is the gap Claude is meant to close.")
