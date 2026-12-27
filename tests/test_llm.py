"""Checks the exact request sent to Claude, using a fake network instead of the real API."""
import json

import anthropic
import pytest

from copilot.audit.agents import AgentReply
from copilot.llm import MODEL, Claude, LLMUnavailable, extract_with_llm, image_block

http = pytest.importorskip("httpx2")


def claude_with(text: str, stop: str = "end_turn", status: int = 200):
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        if status != 200:
            return http.Response(status, json={"type": "error", "error": {"type": "api_error", "message": "x"}})
        return http.Response(200, json={"id": "msg_1", "type": "message", "role": "assistant", "model": MODEL, "content": [{"type": "text", "text": text}],
                                        "stop_reason": stop, "stop_sequence": None, "usage": {"input_tokens": 1000, "output_tokens": 100}})
    client = anthropic.Anthropic(api_key="test", max_retries=0, http_client=http.Client(transport=http.MockTransport(handler)))
    return Claude(client), seen


def test_request_shape_and_cost():
    claude, seen = claude_with('{"findings": []}')
    assert claude.ask("system", [image_block("QUJD"), {"type": "text", "text": "hi"}], AgentReply, effort="low").findings == []
    body = seen[0]
    assert body["model"] == MODEL and body["output_config"]["effort"] == "low" and body["output_config"]["format"]["type"] == "json_schema"
    assert body["fallbacks"] == "default" and "temperature" not in body
    assert body["messages"][0]["content"][0]["source"]["media_type"] == "image/jpeg"
    assert claude.usage.calls == 1 and claude.usage.cost_usd == pytest.approx(0.006)


@pytest.mark.parametrize("text,stop,status", [('{"findings": []}', "refusal", 200), ('{"find', "max_tokens", 200), ("", "end_turn", 500), ("", "end_turn", 401), ("", "end_turn", 429)])
def test_every_failure_becomes_one_error_type(text, stop, status):
    claude, _ = claude_with(text, stop, status)
    with pytest.raises(LLMUnavailable):
        claude.ask("s", "c", AgentReply)


def test_ai_reading_drops_what_the_client_never_said():
    claude, _ = claude_with(json.dumps({"pages": 5, "pages_quote": "5 pages", "budget_inr": 99999, "budget_quote": "99,999", "features": [{"feature": "mobile_app", "quote": "an app"}]}))
    clean, dropped = extract_with_llm(claude, "I need 5 pages")
    assert clean.pages == 5 and clean.budget_inr is None and clean.features == [] and len(dropped) == 2


def test_empty_credit_gives_one_clear_message_per_step():
    import json
    from pathlib import Path

    import anthropic
    import httpx

    from copilot.llm import Claude
    from copilot.pipeline import run

    class NoCredit:
        class beta:
            class messages:
                @staticmethod
                def parse(**_):
                    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
                    raise anthropic.BadRequestError("Your credit balance is too low", response=httpx.Response(400, request=request), body=None)

    page = json.loads((Path(__file__).parent.parent / "samples" / "demo_shop.json").read_text(encoding="utf-8"))
    result = run("Our website looks old, please improve it", page, claude=Claude(NoCredit()))
    assert result.quote.items and result.audit.findings and len(result.notices) == 2
    assert all("credit for this demo has run out" in n for n in result.notices)
