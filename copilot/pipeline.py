"""Inquiry and optional website in, priced draft proposal out."""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import date
from typing import Callable

from .audit.agents import AuditReport, run_audit
from .classifier import Decision, classify, rule_package
from .extract import extract_with_rules
from .llm import Claude, LLMUnavailable, extract_with_llm, has_key
from .pricing import build_quote
from .proposal import Draft, write_draft
from .retrieval import best_match
from .schemas import FeatureRequest, Quote, Requirements

MAX_INQUIRY = 6000


@dataclass
class Result:
    inquiry: str
    requirements: Requirements
    decision: Decision
    quote: Quote
    draft: Draft
    draft_by: str
    extracted_by: str
    case: dict | None = None
    audit: AuditReport | None = None
    notices: list[str] = field(default_factory=list)
    cost_usd: float | None = None
    ai_calls: int = 0

    @property
    def needs_person(self) -> bool:
        return self.decision.needs_review or self.quote.package == "needs_human"


def read_pdf(data: bytes) -> str:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError
    try:
        text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages[:10]).strip()
    except (PyPdfError, ValueError, KeyError) as error:
        raise ValueError("This PDF could not be read. Paste the text instead.") from error
    if not text:
        raise ValueError("This PDF has no readable text, so it may be a scan. Paste the text instead.")
    return text


def run(inquiry: str, page: dict | None = None, use_ai: bool = True, on: date | None = None, claude: Claude | None = None,
        progress: Callable[[str], None] = lambda _: None) -> Result:
    """`page` is a collected website (see audit.collector). Every AI step has a rule-based fallback."""
    inquiry, notices = inquiry.strip()[:MAX_INQUIRY], []
    if use_ai and claude is None and has_key():
        claude = Claude()
    if not use_ai:
        claude = None

    progress("Reading the inquiry")
    requirements, extracted_by = extract_with_rules(inquiry), "rules"
    if claude and inquiry:
        try:
            requirements, dropped = extract_with_llm(claude, inquiry)
            extracted_by = "claude"
            if dropped:
                notices.append(f"Ignored {len(dropped)} AI claim{'s' if len(dropped) > 1 else ''} that the inquiry does not support.")
        except LLMUnavailable as error:
            notices.append(f"{error} The inquiry was read with built-in rules.")

    audit = None
    if page:
        progress("Five agents are checking the website")
        audit = run_audit(page, claude)
        notices += audit.notices

    progress("Choosing a package and pricing it")
    if page and rule_package(requirements) in (None, "redesign"):
        decision = Decision("redesign", 1.0, "website", "redesign", rule_package(requirements), False, "A current website was given and nothing larger was asked for.")
        if not requirements.wants("redesign"):
            requirements.features.append(FeatureRequest(feature="redesign", quote="Website address given"))
    else:
        decision = classify(inquiry, requirements)
    quote = build_quote(requirements, decision.package, on)
    case = best_match(f"{requirements.business_type or ''} {inquiry}") if inquiry and decision.package != "needs_human" else None

    progress("Writing the proposal")
    draft, draft_by = write_draft(requirements, quote, inquiry, audit, case, claude)
    return Result(inquiry, requirements, decision, quote, draft, draft_by, extracted_by, case, audit, notices,
                  claude.usage.cost_usd if claude else None, claude.usage.calls if claude else 0)
