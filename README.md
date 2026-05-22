# Lead Intel

Evidence-backed lead cluster pipeline for IBM CIC Germany marketing (~30% MVP).

## What it does

1. **Cluster** — YAML config defines query, geo, keywords, targets
2. **Discover** — LLM (if `OPENAI_API_KEY` set) or curated seed list
3. **Score** — Multi-signal rubric: geo, AI, marketing, sponsorship
4. **Trace** — Every run writes `manifest.json` + artifacts under `data/runs/<run_id>/`
5. **Dashboard** — Web UI (FastAPI): table, CSV export
6. **Human loop** — Ratings + shortlist overrides in `data/feedback/`

## Quick start

```bash
cd ~/Projects/lead-intel
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# CLI run
python -m pipeline.run

# Dashboard (recommended)
uvicorn server:app --reload --port 8080
# → http://localhost:8080
```

Optional: `export OPENAI_API_KEY=sk-...` for LLM discovery.

## Demo script (2 min)

1. Open dashboard → cluster **AI Marketing Germany**
2. Click **Run pipeline** → ~30 companies scored
3. Show **Why Relevant** + expand **Pipeline trace**
4. Download CSV
5. Rate 2 companies + save shortlist
6. Say: *"Task 3 contacts are GDPR phase 2 — we only output company-level signals today."*

## Project steps (20 total)

| Done tonight | Step |
|--------------|------|
| ✅ | 1–8 scaffold, cluster, discover, score, trace, UI, feedback, README |
| 🔜 | 9–20 scale, compare runs, contact roles, deploy |

## GDPR

- **v1**: Company-level data only. No personal emails/phones.
- **Task 3**: Use legitimate B2B sources + legal review before enrichment.

## Structure

```
clusters/          # Cluster definitions
pipeline/          # discover, score, trace, run, feedback
data/runs/         # Versioned pipeline outputs
server.py          # Web app (FastAPI)
web/               # UI (HTML/CSS/JS)
app.py             # Legacy Streamlit (optional)
```
