# Analysis Plan

## Objective

Build a SQL-first quality lab that turns multi-source telehealth operating data into trusted KPI checks, exception queues, and recommendations for operations, finance, and customer success stakeholders.

## Stakeholder Questions

1. Operations: Are booked appointments becoming completed and successful virtual encounters?
2. Operations: Which providers are near capacity, and does quality stay healthy at high utilization?
3. Customer success: Which partner accounts show early risk through completion gaps, wait-time pressure, support friction, or unresolved data issues?
4. Finance: Where are denied, pending, or underpaid claims creating payment capture leakage?
5. Data/BI: Which source checks should block or qualify weekly stakeholder reporting?

## Source Tables

- `partners`: account metadata, CSM owner, SLA, target volume, expected payer capture.
- `providers`: provider specialty, region, credential status, scheduled capacity.
- `appointments`: booked visits, statuses, wait time, source system, and appointment keys.
- `encounters`: visit quality, documentation, diagnosis-code presence, and survey score.
- `billing_claims`: payer type, allowed amount, payment amount, claim status, and denial reason.
- `support_cases`: partner support escalations and resolution time.
- `data_quality_log`: source issue type, severity, resolution status, and detected week.

## SQL Check Coverage

The SQL file exports six outputs:

- `headline_metrics.csv`: latest-week KPI strip.
- `weekly_care_funnel_summary.csv`: care-funnel trend checks.
- `partner_health_risk_queue.csv`: customer success and operations review queue.
- `provider_capacity_summary.csv`: utilization and quality guardrail table.
- `data_quality_exception_register.csv`: unresolved source issue register.
- `revenue_leakage_review.csv`: payer-payment capture review table.

## EDA And QA Coverage

- Volume and completion trends by week.
- No-show/drop pressure and SLA breach rate.
- Provider utilization outliers and visit-quality guardrails.
- Duplicate appointment keys and missing provider assignments.
- Incomplete encounter documentation and missing diagnosis-code flags.
- Missing claim checks after completed visits.
- Denied, pending, and underpaid claim exposure by partner and payer type.
- Partner/account risk ranking for proactive review.

## Evidence Artifacts

- Care-funnel throughput and access pressure line chart.
- Provider capacity review chart with utilization and visit quality.
- Data-quality exception heatmap.
- Partner health risk queue rendered table.

## Decision Standard

The analysis should not stop at reporting metrics. It should identify which checks deserve operational review, what tradeoff matters, and how improvement would be measured after action.
