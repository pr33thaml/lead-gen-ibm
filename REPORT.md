# Lead Intel — Project Report (Draft)

## Tech stack

### Current (prototype)

| Layer | Technology |
|-------|------------|
| Language | Python 3.9+ |
| API / server | FastAPI + Uvicorn |
| Frontend | HTML, CSS, JavaScript (no React build) |
| Data / config | YAML (clusters), JSON (runs, feedback) |
| Scoring / export | pandas |
| Optional AI discovery | OpenAI API (`gpt-4o-mini`) if `OPENAI_API_KEY` set |
| Version control | Git |

### Planned (upcoming weeks)

| Layer | Options |
|-------|---------|
| Database | PostgreSQL or SQLite for runs, reviews, clusters |
| Job queue | Celery / Redis or scheduled cron for recurring pipeline runs |
| Live data | Licensed B2B APIs, event lists, CRM import (HubSpot/Salesforce export) |
| LLM | OpenAI / Azure OpenAI with cited sources |
| Auth | SSO or simple team login for marketing workspace |
| Deploy | Docker + cloud VM, or IBM Cloud Code Engine |
| CRM handoff | HubSpot / Salesforce API (Task 4 — later phase) |

---

## Implemented (now)

- **Task 1 (partial):** Lead pipeline — discover → score → shortlist → CSV; 5 initiative clusters; auditable `manifest.json` per run
- **Task 2 (yes):** Four scoring dimensions, tiers A–D, percentile, confidence; marketer approve/hold/reject; system vs marketer shortlist; CRM CSV export
- **UI:** IBM-style workspace; example calculation per account (collapsed); run manifest for audit
- **Data:** Curated seed companies per cluster (~25–30 per run) for demo; optional LLM discovery

## Not implemented yet

- **Task 1 gap:** 100–500 companies per cluster from live sources
- **Task 3:** Named contacts, phone, email (GDPR/legal source required)
- **Task 4:** Automated CRM outreach, A/B testing
- Compare runs over time, team accounts, production hosting

---

## Roadmap (suggested weeks)

| Week | Focus |
|------|--------|
| 1 | Stabilize demo, report, one real data source (CSV import or API) |
| 2 | Scale discovery to 100+ companies; improve scoring validation |
| 3 | Human feedback loop v2; run comparison; documentation for IBM |
| 4 | GDPR review for contact enrichment; role → contact vendor pilot |
| 5+ | CRM integration, recurring scheduled runs, deploy shared environment |

---

## Share with friends

### Option A — GitHub (recommended)

```bash
cd ~/Projects/lead-intel
git add .
git commit -m "Lead Intel prototype"
# Create repo on GitHub, then:
git remote add origin https://github.com/YOUR_USER/lead-intel.git
git push -u origin main
```

Friends clone:

```bash
git clone https://github.com/YOUR_USER/lead-intel.git
cd lead-intel
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./start.sh
```

Open http://localhost:8080

### Option B — Zip file

Zip `~/Projects/lead-intel` (exclude `.venv` and `data/runs/*` to keep size small). Send via Drive/WeTransfer.

### Option C — Same network demo

Run `./start.sh`, share your machine IP: `http://YOUR_IP:8080` (firewall must allow port 8080).

**Do not commit:** `.env`, API keys, or real contact PII.
