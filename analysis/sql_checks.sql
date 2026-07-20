-- SQLite-compatible recurring checks for the Telehealth Care Delivery SQL Quality Lab.
-- Each "-- check:" block is executed by scripts/build_telehealth_quality_lab.py.

-- check: headline_metrics
WITH latest AS (
  SELECT MAX(scheduled_week) AS week_start FROM appointments
),
latest_appointments AS (
  SELECT a.*, p.contracted_sla_hours
  FROM appointments a
  JOIN partners p ON p.partner_id = a.partner_id
  JOIN latest l ON l.week_start = a.scheduled_week
),
latest_encounters AS (
  SELECT e.*
  FROM encounters e
  JOIN latest_appointments a ON a.appointment_id = e.appointment_id
),
latest_claims AS (
  SELECT b.*
  FROM billing_claims b
  JOIN latest_appointments a ON a.appointment_id = b.appointment_id
)
SELECT
  (SELECT week_start FROM latest) AS scheduled_week,
  COUNT(*) AS booked_visits,
  SUM(CASE WHEN appointment_status = 'completed' THEN 1 ELSE 0 END) AS completed_visits,
  ROUND(1.0 * SUM(CASE WHEN appointment_status = 'completed' THEN 1 ELSE 0 END) / COUNT(*), 4) AS completion_rate,
  ROUND(1.0 * SUM(CASE WHEN appointment_status IN ('no_show', 'technical_drop') THEN 1 ELSE 0 END) / COUNT(*), 4) AS no_show_drop_rate,
  ROUND(AVG(wait_hours), 2) AS avg_wait_hours,
  ROUND((SELECT AVG(wait_hours)
         FROM latest_appointments
         WHERE wait_hours BETWEEN 0 AND 240), 2) AS median_wait_hours,
  ROUND(1.0 * SUM(CASE WHEN wait_hours > contracted_sla_hours THEN 1 ELSE 0 END) / COUNT(*), 4) AS sla_breach_rate,
  ROUND((SELECT 1.0 * SUM(CASE WHEN visit_quality_status = 'successful' THEN 1 ELSE 0 END) / COUNT(*)
         FROM latest_encounters), 4) AS visit_quality_rate,
  ROUND((SELECT 1.0 * SUM(CASE WHEN documentation_complete = 1 AND diagnosis_code_present = 1 THEN 1 ELSE 0 END) / COUNT(*)
         FROM latest_encounters), 4) AS documentation_clean_rate,
  ROUND((SELECT SUM(payment_amount) / NULLIF(SUM(allowed_amount), 0)
         FROM latest_claims), 4) AS payer_capture_rate
FROM latest_appointments;

-- check: weekly_care_funnel_summary
SELECT
  a.scheduled_week,
  COUNT(*) AS booked_visits,
  SUM(CASE WHEN a.appointment_status = 'completed' THEN 1 ELSE 0 END) AS completed_visits,
  ROUND(1.0 * SUM(CASE WHEN a.appointment_status = 'completed' THEN 1 ELSE 0 END) / COUNT(*), 4) AS completion_rate,
  ROUND(1.0 * SUM(CASE WHEN a.appointment_status IN ('no_show', 'technical_drop') THEN 1 ELSE 0 END) / COUNT(*), 4) AS no_show_drop_rate,
  ROUND(AVG(a.wait_hours), 2) AS avg_wait_hours,
  ROUND(1.0 * SUM(CASE WHEN a.wait_hours > p.contracted_sla_hours THEN 1 ELSE 0 END) / COUNT(*), 4) AS sla_breach_rate,
  COUNT(DISTINCT a.partner_id) AS active_partners
FROM appointments a
JOIN partners p ON p.partner_id = a.partner_id
GROUP BY a.scheduled_week
ORDER BY a.scheduled_week;

-- check: partner_health_risk_queue
WITH latest AS (
  SELECT MAX(scheduled_week) AS latest_week FROM appointments
),
windowed_appointments AS (
  SELECT a.*, p.partner_name, p.segment, p.csm_owner, p.contracted_sla_hours, p.expected_payer_capture_rate
  FROM appointments a
  JOIN partners p ON p.partner_id = a.partner_id
  JOIN latest l
  WHERE DATE(a.scheduled_week) >= DATE(l.latest_week, '-49 days')
),
visit_metrics AS (
  SELECT
    partner_id,
    partner_name,
    segment,
    csm_owner,
    COUNT(*) AS booked_visits,
    SUM(CASE WHEN appointment_status = 'completed' THEN 1 ELSE 0 END) AS completed_visits,
    ROUND(1.0 * SUM(CASE WHEN appointment_status = 'completed' THEN 1 ELSE 0 END) / COUNT(*), 4) AS completion_rate,
    ROUND(1.0 * SUM(CASE WHEN appointment_status IN ('no_show', 'technical_drop') THEN 1 ELSE 0 END) / COUNT(*), 4) AS no_show_drop_rate,
    ROUND(1.0 * SUM(CASE WHEN wait_hours > contracted_sla_hours THEN 1 ELSE 0 END) / COUNT(*), 4) AS sla_breach_rate
  FROM windowed_appointments
  GROUP BY partner_id, partner_name, segment, csm_owner
),
encounter_metrics AS (
  SELECT
    e.partner_id,
    ROUND(1.0 * SUM(CASE WHEN e.visit_quality_status = 'successful' THEN 1 ELSE 0 END) / COUNT(*), 4) AS visit_quality_rate
  FROM encounters e
  JOIN windowed_appointments a ON a.appointment_id = e.appointment_id
  GROUP BY e.partner_id
),
claim_metrics AS (
  SELECT
    b.partner_id,
    ROUND(SUM(b.payment_amount) / NULLIF(SUM(b.allowed_amount), 0), 4) AS payer_capture_rate,
    ROUND(SUM(CASE WHEN b.claim_status IN ('denied', 'pending', 'underpaid')
                   THEN b.allowed_amount - b.payment_amount ELSE 0 END), 2) AS estimated_leakage_amount
  FROM billing_claims b
  JOIN windowed_appointments a ON a.appointment_id = b.appointment_id
  GROUP BY b.partner_id
),
dq_metrics AS (
  SELECT partner_id, COUNT(*) AS open_dq_issues
  FROM data_quality_log
  WHERE resolved_flag = 0
  GROUP BY partner_id
),
support_metrics AS (
  SELECT partner_id, COUNT(*) AS support_cases
  FROM support_cases s
  JOIN latest l
  WHERE DATE(s.opened_week) >= DATE(l.latest_week, '-49 days')
  GROUP BY partner_id
)
SELECT
  v.partner_id,
  v.partner_name,
  v.segment,
  v.csm_owner,
  v.booked_visits,
  v.completed_visits,
  v.completion_rate,
  v.no_show_drop_rate,
  COALESCE(e.visit_quality_rate, 0) AS visit_quality_rate,
  v.sla_breach_rate,
  COALESCE(c.payer_capture_rate, 0) AS payer_capture_rate,
  COALESCE(c.estimated_leakage_amount, 0) AS estimated_leakage_amount,
  COALESCE(d.open_dq_issues, 0) AS open_dq_issues,
  COALESCE(s.support_cases, 0) AS support_cases,
  ROUND(
    (1 - v.completion_rate) * 28
    + v.no_show_drop_rate * 22
    + v.sla_breach_rate * 18
    + (1 - COALESCE(e.visit_quality_rate, 0)) * 18
    + (1 - COALESCE(c.payer_capture_rate, 0)) * 14
    + MIN(COALESCE(d.open_dq_issues, 0), 18) * 0.85
    + MIN(COALESCE(s.support_cases, 0), 12) * 0.55
  , 2) AS risk_score
FROM visit_metrics v
LEFT JOIN encounter_metrics e ON e.partner_id = v.partner_id
LEFT JOIN claim_metrics c ON c.partner_id = v.partner_id
LEFT JOIN dq_metrics d ON d.partner_id = v.partner_id
LEFT JOIN support_metrics s ON s.partner_id = v.partner_id
ORDER BY risk_score DESC, open_dq_issues DESC, estimated_leakage_amount DESC;

-- check: provider_capacity_summary
WITH latest AS (
  SELECT MAX(scheduled_week) AS latest_week FROM appointments
),
provider_window AS (
  SELECT
    a.provider_id,
    a.specialty,
    COUNT(DISTINCT a.scheduled_week) AS active_weeks,
    COUNT(*) AS assigned_appointments,
    SUM(CASE WHEN a.appointment_status = 'completed' THEN 1 ELSE 0 END) AS completed_visits,
    SUM(CASE WHEN a.appointment_status = 'completed' THEN a.scheduled_duration_minutes ELSE 0 END) AS completed_minutes,
    ROUND(AVG(a.wait_hours), 2) AS avg_wait_hours
  FROM appointments a
  JOIN latest l
  WHERE a.provider_id <> ''
    AND DATE(a.scheduled_week) >= DATE(l.latest_week, '-49 days')
  GROUP BY a.provider_id, a.specialty
),
quality AS (
  SELECT
    provider_id,
    ROUND(1.0 * SUM(CASE WHEN visit_quality_status = 'successful' THEN 1 ELSE 0 END) / COUNT(*), 4) AS visit_quality_rate,
    ROUND(1.0 * SUM(CASE WHEN documentation_complete = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS documentation_complete_rate
  FROM encounters
  GROUP BY provider_id
)
SELECT
  p.provider_id,
  p.specialty,
  pr.region,
  pr.capacity_segment,
  p.assigned_appointments,
  p.completed_visits,
  ROUND(1.0 * p.completed_minutes / NULLIF(pr.scheduled_hours_weekly * 60 * p.active_weeks, 0), 4) AS utilization_rate,
  p.avg_wait_hours,
  COALESCE(q.visit_quality_rate, 0) AS visit_quality_rate,
  COALESCE(q.documentation_complete_rate, 0) AS documentation_complete_rate
FROM provider_window p
JOIN providers pr ON pr.provider_id = p.provider_id
LEFT JOIN quality q ON q.provider_id = p.provider_id
ORDER BY utilization_rate DESC, assigned_appointments DESC;

-- check: data_quality_exception_register
SELECT
  source_table,
  issue_type,
  severity,
  COUNT(*) AS total_issues,
  SUM(CASE WHEN resolved_flag = 0 THEN 1 ELSE 0 END) AS open_issues,
  ROUND(AVG(CASE
    WHEN resolved_flag = 1 AND resolved_at <> ''
    THEN (JULIANDAY(resolved_at) - JULIANDAY(detected_at)) * 24
    ELSE NULL
  END), 1) AS avg_hours_to_resolve
FROM data_quality_log
GROUP BY source_table, issue_type, severity
ORDER BY open_issues DESC, total_issues DESC;

-- check: revenue_leakage_review
WITH claim_partner AS (
  SELECT
    b.partner_id,
    p.partner_name,
    b.payer_type,
    COUNT(*) AS claims,
    SUM(CASE WHEN b.claim_status = 'paid' THEN 1 ELSE 0 END) AS paid_claims,
    SUM(CASE WHEN b.claim_status = 'denied' THEN 1 ELSE 0 END) AS denied_claims,
    SUM(CASE WHEN b.claim_status = 'pending' THEN 1 ELSE 0 END) AS pending_claims,
    SUM(CASE WHEN b.claim_status = 'underpaid' THEN 1 ELSE 0 END) AS underpaid_claims,
    ROUND(SUM(b.allowed_amount), 2) AS allowed_amount,
    ROUND(SUM(b.payment_amount), 2) AS payment_amount,
    ROUND(SUM(CASE WHEN b.claim_status IN ('denied', 'pending', 'underpaid')
                   THEN b.allowed_amount - b.payment_amount ELSE 0 END), 2) AS estimated_leakage_amount
  FROM billing_claims b
  JOIN partners p ON p.partner_id = b.partner_id
  GROUP BY b.partner_id, p.partner_name, b.payer_type
)
SELECT
  partner_id,
  partner_name,
  payer_type,
  claims,
  paid_claims,
  denied_claims,
  pending_claims,
  underpaid_claims,
  allowed_amount,
  payment_amount,
  ROUND(payment_amount / NULLIF(allowed_amount, 0), 4) AS payer_capture_rate,
  estimated_leakage_amount
FROM claim_partner
ORDER BY estimated_leakage_amount DESC, denied_claims DESC;
