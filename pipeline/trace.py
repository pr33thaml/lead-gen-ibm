"""Pipeline traceability — every run is auditable."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def input_hash(cluster: dict[str, Any]) -> str:
    payload = json.dumps(cluster, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def create_run_dir(base: Path, run_id: str) -> Path:
    run_dir = base / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def append_step(manifest: dict[str, Any], name: str, detail: dict[str, Any]) -> None:
    manifest["steps"].append(
        {
            "name": name,
            "timestamp": _utc_now(),
            **detail,
        }
    )


def write_manifest(run_dir: Path, manifest: dict[str, Any]) -> Path:
    path = run_dir / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def build_manifest(
    *,
    run_id: str,
    cluster: dict[str, Any],
    model: str,
    output_count: int,
) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "cluster_id": cluster.get("id"),
        "cluster_name": cluster.get("name"),
        "query": cluster.get("query"),
        "started_at": _utc_now(),
        "input_hash": input_hash(cluster),
        "model": model,
        "output_count": output_count,
        "steps": [],
    }
