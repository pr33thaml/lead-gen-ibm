"""Lead Intel web server — HCAI workflow."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pipeline.export import export_crm_shortlist
from pipeline.feedback import append_feedback, load_feedback, load_shortlist_override, save_shortlist_override
from pipeline.run import ROOT, RUNS_DIR, load_cluster, run_pipeline

WEB_DIR = ROOT / "web"
app = FastAPI(title="Lead Intel", version="0.3.0")


def _cluster_payload(c: dict, cid: str) -> dict:
    return {
        "id": cid,
        "name": c.get("name"),
        "description": c.get("description", ""),
        "query": c.get("query"),
        "geo": c.get("geo"),
        "keywords": c.get("keywords", []),
        "target_count": c.get("target_count"),
        "shortlist_size": c.get("shortlist_size"),
        "scoring_weights": c.get("scoring_weights", {}),
    }


def _latest_run() -> tuple[Path | None, dict | None]:
    ptr = RUNS_DIR / "latest.json"
    if not ptr.exists():
        return None, None
    meta = json.loads(ptr.read_text(encoding="utf-8"))
    run_dir = Path(meta["run_dir"])
    if not run_dir.exists():
        return None, None
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    scored = json.loads((run_dir / "scored.json").read_text(encoding="utf-8"))
    return run_dir, {"manifest": manifest, "scored": scored, "run_id": meta["run_id"]}


class RunRequest(BaseModel):
    cluster_id: str = "ai_marketing_germany"
    human_context: str = ""
    weight_overrides: Optional[Dict[str, float]] = None


class ReviewRequest(BaseModel):
    company: str
    run_id: str
    verdict: str = Field(pattern="^(approve|reject|maybe)$")
    rating: int = Field(ge=1, le=5, default=3)
    note: str = ""
    shortlisted: bool = False


class ShortlistRequest(BaseModel):
    run_id: str
    companies: list[str]


@app.get("/", response_class=HTMLResponse)
def index():
    return (WEB_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/api/clusters")
def list_clusters():
    out = []
    for path in sorted((ROOT / "clusters").glob("*.yaml")):
        out.append(_cluster_payload(load_cluster(path.stem), path.stem))
    return out


@app.get("/api/clusters/{cluster_id}")
def get_cluster(cluster_id: str):
    try:
        c = load_cluster(cluster_id)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e)) from e
    return _cluster_payload(c, cluster_id)


@app.post("/api/run")
def run(req: RunRequest):
    try:
        run_dir = run_pipeline(
            cluster_id=req.cluster_id,
            human_context=req.human_context.strip(),
            weight_overrides=req.weight_overrides,
        )
    except FileNotFoundError as e:
        raise HTTPException(404, str(e)) from e
    except Exception as e:
        raise HTTPException(500, f"Pipeline error: {e}") from e
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    scored = json.loads((run_dir / "scored.json").read_text(encoding="utf-8"))
    cluster = load_cluster(req.cluster_id)
    return {
        "ok": True,
        "run_id": manifest["run_id"],
        "count": len(scored),
        "manifest": manifest,
        "leads": scored,
        "cluster": _cluster_payload(cluster, req.cluster_id),
        "ai_shortlist": manifest.get("ai_shortlist", []),
        "scoring_weights": manifest.get("scoring_weights", {}),
    }


@app.get("/api/latest")
def latest():
    _, data = _latest_run()
    if not data:
        return {"has_run": False}
    cid = data["manifest"].get("cluster_id", "ai_marketing_germany")
    cluster = load_cluster(cid)
    reviews = [f for f in load_feedback() if f.get("run_id") == data["run_id"]]
    shortlist = load_shortlist_override()
    return {
        "has_run": True,
        "cluster": _cluster_payload(cluster, cid),
        "human_context": data["manifest"].get("human_context", ""),
        "scoring_weights": data["manifest"].get("scoring_weights", {}),
        "ai_shortlist": data["manifest"].get("ai_shortlist", []),
        "reviews": reviews,
        "shortlist": shortlist.get("companies", []) if shortlist and shortlist.get("run_id") == data["run_id"] else [],
        **data,
        "csv_url": f"/api/runs/{data['run_id']}/csv",
    }


@app.get("/api/runs/{run_id}/csv")
def download_csv(run_id: str):
    csv_path = RUNS_DIR / run_id / "leads.csv"
    if not csv_path.exists():
        raise HTTPException(404, "Run not found")
    return FileResponse(csv_path, filename=f"leads_{run_id}.csv", media_type="text/csv")


@app.post("/api/review")
def review(req: ReviewRequest):
    append_feedback(
        company=req.company,
        run_id=req.run_id,
        rating=req.rating,
        note=req.note,
        shortlisted=req.shortlisted or req.verdict == "approve",
        verdict=req.verdict,
    )
    return {"ok": True}


@app.post("/api/shortlist")
def shortlist(req: ShortlistRequest):
    if not req.companies:
        raise HTTPException(400, "Shortlist is empty — approve companies first")
    save_shortlist_override(req.companies, req.run_id)
    try:
        path = export_crm_shortlist(req.run_id, req.companies)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e)) from e
    return {
        "ok": True,
        "count": len(req.companies),
        "crm_file": path.name,
        "download_url": f"/api/exports/{path.name}",
    }


@app.get("/api/exports/{filename}")
def download_export(filename: str):
    if ".." in filename or "/" in filename:
        raise HTTPException(400, "Invalid filename")
    path = ROOT / "data" / "exports" / filename
    if not path.exists():
        raise HTTPException(404, "Export not found")
    return FileResponse(path, filename=filename, media_type="text/csv")


@app.get("/api/feedback")
def feedback_history():
    return load_feedback()


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
