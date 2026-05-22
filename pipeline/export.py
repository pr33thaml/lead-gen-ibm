"""Export marketer shortlist for CRM handoff."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "data" / "runs"
EXPORT_DIR = ROOT / "data" / "exports"


def export_crm_shortlist(run_id: str, companies: list[str]) -> Path:
    """Write CRM-ready CSV for approved shortlist."""
    run_dir = RUNS_DIR / run_id
    scored_path = run_dir / "scored.json"
    if not scored_path.exists():
        raise FileNotFoundError(f"Run not found: {run_id}")

    scored = json.loads(scored_path.read_text(encoding="utf-8"))
    by_name = {r["company"]: r for r in scored}
    rows = []
    for name in companies:
        r = by_name.get(name, {"company": name})
        rows.append(
            {
                "company": name,
                "tier": r.get("tier", ""),
                "score": r.get("score", ""),
                "fit_headline": r.get("fit_headline", ""),
                "hq": r.get("hq", ""),
                "suggested_contact_roles": "; ".join(r.get("suggested_roles", [])),
                "marketer_status": "approved_shortlist",
                "run_id": run_id,
            }
        )

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    out = EXPORT_DIR / f"crm_shortlist_{run_id}.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    return out
