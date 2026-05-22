"""Orchestrate one pipeline run: discover → score → trace → export."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from pipeline.discover import discover
from pipeline.score import score_all, scoring_model_doc
from pipeline.trace import (
    append_step,
    build_manifest,
    create_run_dir,
    write_manifest,
)

ROOT = Path(__file__).resolve().parent.parent
CLUSTERS_DIR = ROOT / "clusters"
RUNS_DIR = ROOT / "data" / "runs"


def load_cluster(cluster_id: str | None = None, cluster_path: Path | None = None) -> dict:
    if cluster_path:
        path = cluster_path
    else:
        files = list(CLUSTERS_DIR.glob("*.yaml"))
        if cluster_id:
            path = CLUSTERS_DIR / f"{cluster_id}.yaml"
        else:
            path = files[0] if files else None
    if not path or not path.exists():
        raise FileNotFoundError(f"Cluster config not found: {cluster_id or cluster_path}")
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def run_pipeline(
    cluster_id: str | None = None,
    cluster_path: Path | None = None,
    *,
    human_context: str = "",
    weight_overrides: dict[str, float] | None = None,
) -> Path:
    cluster = load_cluster(cluster_id, cluster_path)
    if weight_overrides:
        cluster = {**cluster, "scoring_weights": {**cluster.get("scoring_weights", {}), **weight_overrides}}
    if human_context:
        cluster = {**cluster, "human_context": human_context}
    run_id = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
    run_dir = create_run_dir(RUNS_DIR, run_id)

    manifest = build_manifest(
        run_id=run_id,
        cluster=cluster,
        model="pending",
        output_count=0,
    )

    # Step: discover
    companies, source, model = discover(cluster)
    discovered_path = run_dir / "discovered.json"
    discovered_path.write_text(
        json.dumps({"source": source, "companies": companies}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    append_step(
        manifest,
        "discover",
        {"source": source, "count": len(companies), "artifact": str(discovered_path.name)},
    )
    manifest["model"] = model

    # Step: score
    scored = score_all(companies, cluster, human_context=human_context)
    scored_path = run_dir / "scored.json"
    scored_path.write_text(json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8")
    append_step(
        manifest,
        "score",
        {
            "count": len(scored),
            "top_score": scored[0]["score"] if scored else 0,
            "artifact": str(scored_path.name),
        },
    )

    # Step: shortlist
    shortlist_size = int(cluster.get("shortlist_size", 15))
    shortlist = scored[:shortlist_size]
    shortlist_path = run_dir / "shortlist.json"
    shortlist_path.write_text(json.dumps(shortlist, indent=2, ensure_ascii=False), encoding="utf-8")
    append_step(
        manifest,
        "shortlist",
        {"size": len(shortlist), "artifact": str(shortlist_path.name)},
    )

    # Step: CSV export
    import pandas as pd

    df = pd.DataFrame(
        [
            {
                "company": r["company"],
                "tier": r.get("tier"),
                "score": r["score"],
                "why_relevant": r["why_relevant"],
                "fit_headline": r.get("fit_headline", ""),
                "hq": r.get("hq", ""),
            }
            for r in scored
        ]
    )
    csv_path = run_dir / "leads.csv"
    df.to_csv(csv_path, index=False)
    append_step(manifest, "export_csv", {"artifact": str(csv_path.name), "rows": len(df)})

    manifest["output_count"] = len(scored)
    manifest["human_context"] = human_context
    manifest["scoring_weights"] = cluster.get("scoring_weights", {})
    manifest["scoring_model"] = scoring_model_doc(cluster.get("scoring_weights", {}))
    manifest["ai_shortlist"] = [r["company"] for r in scored[:shortlist_size]]
    manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
    write_manifest(run_dir, manifest)

    # Latest pointer for UI
    latest = RUNS_DIR / "latest.json"
    latest.write_text(
        json.dumps({"run_id": run_id, "run_dir": str(run_dir)}, indent=2),
        encoding="utf-8",
    )

    print(f"Run complete: {run_id}")
    print(f"  Companies: {len(scored)}")
    print(f"  Output: {run_dir}")
    return run_dir


if __name__ == "__main__":
    cid = sys.argv[1] if len(sys.argv) > 1 else None
    run_pipeline(cluster_id=cid)
