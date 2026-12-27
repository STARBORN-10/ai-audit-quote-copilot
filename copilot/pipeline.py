"""Inquiry and optional website in, priced draft proposal out."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Callable

from .audit.agents import AuditReport, run_audit
from .classifier import Decision, classify, rule_package
from .concept import Brief, kind_of, write_words
from .extract import extract_with_rules
from .llm import Claude, LLMUnavailable, extract_with_llm, has_key
from .pricing import build_quote, not_in_price, rebuild_quote
from .proposal import Draft, template_draft, write_draft
from .retrieval import best_match
from .scope import Row, coverage, motion
from .schemas import FeatureRequest, Quote, Requirements

MAX_INQUIRY = 6000
NEW_LOOK = re.compile(r"looks? (?:very |so |too |really )?(?:old|dated|boring)|outdated|modern|new (?:look|design)|purani|naya (?:look|design)|पुरानी", re.I)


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
    brief: Brief | None = None
    rebuild: Quote | None = None  # the price of a new website, when the current one was checked

    @property
    def needs_person(self) -> bool:
        return self.decision.needs_review or self.quote.package == "needs_human" or self.unusual

    @property
    def unusual(self) -> bool:
        """The client asked for something the price list does not name, such as a particle morph."""
        return any(r.verdict in ("no", "agree") and (r.plain or r.label == "Not recognised") for r in self.coverage(self.quote))

    @property
    def healthy(self) -> bool:
        """The checked website passes at least three quarters of the checks, so a new one is hard to justify."""
        return bool(self.audit) and sum(e.passed for e in self.audit.evidence) >= 0.75 * len(self.audit.evidence)

    def coverage(self, quote: Quote) -> list[Row]:
        return coverage(self.inquiry, self.requirements, quote)

    @property
    def failing(self) -> bool:
        return bool(self.audit) and sum(e.passed for e in self.audit.evidence) < 0.5 * len(self.audit.evidence)

    @property
    def only_in_rebuild(self) -> list[str]:
        """What the client asked for that a new website includes and a redesign has no price for."""
        if not self.rebuild:
            return []
        still_missing = not_in_price(self.requirements, self.rebuild)
        return [f for f in not_in_price(self.requirements, self.quote) if f not in still_missing]

    @property
    def advice(self) -> str:
        """Package we suggest. A new site is better when the old one fails most checks, or when only a new one covers the request."""
        return self.rebuild.package if self.rebuild and (self.failing or self.only_in_rebuild) else self.quote.package

    @property
    def new_look(self) -> bool:
        """Show a new design? A healthy website gets one only if the client asked for a change of look."""
        return not self.healthy or self.requirements.wants("animations") or bool(NEW_LOOK.search(self.inquiry))

    def draft_for(self, quote: Quote) -> Draft:
        """The proposal text for another package. Text already written for this package is kept."""
        if quote.package == self.quote.package:
            return self.draft
        wanted = self.requirements
        if quote is self.rebuild:
            wanted = wanted.model_copy(update={"features": [f for f in wanted.features if f.feature != "redesign"]})
        return template_draft(wanted, quote, self.audit, self.case, business_name(self.brief))


def business_name(brief: Brief | None) -> str | None:
    return brief.name if brief and brief.name != "Your business" else None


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


def run(inquiry: str, page: dict | None = None, use_ai: bool = True, on: date | None = None, claude: Claude | None = None, brief: Brief | None = None,
        progress: Callable[[str], None] = lambda _: None, on_agent: Callable[[str, int], None] = lambda *_: None) -> Result:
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
        audit = run_audit(page, claude, on_agent)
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
    if brief is None:
        view = page["views"]["desktop"] if page else {}
        style = page.get("style") if page else None
        headline = " ".join([(style or {}).get("host") or "", view.get("title") or "", view.get("description") or ""])
        about = " ".join([inquiry, *[headline] * 3, (view.get("text") or "")[:1500]])  # the title says more about a business than the body
        brief = Brief(name=(style or {}).get("siteName") or "Your business", kind=kind_of(about), style=style)
    draft, draft_by = write_draft(requirements, quote, inquiry, audit, case, claude, business_name(brief))
    brief = replace(brief, features=frozenset(f.feature for f in requirements.features), motion=motion(inquiry))
    result_words = write_words(claude, brief, inquiry) if quote.package != "needs_human" else None
    rebuild = rebuild_quote(requirements, page.get("style") or {}, on) if page and quote.package == "redesign" else None
    return Result(inquiry, requirements, decision, quote, draft, draft_by, extracted_by, case, audit, notices,
                  claude.usage.cost_usd if claude else None, claude.usage.calls if claude else 0,
                  replace(brief, words=result_words), rebuild)
