# IBM Lead Generation Project

AI-powered lead intelligence and company prioritization pipeline for IBM Client Innovation Center Germany.

## Overview

This project builds a structured and explainable lead generation engine designed to support marketing and business development teams in identifying high-potential companies for partnerships, sponsorships, and outreach initiatives.

The system combines company discovery, AI-assisted signal analysis, lead scoring, and human feedback into a repeatable and traceable pipeline.

---

## Core Features

### Company Discovery
Generate company candidates from industry topics, events, and predefined lead clusters.

### Signal Extraction
Analyze companies using multiple business signals, including:

- Geographic relevance
- AI and digital presence
- Marketing activity
- Sponsorship potential
- Industry alignment

### Explainable Lead Scoring
Each company receives:

- A numerical relevance score
- AI-generated reasoning explaining why the company qualifies

### Traceable Pipeline
Every execution stores structured artifacts and metadata for reproducibility and auditing.

### Human-in-the-Loop Review
Marketing teams can review, prioritize, and override recommendations to improve future iterations.

### Dashboard Interface
FastAPI-based web dashboard for:

- Running lead generation pipelines
- Reviewing scored companies
- Exporting CSV results
- Managing feedback and shortlisted leads

---

## Technology Stack

- Python
- FastAPI
- Pandas
- OpenAI API (optional)
- HTML / CSS / JavaScript

---

## Quick Start

```bash
cd ~/Projects/lead-intel

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
