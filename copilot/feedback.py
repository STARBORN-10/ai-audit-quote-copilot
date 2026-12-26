"""Team decisions, stored without contact details, ready to become training data."""
from __future__ import annotations

import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

DB = Path(os.getenv("COPILOT_FEEDBACK_DB", Path(__file__).resolve().parent.parent / "data" / "feedback.db"))
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


def saving_enabled() -> bool:
    """Off on the public demo, where strangers type into the box."""
    return os.getenv("COPILOT_SAVE_FEEDBACK") == "1"


def redact(text: str) -> str:
    return PHONE.sub("[phone]", EMAIL.sub("[email]", text))


def make_record(result, final_package: str, edited: bool) -> dict:
    return {"decided_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "inquiry": redact(result.inquiry), "suggested": result.decision.package, "final": final_package,
            "confidence": round(result.decision.confidence, 3), "text_edited": int(edited)}


def save(record: dict) -> None:
    with sqlite3.connect(DB) as db:
        db.execute("CREATE TABLE IF NOT EXISTS decisions (decided_at TEXT, inquiry TEXT, suggested TEXT, final TEXT, confidence REAL, text_edited INTEGER)")
        db.execute("INSERT INTO decisions VALUES (:decided_at, :inquiry, :suggested, :final, :confidence, :text_edited)", record)


def to_training_rows(records: list[dict]) -> str:
    """Same format as data/*_inquiries.psv, so `python -m evals.select_model` can learn from it."""
    from .extract import detect_language
    rows = []
    for r in records:
        text = re.sub(r"[|\r\n]+", " ", r["inquiry"]).strip()
        if text:
            rows.append(f"{r['final']}|{detect_language(text)}|||||{text}")
    return "\n".join(rows) + ("\n" if rows else "")
