"""Composite lead scoring with documented math (prototype features)."""

from __future__ import annotations

import math
from typing import Any

DIMENSION_LABELS = {
    "geo_fit": "Market location",
    "ai_fit": "AI & automation",
    "marketing_fit": "Marketing maturity",
    "sponsorship_fit": "Events & sponsorship",
}

# Saturation constant for keyword-density curve: 1 - exp(-λk)
LAMBDA_KW = 0.45
# Blend raw dimension score with cohort min-max (α·raw + (1-α)·normalized)
ALPHA_RAW = 0.55


def scoring_model_doc(weights: dict[str, float]) -> dict[str, Any]:
    w = {k: round(weights.get(k, 0.25), 4) for k in DIMENSION_LABELS}
    return {
        "version": "composite-v2",
        "composite": "Sᵢ = Σⱼ wⱼ·Bᵢⱼ  where  Bᵢⱼ = α·Rᵢⱼ + (1-α)·Nᵢⱼ",
        "raw_dimension": "Rᵢⱼ = 100·fⱼ(xᵢ)  (feature functions below)",
        "cohort_normalize": "Nᵢⱼ = 100·(Rᵢⱼ - minⱼ)/(maxⱼ - minⱼ + ε)",
        "keyword_density": "f_kw(k) = 1 - exp(-λ·k),  λ=0.45",
        "geo_binary": "f_geo = 1 if HQ∈{DE,DACH} else 0.55",
        "percentile": "Pᵢ = 100·|{j: Sⱼ < Sᵢ}| / (n-1)",
        "confidence": "Cᵢ = 100·min(1, evidence_hits / 6)",
        "alpha_raw_blend": ALPHA_RAW,
        "weights": w,
    }


def _clamp(n: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, n))


def _keyword_hits(text: str, keywords: list[str]) -> list[str]:
    text_l = text.lower()
    return [k for k in keywords if k.lower() in text_l]


def _density_score(hit_count: int) -> float:
    """Saturating keyword relevance: 100 * (1 - e^(-λk))."""
    return 100.0 * (1.0 - math.exp(-LAMBDA_KW * hit_count))


def _tier(score: int) -> str:
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    if score >= 60:
        return "C"
    return "D"


def _tier_label(tier: str) -> str:
    return {
        "A": "Priority target",
        "B": "Strong candidate",
        "C": "Watchlist",
        "D": "Low fit",
    }.get(tier, "Unranked")


def _compute_raw_features(
    company: dict[str, Any], cluster: dict[str, Any]
) -> dict[str, Any]:
    keywords = cluster.get("keywords", [])
    notes = company.get("notes", "") + " " + company.get("evidence", "")
    hq = company.get("hq", "")

    ai_terms = ["ai", "artificial intelligence", "machine learning", "einstein", "deep learning", "llm", "automation", "iot"]
    mkt_terms = ["marketing", "crm", "cloud", "experience", "growth", "brand", "personalization", "analytics", "fintech", "health"]
    sponsor_terms = ["sponsorship", "sponsor", "event", "motorsport", "conference", "partnership", "brand", "esg", "sustainability"]

    ai_hits = _keyword_hits(notes, ai_terms + keywords)
    mkt_hits = _keyword_hits(notes, mkt_terms + keywords)
    sponsor_hits = _keyword_hits(notes, sponsor_terms)

    geo_binary = 1.0 if "germany" in hq.lower() or "dach" in hq.lower() else 0.55

    raw = {
        "geo_fit": round(100 * geo_binary, 2),
        "ai_fit": round(_density_score(len(ai_hits)), 2),
        "marketing_fit": round(_density_score(len(mkt_hits)), 2),
        "sponsorship_fit": round(_density_score(len(sponsor_hits)), 2),
    }

    return {
        "raw": raw,
        "features": {
            "geo_binary": geo_binary,
            "ai_keyword_hits": len(ai_hits),
            "marketing_keyword_hits": len(mkt_hits),
            "sponsorship_keyword_hits": len(sponsor_hits),
        },
        "matched_keywords": list(dict.fromkeys(ai_hits + mkt_hits + sponsor_hits)),
        "notes": notes.strip(),
        "hq": hq,
        "ai_terms": ai_terms,
        "mkt_terms": mkt_terms,
        "sponsor_terms": sponsor_terms,
    }


def _normalize_cohort(raw_matrix: list[dict[str, float]]) -> list[dict[str, float]]:
    """Min-max normalize each dimension across the cohort."""
    dims = list(DIMENSION_LABELS.keys())
    mins = {d: min(r[d] for r in raw_matrix) for d in dims}
    maxs = {d: max(r[d] for r in raw_matrix) for d in dims}
    out = []
    for r in raw_matrix:
        row = {}
        for d in dims:
            span = maxs[d] - mins[d]
            if span < 1e-6:
                row[d] = r[d]  # no spread in cohort — keep raw
            else:
                row[d] = round(100.0 * (r[d] - mins[d]) / span, 2)
        out.append(row)
    return out


def _blend(raw: float, normed: float) -> float:
    return ALPHA_RAW * raw + (1.0 - ALPHA_RAW) * normed


def _build_company_score(
    company: dict[str, Any],
    cluster: dict[str, Any],
    blended: dict[str, float],
    raw: dict[str, float],
    normalized: dict[str, float],
    weights: dict[str, float],
    human_context: str,
    feats: dict[str, Any],
) -> dict[str, Any]:
    name = company.get("company", "Unknown")
    hq = feats["hq"]
    notes = feats["notes"]

    signals = []
    total = 0.0
    w_sum = sum(weights.get(d, 0.25) for d in DIMENSION_LABELS)

    for dim, label in DIMENSION_LABELS.items():
        w = weights.get(dim, 0.25) / w_sum
        r, n, b = raw[dim], normalized[dim], blended[dim]
        contribution = round(b * w, 2)
        total += contribution
        strength = "Strong" if b >= 75 else "Moderate" if b >= 55 else "Weak"
        signals.append(
            {
                "dimension": dim,
                "label": label,
                "raw_score": r,
                "normalized_score": n,
                "blended_score": round(b, 2),
                "weight_pct": round(w * 100, 1),
                "contribution": contribution,
                "strength": strength,
                "evidence": _evidence_for_dim(
                    dim, hq, notes, feats["ai_terms"], feats["mkt_terms"], feats["sponsor_terms"]
                ),
            }
        )

    score = round(_clamp(total))
    evidence_hits = len(feats["matched_keywords"])
    confidence = round(100 * min(1.0, evidence_hits / 6.0))

    tier = _tier(score)
    fit_points = _build_fit_points(name, hq, notes, signals, feats["matched_keywords"])
    fit_headline = f"{_tier_label(tier)} · composite {score}"

    formula_parts = [f"{s['blended_score']}×{s['weight_pct']}%" for s in signals]
    math_detail = f"Weighted composite: {score}/100 (profile: {', '.join(formula_parts[:2])}…)"

    return {
        "company": name,
        "score": score,
        "tier": tier,
        "tier_label": _tier_label(tier),
        "percentile": None,  # filled in score_all
        "confidence": confidence,
        "fit_headline": fit_headline,
        "fit_points": fit_points,
        "score_formula": math_detail,
        "why_relevant": _build_why_relevant(name, hq, notes, signals, score),
        "human_summary": fit_headline,
        "signals": signals,
        "matched_keywords": feats["matched_keywords"],
        "hq": hq,
        "source_notes": notes,
        "suggested_roles": _suggest_roles(cluster, notes),
        "ai_recommendation": tier in ("A", "B"),
        "features": feats["features"],
    }


def _build_fit_points(
    name: str, hq: str, notes: str, signals: list[dict[str, Any]], matched: list[str]
) -> list[str]:
    geo = "German market presence" if "germany" in hq.lower() else f"Market: {hq}"
    ordered = sorted(signals, key=lambda s: s["blended_score"], reverse=True)
    top = ordered[0]
    points = [
        geo,
        f"Strongest area: {top['label']} ({top['blended_score']}/100 — {top['strength'].lower()} fit)",
    ]
    if matched:
        points.append(f"Keyword density matches: {', '.join(matched[:4])}")
    if notes:
        points.append(notes[:100])
    return points[:4]


def score_all(
    companies: list[dict[str, Any]], cluster: dict[str, Any], human_context: str = ""
) -> list[dict[str, Any]]:
    weights = cluster.get("scoring_weights") or {
        "geo_fit": 0.25,
        "ai_fit": 0.25,
        "marketing_fit": 0.25,
        "sponsorship_fit": 0.25,
    }

    feat_rows = [_compute_raw_features(c, cluster) for c in companies]
    raw_matrix = [f["raw"] for f in feat_rows]
    norm_matrix = _normalize_cohort(raw_matrix)

    scored = []
    for company, feats, normed in zip(companies, feat_rows, norm_matrix):
        raw = feats["raw"]
        blended = {d: round(_blend(raw[d], normed[d]), 2) for d in DIMENSION_LABELS}
        scored.append(
            _build_company_score(company, cluster, blended, raw, normed, weights, human_context, feats)
        )

    scored.sort(key=lambda x: x["score"], reverse=True)
    n = len(scored)
    for i, row in enumerate(scored):
        if n <= 1:
            row["percentile"] = 100
        else:
            below = sum(1 for o in scored if o["score"] < row["score"])
            row["percentile"] = round(100 * below / (n - 1))

    return scored


def _evidence_for_dim(dim: str, hq: str, notes: str, ai_t: list, mkt_t: list, sp_t: list) -> str:
    if dim == "geo_fit":
        return hq or "HQ not verified"
    pools = {"ai_fit": ai_t, "marketing_fit": mkt_t, "sponsorship_fit": sp_t}
    return _pick_evidence(notes, pools.get(dim, []))


def _suggest_roles(cluster: dict[str, Any], notes: str) -> list[str]:
    roles = ["Head of Marketing", "Marketing Director"]
    n = notes.lower()
    if "sponsor" in n or "event" in n:
        roles.append("Head of Sponsoring / Partnerships")
    if "enterprise" in n or "b2b" in n:
        roles.append("Executive Manager / VP Sales")
    if "health" in n or "medtech" in cluster.get("id", ""):
        roles.append("Medical Marketing Lead")
    if "fintech" in cluster.get("id", ""):
        roles.append("Growth Marketing Lead")
    return roles[:3]


def _pick_evidence(text: str, terms: list[str]) -> str:
    text_l = text.lower()
    for t in terms:
        if t.lower() in text_l:
            return f"Evidence: “{text.strip()[:70]}…”" if len(text) > 70 else f"Evidence: “{text.strip()}”"
    return "Inferred from positioning notes (seed)"


def _build_why_relevant(
    name: str, hq: str, notes: str, signals: list[dict[str, Any]], score: int
) -> str:
    top = sorted(signals, key=lambda s: s["blended_score"], reverse=True)[:2]
    parts = [f"{s['label']} {s['blended_score']}" for s in top]
    return f"{hq} · {' · '.join(parts)} · Composite {score}"
