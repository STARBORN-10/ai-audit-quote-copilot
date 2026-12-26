"""Score the rule-based extractor on the development set and print its mistakes."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.stdout.reconfigure(encoding="utf-8")
from copilot.dataset import load
from copilot.extract import extract_with_rules
tp = fp = fn = 0; num = {"pages": 0, "products": 0, "budget": 0}; rows = load("dev")
for e in rows:
    r = extract_with_rules(e.text); got = {f.feature for f in r.features}
    tp += len(got & e.features); fp += len(got - e.features); fn += len(e.features - got)
    ok = {"pages": r.pages == e.pages, "products": r.products == e.products, "budget": r.budget_inr == e.budget}
    for k, v in ok.items(): num[k] += v
    if got != e.features or not all(ok.values()):
        print(f"[{e.package}] {e.text}\n    want {sorted(e.features)} got {sorted(got)}  {[k for k,v in ok.items() if not v]} {r.pages},{r.products},{r.budget_inr}")
print(f"features precision {tp/(tp+fp):.2f} recall {tp/(tp+fn):.2f}", {k: f"{v}/{len(rows)}" for k, v in num.items()})
