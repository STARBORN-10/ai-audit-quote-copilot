"""Save the two audits that ship with the app, so the demo works even when a site or browser is unavailable."""
import functools, http.server, json, sys, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from copilot.audit.collector import collect

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def demo_shop() -> dict:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "samples" / "demo_shop")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page = collect(f"http://127.0.0.1:{server.server_port}/", allow_private=True); server.shutdown()
    page.update(requested_url="https://gulmohar-sarees.example/", final_url="https://gulmohar-sarees.example/", fictional=True)
    return page

targets = {"demo_shop": demo_shop, "cynbit": lambda: collect("https://cynbit.in/")}
if sys.argv[1:] == ["--style"]:  # add how cynbit.in looks, without measuring it again
    path = ROOT / "samples" / "cynbit.json"; page = json.loads(path.read_text(encoding="utf-8")); page["style"] = collect("https://cynbit.in/", style_only=True)["style"]
    path.write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8"); sys.exit()
for name in sys.argv[1:] or targets:
    (ROOT / "samples" / f"{name}.json").write_text(json.dumps(targets[name](), ensure_ascii=False), encoding="utf-8"); print("saved", name)
