"""Human feedback — ratings and shortlist overrides."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEEDBACK_DIR = ROOT / "data" / "feedback"
FEEDBACK_FILE = FEEDBACK_DIR / "feedback.jsonl"
SHORTLIST_OVERRIDE = FEEDBACK_DIR / "shortlist_override.json"


def append_feedback(
    *,
    company: str,
    run_id: str,
    rating: int,
    note: str = "",
    shortlisted: bool = False,
    verdict: str = "",
) -> None:
    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "company": company,
        "run_id": run_id,
        "rating": rating,
        "note": note,
        "shortlisted": shortlisted,
        "verdict": verdict,
    }
    with FEEDBACK_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def load_feedback() -> list[dict]:
    if not FEEDBACK_FILE.exists():
        return []
    lines = FEEDBACK_FILE.read_text(encoding="utf-8").strip().splitlines()
    return [json.loads(ln) for ln in lines if ln.strip()]


def save_shortlist_override(companies: list[str], run_id: str) -> None:
    FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
    SHORTLIST_OVERRIDE.write_text(
        json.dumps(
            {
                "run_id": run_id,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "companies": companies,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def load_shortlist_override() -> dict | None:
    if not SHORTLIST_OVERRIDE.exists():
        return None
    return json.loads(SHORTLIST_OVERRIDE.read_text(encoding="utf-8"))
