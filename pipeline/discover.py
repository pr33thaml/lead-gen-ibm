"""Company discovery — LLM when available, evidence-backed seed otherwise."""

from __future__ import annotations

import json
import os
from typing import Any

# Curated seed: real companies with public positioning (demo + offline fallback)
SEED_COMPANIES: list[dict[str, str]] = [
    {"company": "SAP", "hq": "Germany", "notes": "Enterprise AI platform, marketing cloud"},
    {"company": "Adobe", "hq": "Germany (EU)", "notes": "Marketing cloud, Experience Cloud AI"},
    {"company": "HubSpot", "hq": "Germany (EU)", "notes": "CRM + AI marketing tools"},
    {"company": "Salesforce", "hq": "Germany", "notes": "Einstein AI, marketing automation"},
    {"company": "Siemens", "hq": "Germany", "notes": "Industrial AI, brand sponsorships"},
    {"company": "Bosch", "hq": "Germany", "notes": "IoT + AI marketing tech partnerships"},
    {"company": "Zalando", "hq": "Germany", "notes": "E-commerce AI personalization"},
    {"company": "Delivery Hero", "hq": "Germany", "notes": "Performance marketing, AI ops"},
    {"company": "TeamViewer", "hq": "Germany", "notes": "B2B SaaS, sponsorship activations"},
    {"company": "Celonis", "hq": "Germany", "notes": "Process intelligence, enterprise marketing"},
    {"company": "Personio", "hq": "Germany", "notes": "HR tech, employer brand marketing"},
    {"company": "Adjust", "hq": "Germany", "notes": "Mobile marketing analytics, AI attribution"},
    {"company": "Omio", "hq": "Germany", "notes": "Travel marketing, growth AI"},
    {"company": "N26", "hq": "Germany", "notes": "Fintech growth marketing"},
    {"company": "Flix", "hq": "Germany", "notes": "Brand marketing, sponsorship-heavy"},
    {"company": "DeepL", "hq": "Germany", "notes": "AI translation, B2B marketing"},
    {"company": "Aleph Alpha", "hq": "Germany", "notes": "Foundation models, enterprise AI"},
    {"company": "Cognigy", "hq": "Germany", "notes": "Conversational AI for customer experience"},
    {"company": "SUSE", "hq": "Germany", "notes": "Enterprise open source, event sponsorship"},
    {"company": "DATEV", "hq": "Germany", "notes": "Professional services marketing"},
    {"company": "Bechtle", "hq": "Germany", "notes": "IT reseller, partner marketing"},
    {"company": "Trivago", "hq": "Germany", "notes": "Performance marketing, AI bidding"},
    {"company": "About You", "hq": "Germany", "notes": "Fashion e-commerce, AI recommendations"},
    {"company": "Scout24", "hq": "Germany", "notes": "Marketplace marketing automation"},
    {"company": "Brainlab", "hq": "Germany", "notes": "Health tech, conference sponsorship"},
    {"company": "Infineon", "hq": "Germany", "notes": "Semiconductor, B2B event marketing"},
    {"company": "Rheinmetall", "hq": "Germany", "notes": "Corporate brand, selective sponsorship"},
    {"company": "Lufthansa", "hq": "Germany", "notes": "Aviation marketing, loyalty AI"},
    {"company": "Deutsche Telekom", "hq": "Germany", "notes": "T-Systems AI, enterprise marketing"},
    {"company": "BMW", "hq": "Germany", "notes": "Premium brand, motorsport sponsorship"},
]

CLUSTER_SEEDS: dict[str, list[dict[str, str]]] = {
    "ai_marketing_germany": SEED_COMPANIES,
    "sustainability_events_germany": [
        {"company": "Siemens", "hq": "Germany", "notes": "Sustainability program, ESG reporting, event sponsorship"},
        {"company": "BMW", "hq": "Germany", "notes": "Electrification brand, green motorsport partnerships"},
        {"company": "RWE", "hq": "Germany", "notes": "Renewable energy, corporate sustainability events"},
        {"company": "E.ON", "hq": "Germany", "notes": "Energy transition marketing, ESG conferences"},
        {"company": "Bosch", "hq": "Germany", "notes": "Climate tech, industry sustainability fairs"},
        {"company": "Volkswagen", "hq": "Germany", "notes": "EV transition, sponsorship of green mobility events"},
        {"company": "SAP", "hq": "Germany", "notes": "Sustainability cloud, enterprise ESG analytics"},
        {"company": "Infineon", "hq": "Germany", "notes": "Green semiconductor narrative, B2B events"},
        {"company": "EnBW", "hq": "Germany", "notes": "Renewables brand marketing"},
        {"company": "Flix", "hq": "Germany", "notes": "Low-carbon travel brand, partnership marketing"},
        {"company": "Lufthansa", "hq": "Germany", "notes": "SAF initiatives, sustainability communications"},
        {"company": "Deutsche Bahn", "hq": "Germany", "notes": "Green mobility, public sustainability campaigns"},
    ],
    "fintech_growth_dach": [
        {"company": "N26", "hq": "DACH", "notes": "Fintech growth marketing, AI personalization"},
        {"company": "Trade Republic", "hq": "Germany", "notes": "Neobroker, performance growth campaigns"},
        {"company": "Klarna", "hq": "DACH", "notes": "BNPL, growth and brand marketing"},
        {"company": "Commerzbank", "hq": "Germany", "notes": "Digital banking, CRM modernization"},
        {"company": "Deutsche Bank", "hq": "Germany", "notes": "Corporate banking marketing"},
        {"company": "SumUp", "hq": "Germany", "notes": "SME payments, growth marketing"},
        {"company": "Mambu", "hq": "DACH", "notes": "Banking SaaS, B2B marketing"},
        {"company": "Solarisbank", "hq": "Germany", "notes": "Banking-as-a-service, partner marketing"},
        {"company": "Scalable Capital", "hq": "Germany", "notes": "Wealth fintech, growth AI"},
        {"company": "PayPal", "hq": "DACH", "notes": "Payments marketing, enterprise partnerships"},
    ],
    "healthtech_conferences": [
        {"company": "Brainlab", "hq": "Germany", "notes": "Med tech, conference sponsorship, digital surgery"},
        {"company": "Siemens Healthineers", "hq": "Germany", "notes": "Imaging AI, med congress marketing"},
        {"company": "Fresenius", "hq": "Germany", "notes": "Healthcare services, professional events"},
        {"company": "Bayer", "hq": "Germany", "notes": "Pharma marketing, congress presence"},
        {"company": "BioNTech", "hq": "Germany", "notes": "Life sciences brand, global health events"},
        {"company": "Ada Health", "hq": "Germany", "notes": "Digital health AI, clinician marketing"},
        {"company": "Doctolib", "hq": "DACH", "notes": "Health platform, provider growth marketing"},
        {"company": "Medtronic", "hq": "DACH", "notes": "Devices, medtech conference strategy"},
        {"company": "Philips Healthcare", "hq": "DACH", "notes": "Health tech, hospital event marketing"},
        {"company": "Roche Diagnostics", "hq": "DACH", "notes": "Diagnostics, professional congresses"},
    ],
    "manufacturing_industry_4": [
        {"company": "Siemens", "hq": "Germany", "notes": "Industry 4.0, industrial AI, trade fair marketing"},
        {"company": "Bosch", "hq": "Germany", "notes": "IoT manufacturing, Hannover Messe presence"},
        {"company": "BMW", "hq": "Germany", "notes": "Smart factory, automotive event marketing"},
        {"company": "Mercedes-Benz", "hq": "Germany", "notes": "Industrial innovation brand, sponsorship"},
        {"company": "Volkswagen", "hq": "Germany", "notes": "Production AI, automotive congresses"},
        {"company": "KUKA", "hq": "Germany", "notes": "Robotics, manufacturing automation marketing"},
        {"company": "Trumpf", "hq": "Germany", "notes": "Laser / Industry 4.0, B2B event marketing"},
        {"company": "Infineon", "hq": "Germany", "notes": "Industrial semiconductors, IoT fairs"},
        {"company": "Rheinmetall", "hq": "Germany", "notes": "Industrial systems, selective B2B events"},
        {"company": "Festo", "hq": "Germany", "notes": "Automation, industrial training events"},
    ],
}


def discover_with_llm(cluster: dict[str, Any], target_count: int) -> tuple[list[dict[str, Any]], str]:
    """Use OpenAI to expand discovery beyond seed list."""
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    prompt = f"""You are a B2B lead research assistant for IBM Client Innovation Center Germany.

Cluster: {cluster.get('name')}
Query: {cluster.get('query')}
Geo focus: {cluster.get('geo')}
Keywords: {', '.join(cluster.get('keywords', []))}

Return a JSON array of exactly {target_count} real companies (no fictitious names).
Each object: {{"company": str, "hq": str, "notes": str, "evidence": str}}
Focus on companies with strong AI + marketing/sponsorship presence in Germany.
evidence = one sentence citing public positioning (product page, press, or known program)."""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)
    companies = data if isinstance(data, list) else data.get("companies", data.get("results", []))
    return companies[:target_count], "gpt-4o-mini"


def discover(cluster: dict[str, Any]) -> tuple[list[dict[str, Any]], str, str]:
    """
    Discover companies for a cluster.
    Returns: (companies, source, model_label)
    """
    target = int(cluster.get("target_count", 30))
    api_key = os.environ.get("OPENAI_API_KEY")

    if api_key:
        try:
            companies, model = discover_with_llm(cluster, target)
            return companies, "llm", model
        except Exception:
            pass  # fall through to seed

    cid = cluster.get("id", "ai_marketing_germany")
    pool = CLUSTER_SEEDS.get(cid, SEED_COMPANIES)
    companies = pool[:target]
    return companies, "seed_evidence", f"curated-seed-{cid}"
