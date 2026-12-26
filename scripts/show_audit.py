"""Print a saved audit in the terminal."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.stdout.reconfigure(encoding="utf-8")
from copilot.audit.agents import run_audit
for name in sys.argv[1:]:
    r = run_audit(json.loads((ROOT / "samples" / f"{name}.json").read_text(encoding="utf-8")))
    print(f"\n=== {name}: {r.headline}\n{r.pitch}")
    for e in r.evidence: print(f"  {'ok  ' if e.passed else 'FAIL'} {e.id} {e.title}: {e.measured} | {e.target}")
