# Executive Findings

## Summary

This lab models a multi-source telehealth reporting environment where operations, finance, and customer success need a trusted weekly KPI layer before making decisions about patient access, provider capacity, account health, and payment capture.

The latest modeled week contains 608 booked appointments with a 81.2% appointment completion rate, 13.2% no-show/drop rate, 80.6% successful encounter quality rate, and 81.3% payer-payment capture rate.

## What The Checks Found

- Access pressure is visible in the latest week: median time-to-care is 30.8 hours and 34.5% of appointments exceed the partner SLA.
- The top partner risk queue entry is Evergreen Behavioral Care with a risk score of 48.4, 30 open data-quality issues, and 2 support cases in the review window.
- Data quality risk is concentrated in incomplete_visit_documentation on the encounter_feed source, with 270 open issues.
- Revenue-cycle leakage is largest for Verity Women's Wellness, where denied, pending, and underpaid claims create $12,104 in estimated review exposure.

## Recommendations

1. Review the top 10 partner health queue weekly with customer success because the risk score combines care-funnel completion, no-show/drop pressure, wait-time SLA breaches, support friction, unresolved data-quality issues, and payer capture.
2. Add SQL gate checks before stakeholder reporting: duplicate appointment keys, missing provider assignments, incomplete encounter documentation, missing claims after completed visits, and payer-payment capture exceptions.
3. Give operations a provider capacity exception table rather than only an aggregate dashboard, because high utilization is acceptable only when visit-quality rate and documentation completeness stay healthy.
4. Route finance review toward denied, pending, and underpaid claim clusters by partner and payer type, then measure improvement through payer capture rate and estimated leakage reduction.
5. Track whether fixes reduce repeat data-quality issues, support escalations, SLA breaches, and report rework over the next four weekly reporting cycles.

## Non-Claims

The data is synthetic and does not represent OpenLoop operations, patients, partners, providers, payers, or revenue. The purpose is to demonstrate how a SQL-heavy analyst can structure a reproducible data-quality and KPI workbench for a telehealth infrastructure business.
