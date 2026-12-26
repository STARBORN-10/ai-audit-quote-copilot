import copy
import json
from pathlib import Path

import pytest

from copilot.audit import safety
from copilot.audit.agents import AgentReply, LeadReply, RawFinding, accept, run_audit
from copilot.audit.checks import run_checks
from copilot.llm import LLMUnavailable

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def shop():
    return json.loads((ROOT / "samples" / "demo_shop.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://localhost", "http://10.0.0.5", "http://192.168.1.1", "http://169.254.169.254/latest/meta-data", "http://[::1]/", "file:///etc/passwd",
                                 "ftp://example.com", "http://user:pw@example.com", "http://example.com:8080", "http://0.0.0.0", "javascript:alert(1)", ""])
def test_private_and_odd_addresses_are_refused(url):
    with pytest.raises(safety.UnsafeURL):
        safety.check(url)


def test_known_faults_in_the_demo_shop_are_found(shop):
    failed = {e.title for e in run_checks(shop) if not e.passed}
    assert {"Set up for phone screens", "Page title", "Search description", "One main heading", "Images described", "Form fields labelled", "Text contrast", "WhatsApp chat link"} <= failed


def test_a_repaired_page_passes(shop):
    page = copy.deepcopy(shop)
    page["files"]["sitemap.xml"]["status"] = 200
    for view in page["views"].values():
        view.update(viewport="width=device-width", heroActions=["Call us"], smallText=0, title="Handmade sarees in Jaipur | Gulmohar", description="x" * 100, h1=["Sarees"], structuredData=1, ogImage="a.jpg", oversized=0,
                    lang="en", lowContrast=0, missingAlt=0, unlabelled=0, whatsapp=True, words=400, trust=True, privacy=True)
    assert [e.title for e in run_checks(page) if not e.passed] == []
    assert run_audit(page).findings == []


def finding(**fields):
    return RawFinding(**{"title": "t", "why_it_matters": "w", "fix": "f", "severity": "high", "evidence_ids": [], **fields})


def test_findings_without_evidence_are_rejected(shop):
    evidence = run_checks(shop)
    failed = next(e.id for e in evidence if e.agent == "seo" and not e.passed)
    passed = next(e.id for e in evidence if e.agent == "seo" and e.passed)
    kept, rejected = accept([finding(evidence_ids=[failed]), finding(evidence_ids=[passed]), finding(evidence_ids=["SE99"]), finding(seen_in="mobile", where="top")], "seo", evidence)
    assert len(kept) == 1 and rejected == 3


def test_only_the_design_agent_may_use_screenshots(shop):
    kept, _ = accept([finding(seen_in="mobile", where="top")], "ux", run_checks(shop))
    assert kept[0].basis == "seen by AI"


class FakeClaude:
    """Stands in for the API: answers by schema, and fails for the agents listed."""
    def __init__(self, page, lead, broken=()):
        self.evidence, self.lead, self.broken, self.images = run_checks(page), lead, broken, 0

    def ask(self, system, content, schema, effort="medium"):
        if schema is LeadReply:
            return self.lead
        agent = next(a for a, name in {"ux": "UI and UX", "seo": "SEO", "speed": "Speed", "accessibility": "Accessibility", "content": "Content and"}.items() if f"the {name}" in system)
        if agent in self.broken:
            raise LLMUnavailable("offline")
        self.images += sum(block["type"] == "image" for block in content)
        ids = [e.id for e in self.evidence if e.agent == agent and not e.passed][:1]
        return AgentReply(findings=[finding(title=agent, evidence_ids=ids)] if ids else [])


def test_agents_run_together_and_one_failure_does_not_stop_the_audit(shop):
    claude = FakeClaude(shop, LeadReply(order=[1, 0, 0, 99], headline="Hard to use on a phone", pitch="Start with the phone layout."), broken=("seo",))
    report = run_audit(shop, claude)
    assert claude.images == 2 and "seo" not in report.ai_agents and "lead" in report.ai_agents
    assert len(report.findings) == 2 and any("SEO" in n for n in report.notices)


def test_a_pitch_that_mentions_money_is_replaced(shop):
    report = run_audit(shop, FakeClaude(shop, LeadReply(order=[0], headline="Only ₹999 today", pitch="50% off")))
    assert "999" not in report.headline and "lead" not in report.ai_agents


def test_redirect_to_a_private_address_stops_the_audit(monkeypatch, tmp_path):
    """The first check is bypassed here, as a redirect or DNS change would do. The second check must still stop it."""
    import functools
    import http.server
    import threading

    from copilot.audit import collector
    (tmp_path / "index.html").write_text("<h1>router login</h1>", encoding="utf-8")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(collector.safety, "check", lambda url: url)
    with pytest.raises(collector.AuditError, match="private network"):
        collector.collect(f"http://127.0.0.1:{server.server_port}/")
    server.shutdown()
