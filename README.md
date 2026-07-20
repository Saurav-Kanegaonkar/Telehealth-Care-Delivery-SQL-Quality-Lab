# Telehealth Care Delivery SQL Quality Lab

## Motivation

Telehealth reporting can fail quietly when the appointment feed, encounter documentation, provider roster, support queue, and payment data disagree. For a white-label virtual care infrastructure team, those gaps are not only data hygiene problems: they affect patient access, provider capacity planning, customer success conversations, finance review, and stakeholder trust in weekly KPIs.

This project treats that problem as a SQL-first quality lab for care delivery data. The goal is to show how an analyst can move from raw source-style tables to trusted KPI checks, exception queues, and specific operating recommendations.

## What This Project Is

This is a reproducible analytics workbench for a telehealth data analyst workflow. It creates synthetic source tables, loads them into SQLite, executes SQL checks, exports review-ready CSVs, and renders evidence images for stakeholders who need to understand what changed and what needs attention.

The lab focuses on:

- Care-funnel throughput and appointment completion.
- No-show and virtual visit drop pressure.
- Time-to-care and partner SLA breaches.
- Provider utilization with visit-quality guardrails.
- Data completeness, duplicate keys, and anomaly resolution.
- Customer health signals for partner/account review.
- Revenue-cycle leakage through denied, pending, and underpaid claims.

## Why This Problem Matters

Operations needs to know whether patients are getting to completed visits. Customer success needs to know which partner accounts are at risk before the account review. Finance needs to know where payment capture or payer mapping is leaking. Leadership needs KPIs that are clean enough to guide process improvement, not charts built on unresolved source problems.

The useful work is not only building a report. It is proving that the report is reliable enough to act on.

## Data Or Evidence Used

The dataset is synthetic because partner-level telehealth appointment, encounter, provider, support, and claim data is not publicly available in a privacy-safe inspectable form. The schema is designed around a telehealth infrastructure business where finance, operations, and customer success share reporting dependencies.

The generated source data contains 46,468 rows across seven CSV tables:

- `data/partners.csv`
- `data/providers.csv`
- `data/appointments.csv`
- `data/encounters.csv`
- `data/billing_claims.csv`
- `data/support_cases.csv`
- `data/data_quality_log.csv`

The build also produces six SQL outputs and a SQLite database under `analysis/outputs/`.

## How The Project Works

1. `scripts/build_telehealth_quality_lab.py` generates source-style synthetic data from a deterministic seed.
2. The script loads every source table into `analysis/outputs/telehealth_quality_lab.sqlite`.
3. `analysis/sql_checks.sql` runs recurring KPI and data-quality checks.
4. Output tables are saved to `analysis/outputs/`.
5. Evidence images are rendered to `docs/images/`.
6. `analysis/executive_findings.md` summarizes the findings, recommendations, and non-claims.

## Outputs Or Views

### Care Funnel Throughput And Access Pressure

![Care funnel throughput and access pressure](docs/images/care_funnel_throughput.png)

This view compares booked visits, completed visits, no-show/drop rate, and SLA breach rate over weekly reporting periods. It supports an operations question: whether demand, completion, and access pressure are moving together or splitting apart.

### Provider Capacity Review

![Provider utilization with quality overlay](docs/images/provider_capacity_review.png)

This view ranks high-utilization providers and overlays visit quality. It supports a capacity planning question: which providers look busy but need a quality/documentation check before more volume is routed to them.

### Data Quality Exception Heatmap

![Open data quality exceptions by source and issue](docs/images/data_quality_exception_heatmap.png)

This heatmap shows open exceptions by source table and issue type. It supports a data integrity question: which upstream checks should block or flag stakeholder reporting before dashboards are refreshed.

### Partner Health Risk Queue

![Partner health risk queue](docs/images/partner_health_risk_queue.png)

This rendered table ranks partner accounts by completion, no-show/drop, payer capture, open data-quality issues, and a combined risk score. It supports a customer success workflow: which partner reviews need a proactive data-backed conversation.

## What The Analysis Says

The latest modeled week contains 608 booked appointments with an 81.2% appointment completion rate, 13.2% no-show/drop rate, 80.6% successful encounter quality rate, and 81.3% payer-payment capture rate.

Evergreen Behavioral Care is the highest-risk partner in the review queue with a 48.4 risk score, 69.6% completion rate, 21.6% no-show/drop rate, 80.2% payer capture rate, and 30 open data-quality issues in the review window.

The largest open data-quality cluster is incomplete encounter documentation, with 270 open issues in the encounter feed. The largest revenue-cycle review exposure appears for Verity Women's Wellness commercial claims, with $12,104 in estimated denied, pending, or underpaid claim leakage.

## Recommendations

1. Review the top 10 partner health queue weekly with customer success because the risk score combines completion, no-show/drop pressure, wait-time SLA breaches, support friction, unresolved data-quality issues, and payer capture.
2. Add SQL gate checks before stakeholder reporting: duplicate appointment keys, missing provider assignments, incomplete encounter documentation, missing claims after completed visits, and payer-payment capture exceptions.
3. Give operations a provider capacity exception table rather than only an aggregate view, because high utilization is acceptable only when visit-quality and documentation completeness stay healthy.
4. Route finance review toward denied, pending, and underpaid claim clusters by partner and payer type, then measure improvement through payer capture rate and estimated leakage reduction.
5. Track whether fixes reduce repeat data-quality issues, support escalations, SLA breaches, and report rework over the next four weekly reporting cycles.

## Repository Structure

```text
.
├── README.md
├── STATUS.md
├── data/
├── data_dictionary.md
├── analysis/
│   ├── analysis_plan.md
│   ├── executive_findings.md
│   ├── outputs/
│   └── sql_checks.sql
├── docs/images/
├── requirements.txt
└── scripts/
    └── build_telehealth_quality_lab.py
```

## How To Run Or Inspect

Install dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Regenerate source data, SQL outputs, SQLite database, findings, and evidence images:

```bash
.venv/bin/python scripts/build_telehealth_quality_lab.py
```

Inspect the main outputs:

```bash
open analysis/executive_findings.md
open analysis/outputs/partner_health_risk_queue.csv
open analysis/outputs/revenue_leakage_review.csv
open docs/images/care_funnel_throughput.png
```

## Caveats And Limitations

The dataset is synthetic and intentionally seeded with realistic discrepancies. It does not represent OpenLoop operations, patients, partners, providers, payers, or revenue. The purpose is to demonstrate source modeling, SQL checks, KPI development, anomaly detection, and evidence-backed recommendations for a telehealth data analyst workflow.
