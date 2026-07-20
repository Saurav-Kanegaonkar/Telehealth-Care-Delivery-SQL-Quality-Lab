# Project Discovery Brief

## JD Pain Point

OpenLoop needs a SQL-heavy Data Analyst II who can gather and clean multi-source data, protect data integrity, identify trends and anomalies, build stakeholder-ready reporting, and proactively surface gaps for finance, operations, and customer success teams.

## Stakeholder Workflow

- Operations reviews appointment completion, no-show/drop pressure, time-to-care, provider utilization, and visit-quality guardrails.
- Finance reviews payer capture, denied or underpaid claims, and payment leakage.
- Customer success reviews partner health, support friction, and account-risk signals.
- Data/BI reviews source checks before weekly KPI reporting is trusted.

## Decision Being Supported

The project supports a weekly operating review: which partner accounts, provider capacity pockets, data-quality issues, and payment-capture exceptions should be investigated before the KPI package is treated as reliable.

## Data-Generating Process

The source data is synthetic and privacy-safe. It simulates partner/account metadata, provider roster capacity, appointment events, encounter documentation, billing claims, support cases, and data-quality logs. The generator introduces realistic source issues such as duplicate appointment keys, missing provider assignments, incomplete encounter documentation, missing claims after completed visits, and payer-payment capture exceptions.

## Public Or Synthetic Data Choice

Synthetic data is the strongest option here because real telehealth appointment, encounter, billing, and support datasets are not publicly available in a privacy-safe inspectable form. A generic public healthcare dataset would be less aligned to this JD because it would not demonstrate multi-source SQL checks across operations, finance, and customer success workflows.

## Alternatives Considered

- A web dashboard was rejected because the JD is more SQL, data cleaning, integrity, and BI process focused than front-end focused.
- A static written memo was rejected because it would not prove source modeling, reproducible checks, or generated outputs.
- A notebook-only analysis was rejected because SQL should be the visible core artifact for a SQL Developer-style data analyst role.

## Selected Artifact

The selected artifact is a Tier 2 SQL/BI quality lab. It is stronger than a visual-only dashboard because it shows the source tables, SQL checks, generated outputs, rendered evidence, and stakeholder recommendations in one inspectable repo.

## Assumptions

- The role values SQL fluency and stakeholder-facing BI judgment over app engineering.
- Telehealth operations reporting depends on appointment, encounter, provider, support, and billing sources.
- The most credible project should avoid real patient data and clearly label synthetic assumptions.
