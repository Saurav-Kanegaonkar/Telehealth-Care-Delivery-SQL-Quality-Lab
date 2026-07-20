#!/usr/bin/env python3
"""Build the Telehealth Care Delivery SQL Quality Lab artifacts.

The script creates deterministic synthetic source tables, loads them into
SQLite, executes the SQL checks in analysis/sql_checks.sql, and renders evidence
images for the README.
"""

from __future__ import annotations

import math
import random
import re
import sqlite3
import hashlib
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "analysis" / "outputs"
IMAGE_DIR = ROOT / "docs" / "images"
SQL_PATH = ROOT / "analysis" / "sql_checks.sql"
SQLITE_PATH = OUTPUT_DIR / "telehealth_quality_lab.sqlite"

SEED = 42627


def ensure_dirs() -> None:
    for folder in (DATA_DIR, OUTPUT_DIR, IMAGE_DIR):
        folder.mkdir(parents=True, exist_ok=True)


def choose_weighted(values: list[str], weights: list[float]) -> str:
    return random.choices(values, weights=weights, k=1)[0]


def generate_sources() -> dict[str, pd.DataFrame]:
    random.seed(SEED)
    np.random.seed(SEED)

    partner_names = [
        "BrightPath Virtual Primary Care",
        "Northstar Employer Health",
        "Mosaic Women's Health",
        "Evergreen Behavioral Care",
        "Summit Weight Wellness",
        "Blue Ridge Retail Clinic",
        "Kindred Pediatrics Online",
        "Cedar Specialty Network",
        "Prairie Direct Care",
        "Harbor Urgent Telemed",
        "Meridian Chronic Care",
        "Atlas Pharmacy Care",
        "Aster Dermatology Online",
        "Verity Women's Wellness",
        "Copperfield Employer Clinic",
        "Oakline Behavioral Health",
        "Nova Specialty Partners",
        "Luma Consumer Health",
    ]
    segments = ["Employer", "Retail Clinic", "Specialty Group", "Consumer Brand"]
    csm_owners = ["Avery", "Blair", "Casey", "Devon", "Emery", "Finley"]
    specialties = [
        "Primary Care",
        "Urgent Care",
        "Behavioral Health",
        "Dermatology",
        "Weight Management",
        "Pediatrics",
        "Women's Health",
    ]
    regions = ["Northeast", "Southeast", "Midwest", "Mountain", "West"]

    partners = []
    for idx, name in enumerate(partner_names, start=1):
        segment = segments[(idx + random.randint(0, 2)) % len(segments)]
        baseline = random.randint(90, 220)
        risk_bias = random.uniform(-0.06, 0.11)
        partners.append(
            {
                "partner_id": f"PTR-{idx:03d}",
                "partner_name": name,
                "segment": segment,
                "csm_owner": csm_owners[idx % len(csm_owners)],
                "launch_date": pd.Timestamp("2024-01-01")
                + pd.Timedelta(days=random.randint(0, 700)),
                "contracted_sla_hours": random.choice([24, 36, 48, 72]),
                "expected_payer_capture_rate": round(random.uniform(0.73, 0.88), 3),
                "monthly_target_visits": baseline,
                "risk_bias": round(risk_bias, 4),
                "primary_specialty": random.choice(specialties),
                "region": random.choice(regions),
            }
        )
    partners_df = pd.DataFrame(partners)

    providers = []
    for idx in range(1, 85):
        specialty = random.choice(specialties)
        scheduled_hours = random.choice([24, 28, 32, 36, 40])
        credential_status = choose_weighted(
            ["active", "pending_recredential", "restricted"], [0.86, 0.10, 0.04]
        )
        providers.append(
            {
                "provider_id": f"PRV-{idx:04d}",
                "specialty": specialty,
                "region": random.choice(regions),
                "credential_status": credential_status,
                "scheduled_hours_weekly": scheduled_hours,
                "active_flag": credential_status != "restricted",
                "capacity_segment": choose_weighted(
                    ["core", "surge", "limited"], [0.68, 0.21, 0.11]
                ),
            }
        )
    providers_df = pd.DataFrame(providers)

    weeks = pd.date_range("2026-01-05", "2026-07-13", freq="W-MON")
    provider_by_specialty = {
        specialty: providers_df[
            (providers_df["specialty"] == specialty) & (providers_df["active_flag"])
        ]["provider_id"].tolist()
        for specialty in specialties
    }

    appointments = []
    source_keys_seen: set[str] = set()
    source_keys_list: list[str] = []
    appointment_num = 1
    for week_idx, week in enumerate(weeks):
        seasonal = 1 + 0.05 * math.sin(week_idx / 2.2)
        for partner in partners:
            weekly_target = partner["monthly_target_visits"] / 4.35
            growth = 1 + (week_idx / max(1, len(weeks) - 1)) * random.uniform(-0.08, 0.12)
            expected = max(20, weekly_target * seasonal * growth)
            visits = np.random.poisson(expected)
            for _ in range(visits):
                specialty = (
                    partner["primary_specialty"]
                    if random.random() < 0.62
                    else random.choice(specialties)
                )
                provider_pool = provider_by_specialty.get(specialty) or providers_df[
                    providers_df["active_flag"]
                ]["provider_id"].tolist()
                provider_id = random.choice(provider_pool)
                day_offset = random.randint(0, 6)
                hour = random.choice([7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18])
                minute = random.choice([0, 15, 30, 45])
                scheduled = week + pd.Timedelta(days=day_offset, hours=hour, minutes=minute)
                base_wait = np.random.gamma(shape=2.1, scale=13.5)
                if specialty in {"Behavioral Health", "Dermatology"}:
                    base_wait *= 1.35
                if partner["segment"] == "Consumer Brand":
                    base_wait *= 1.18
                booked = scheduled - pd.Timedelta(hours=float(base_wait))
                wait_hours = max(1.2, (scheduled - booked).total_seconds() / 3600)
                partner_risk = partner["risk_bias"]
                no_show_prob = 0.055 + max(0, partner_risk) + min(0.035, wait_hours / 1200)
                tech_drop_prob = 0.018 + max(0, partner_risk / 4)
                cancel_prob = 0.05 + max(0, partner_risk / 2)
                draw = random.random()
                if draw < no_show_prob:
                    status = "no_show"
                elif draw < no_show_prob + tech_drop_prob:
                    status = "technical_drop"
                elif draw < no_show_prob + tech_drop_prob + cancel_prob:
                    status = "cancelled"
                else:
                    status = "completed"
                source_key = f"{partner['partner_id']}-{scheduled:%Y%m%d%H%M}-{random.randint(1, 14000)}"
                if random.random() < 0.006 and source_keys_seen:
                    source_key = random.choice(source_keys_list)
                if source_key not in source_keys_seen:
                    source_keys_seen.add(source_key)
                    source_keys_list.append(source_key)
                provider_value = provider_id if random.random() > 0.011 else ""
                appointments.append(
                    {
                        "appointment_id": f"APT-{appointment_num:06d}",
                        "source_appointment_key": source_key,
                        "partner_id": partner["partner_id"],
                        "provider_id": provider_value,
                        "specialty": specialty,
                        "scheduled_week": week.date().isoformat(),
                        "booked_at": booked.isoformat(),
                        "scheduled_start": scheduled.isoformat(),
                        "patient_age_band": choose_weighted(
                            ["18-25", "26-34", "35-44", "45-54", "55-64", "65+"],
                            [0.12, 0.22, 0.23, 0.19, 0.16, 0.08],
                        ),
                        "channel": choose_weighted(
                            ["partner_portal", "mobile", "call_center", "api_referral"],
                            [0.48, 0.22, 0.18, 0.12],
                        ),
                        "appointment_status": status,
                        "wait_hours": round(wait_hours, 2),
                        "scheduled_duration_minutes": random.choice([15, 20, 30, 45]),
                        "created_feed": choose_weighted(
                            ["partner_api", "zoho_export", "ehr_feed", "manual_backfill"],
                            [0.52, 0.18, 0.23, 0.07],
                        ),
                    }
                )
                appointment_num += 1
    appointments_df = pd.DataFrame(appointments)

    encounters = []
    for row in appointments_df.itertuples(index=False):
        if row.appointment_status not in {"completed", "technical_drop"}:
            continue
        start = pd.Timestamp(row.scheduled_start) + pd.Timedelta(
            minutes=random.randint(-3, 11)
        )
        duration = max(5, int(np.random.normal(row.scheduled_duration_minutes, 6)))
        quality_draw = random.random()
        if row.appointment_status == "technical_drop":
            quality = "patient_left_early"
            doc_complete = False
        elif quality_draw < 0.835:
            quality = "successful"
            doc_complete = random.random() > 0.025
        elif quality_draw < 0.90:
            quality = "follow_up_required"
            doc_complete = random.random() > 0.055
        elif quality_draw < 0.955:
            quality = "missing_clinical_note"
            doc_complete = False
        else:
            quality = "patient_left_early"
            doc_complete = random.random() > 0.20
        encounters.append(
            {
                "encounter_id": f"ENC-{len(encounters) + 1:06d}",
                "appointment_id": row.appointment_id,
                "partner_id": row.partner_id,
                "provider_id": row.provider_id,
                "encounter_start": start.isoformat(),
                "encounter_end": (start + pd.Timedelta(minutes=duration)).isoformat(),
                "visit_quality_status": quality,
                "documentation_complete": doc_complete,
                "diagnosis_code_present": doc_complete and random.random() > 0.035,
                "patient_survey_score": round(min(5, max(1, np.random.normal(4.2, 0.55))), 1)
                if quality in {"successful", "follow_up_required"}
                else "",
            }
        )
    encounters_df = pd.DataFrame(encounters)

    billing = []
    payer_types = ["Commercial", "Medicare", "Medicaid", "Self Pay", "Partner Contract"]
    for enc in encounters_df.itertuples(index=False):
        if enc.visit_quality_status == "patient_left_early" and random.random() < 0.55:
            continue
        payer = choose_weighted(payer_types, [0.52, 0.14, 0.10, 0.09, 0.15])
        charge = random.choice([95, 125, 150, 185, 220, 275])
        if payer == "Partner Contract":
            allowed = charge * random.uniform(0.84, 0.96)
        elif payer == "Self Pay":
            allowed = charge * random.uniform(0.55, 0.78)
        else:
            allowed = charge * random.uniform(0.62, 0.88)
        denial_prob = 0.035
        if not enc.documentation_complete:
            denial_prob += 0.16
        if not enc.diagnosis_code_present:
            denial_prob += 0.09
        claim_draw = random.random()
        if claim_draw < denial_prob:
            status = "denied"
            payment = 0
            reason = choose_weighted(
                ["missing_documentation", "eligibility", "coding", "payer_not_mapped"],
                [0.42, 0.25, 0.22, 0.11],
            )
        elif claim_draw < denial_prob + 0.075:
            status = "underpaid"
            payment = allowed * random.uniform(0.45, 0.78)
            reason = "contract_variance"
        elif claim_draw < denial_prob + 0.145:
            status = "pending"
            payment = 0
            reason = "awaiting_payer"
        else:
            status = "paid"
            payment = allowed * random.uniform(0.94, 1.02)
            reason = ""
        billing.append(
            {
                "claim_id": f"CLM-{len(billing) + 1:06d}",
                "appointment_id": enc.appointment_id,
                "partner_id": enc.partner_id,
                "payer_type": payer,
                "charge_amount": round(charge, 2),
                "allowed_amount": round(allowed, 2),
                "payment_amount": round(payment, 2),
                "claim_status": status,
                "denial_reason": reason,
                "payment_lag_days": int(max(0, np.random.gamma(2.0, 10.5))),
            }
        )
    billing_df = pd.DataFrame(billing)

    support_cases = []
    case_types = [
        "dashboard_metric_question",
        "capacity_complaint",
        "billing_or_payment_question",
        "data_export_issue",
        "patient_access_escalation",
    ]
    for week in weeks:
        for partner in partners:
            baseline_cases = max(0.2, partner["monthly_target_visits"] / 520)
            count = np.random.poisson(baseline_cases * (1 + max(0, partner["risk_bias"] * 4)))
            for _ in range(count):
                opened = week + pd.Timedelta(days=random.randint(0, 6), hours=random.randint(8, 18))
                case_type = choose_weighted(case_types, [0.25, 0.22, 0.20, 0.17, 0.16])
                priority = choose_weighted(["low", "medium", "high", "urgent"], [0.37, 0.42, 0.17, 0.04])
                resolution_hours = np.random.gamma(2.3, 16)
                support_cases.append(
                    {
                        "case_id": f"CAS-{len(support_cases) + 1:05d}",
                        "partner_id": partner["partner_id"],
                        "opened_week": week.date().isoformat(),
                        "opened_at": opened.isoformat(),
                        "case_type": case_type,
                        "priority": priority,
                        "resolution_hours": round(resolution_hours, 1),
                        "closed_flag": resolution_hours < 96 or priority in {"low", "medium"},
                    }
                )
    support_cases_df = pd.DataFrame(support_cases)

    dq_rows = []
    duplicate_keys = (
        appointments_df.groupby("source_appointment_key")
        .size()
        .reset_index(name="records")
        .query("records > 1")
    )
    for source_key in duplicate_keys["source_appointment_key"].head(140):
        rows = appointments_df[appointments_df["source_appointment_key"] == source_key]
        for row in rows.itertuples(index=False):
            dq_rows.append(
                dq_issue(
                    row.appointment_id,
                    row.partner_id,
                    row.scheduled_week,
                    "appointment_feed",
                    "duplicate_source_key",
                    "high",
                    random.random() > 0.28,
                )
            )
    for row in appointments_df[appointments_df["provider_id"] == ""].itertuples(index=False):
        dq_rows.append(
            dq_issue(
                row.appointment_id,
                row.partner_id,
                row.scheduled_week,
                "appointment_feed",
                "missing_provider_id",
                "high",
                random.random() > 0.33,
            )
        )
    for row in encounters_df[
        (encounters_df["documentation_complete"] == False)
        | (encounters_df["diagnosis_code_present"] == False)
    ].sample(frac=0.34, random_state=SEED).itertuples(index=False):
        dq_rows.append(
            dq_issue(
                row.encounter_id,
                row.partner_id,
                pd.Timestamp(row.encounter_start).date().isoformat(),
                "encounter_feed",
                "incomplete_visit_documentation",
                "medium",
                random.random() > 0.42,
            )
        )
    missing_claims = set(encounters_df["appointment_id"]) - set(billing_df["appointment_id"])
    for appt_id in list(missing_claims)[:260]:
        row = appointments_df[appointments_df["appointment_id"] == appt_id].iloc[0]
        dq_rows.append(
            dq_issue(
                appt_id,
                row["partner_id"],
                row["scheduled_week"],
                "billing_feed",
                "missing_claim_after_completed_visit",
                "critical",
                random.random() > 0.51,
            )
        )
    for row in billing_df[
        billing_df["claim_status"].isin(["denied", "underpaid"])
    ].sample(frac=0.22, random_state=SEED).itertuples(index=False):
        dq_rows.append(
            dq_issue(
                row.claim_id,
                row.partner_id,
                appointments_df.loc[
                    appointments_df["appointment_id"] == row.appointment_id,
                    "scheduled_week",
                ].iloc[0],
                "billing_feed",
                "payer_payment_capture_exception",
                "medium" if row.claim_status == "underpaid" else "high",
                random.random() > 0.38,
            )
        )
    data_quality_df = pd.DataFrame(dq_rows)

    return {
        "partners": partners_df.drop(columns=["risk_bias"]),
        "providers": providers_df,
        "appointments": appointments_df,
        "encounters": encounters_df,
        "billing_claims": billing_df,
        "support_cases": support_cases_df,
        "data_quality_log": data_quality_df,
    }


def dq_issue(
    record_id: str,
    partner_id: str,
    detected_week: str,
    source_table: str,
    issue_type: str,
    severity: str,
    resolved: bool,
) -> dict[str, object]:
    detected = pd.Timestamp(detected_week) + pd.Timedelta(days=random.randint(0, 6), hours=7)
    resolved_at = (
        detected + pd.Timedelta(hours=random.randint(4, 130))
        if resolved
        else pd.NaT
    )
    stable_key = f"{record_id}|{issue_type}|{detected_week}".encode("utf-8")
    stable_id = int(hashlib.md5(stable_key).hexdigest()[:10], 16) % 1_000_000
    return {
        "issue_id": f"DQ-{stable_id:06d}",
        "source_table": source_table,
        "source_record_id": record_id,
        "partner_id": partner_id,
        "detected_week": pd.Timestamp(detected_week).date().isoformat(),
        "detected_at": detected.isoformat(),
        "issue_type": issue_type,
        "severity": severity,
        "resolved_flag": resolved,
        "resolved_at": "" if pd.isna(resolved_at) else resolved_at.isoformat(),
    }


def write_sources(tables: dict[str, pd.DataFrame]) -> None:
    for name, df in tables.items():
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)


def load_sqlite(tables: dict[str, pd.DataFrame]) -> sqlite3.Connection:
    if SQLITE_PATH.exists():
        SQLITE_PATH.unlink()
    conn = sqlite3.connect(SQLITE_PATH)
    for name, df in tables.items():
        sqlite_df = df.copy()
        for column in sqlite_df.columns:
            if sqlite_df[column].dtype == "bool":
                sqlite_df[column] = sqlite_df[column].astype(int)
        sqlite_df.to_sql(name, conn, index=False, if_exists="replace")
    return conn


def run_sql_checks(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    sql = SQL_PATH.read_text(encoding="utf-8")
    pieces = re.split(r"--\s*check:\s*([A-Za-z0-9_]+)\s*\n", sql)
    outputs: dict[str, pd.DataFrame] = {}
    for idx in range(1, len(pieces), 2):
        name = pieces[idx].strip()
        statement = pieces[idx + 1].strip().rstrip(";")
        if not statement:
            continue
        df = pd.read_sql_query(statement, conn)
        outputs[name] = df
        df.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
    return outputs


def render_images(outputs: dict[str, pd.DataFrame]) -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "#fbfbf8",
            "axes.edgecolor": "#2f3a3f",
            "axes.labelcolor": "#1f2d33",
            "xtick.color": "#1f2d33",
            "ytick.color": "#1f2d33",
            "font.size": 10,
        }
    )

    weekly = outputs["weekly_care_funnel_summary"].copy()
    weekly["scheduled_week"] = pd.to_datetime(weekly["scheduled_week"])
    fig, ax1 = plt.subplots(figsize=(11, 6))
    ax1.plot(weekly["scheduled_week"], weekly["booked_visits"], color="#315c73", linewidth=2.5, label="Booked visits")
    ax1.plot(weekly["scheduled_week"], weekly["completed_visits"], color="#53917e", linewidth=2.5, label="Completed visits")
    ax1.set_ylabel("Visit count")
    ax1.grid(axis="y", alpha=0.25)
    ax2 = ax1.twinx()
    ax2.plot(
        weekly["scheduled_week"],
        weekly["no_show_drop_rate"],
        color="#b6543a",
        linewidth=2.2,
        label="No-show/drop rate",
    )
    ax2.plot(
        weekly["scheduled_week"],
        weekly["sla_breach_rate"],
        color="#8d6b28",
        linewidth=2.2,
        label="SLA breach rate",
    )
    ax2.set_ylabel("Rate")
    lines = ax1.get_lines() + ax2.get_lines()
    ax1.legend(lines, [line.get_label() for line in lines], loc="upper left", ncol=2)
    ax1.set_title("Care Funnel Throughput And Access Pressure")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "care_funnel_throughput.png", dpi=180)
    plt.close(fig)

    provider = outputs["provider_capacity_summary"].head(12).copy()
    fig, ax = plt.subplots(figsize=(11, 6))
    y = np.arange(len(provider))
    ax.barh(y, provider["utilization_rate"], color="#4d7c8a", label="Utilization")
    ax.scatter(provider["visit_quality_rate"], y, color="#c1663b", label="Visit quality rate", zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(provider["provider_id"] + " | " + provider["specialty"])
    ax.invert_yaxis()
    ax.set_xlim(0, max(1.25, provider["utilization_rate"].max() + 0.1))
    ax.set_xlabel("Rate")
    ax.set_title("Provider Capacity Review: Utilization With Quality Overlay")
    ax.legend(loc="lower right")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "provider_capacity_review.png", dpi=180)
    plt.close(fig)

    dq = outputs["data_quality_exception_register"].copy()
    pivot = dq.pivot_table(
        index="issue_type",
        columns="source_table",
        values="open_issues",
        aggfunc="sum",
        fill_value=0,
    )
    fig, ax = plt.subplots(figsize=(10, 6.5))
    im = ax.imshow(pivot.values, cmap="YlOrRd")
    ax.set_xticks(np.arange(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, rotation=30, ha="right")
    ax.set_yticks(np.arange(len(pivot.index)))
    ax.set_yticklabels(pivot.index)
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(j, i, int(pivot.iloc[i, j]), ha="center", va="center", color="#1f1f1f")
    ax.set_title("Open Data Quality Exceptions By Source And Issue")
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "data_quality_exception_heatmap.png", dpi=180)
    plt.close(fig)

    queue = outputs["partner_health_risk_queue"].head(10).copy()
    table_cols = [
        "partner_name",
        "completion_rate",
        "no_show_drop_rate",
        "payer_capture_rate",
        "open_dq_issues",
        "risk_score",
    ]
    display = queue[table_cols].copy()
    for col in ["completion_rate", "no_show_drop_rate", "payer_capture_rate"]:
        display[col] = (display[col] * 100).round(1).astype(str) + "%"
    display["risk_score"] = display["risk_score"].round(1)
    fig, ax = plt.subplots(figsize=(12, 4.8))
    ax.axis("off")
    table = ax.table(
        cellText=display.values,
        colLabels=[
            "Partner",
            "Completion",
            "No-show/drop",
            "Payer capture",
            "Open DQ",
            "Risk",
        ],
        cellLoc="left",
        colLoc="left",
        loc="center",
        colWidths=[0.34, 0.13, 0.14, 0.14, 0.10, 0.09],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.7)
    table.scale(1, 1.55)
    for (row, _col), cell in table.get_celld().items():
        cell.set_edgecolor("#d6d3ca")
        if row == 0:
            cell.set_facecolor("#284653")
            cell.set_text_props(color="white", weight="bold")
        else:
            cell.set_facecolor("#fbfbf8" if row % 2 else "#eef3f1")
    ax.set_title("Partner Health Risk Queue For Operations And Customer Success", pad=18)
    fig.tight_layout()
    fig.savefig(IMAGE_DIR / "partner_health_risk_queue.png", dpi=180)
    plt.close(fig)


def write_executive_findings(outputs: dict[str, pd.DataFrame]) -> None:
    headline = outputs["headline_metrics"].iloc[0]
    queue = outputs["partner_health_risk_queue"]
    top_partner = queue.iloc[0]
    dq = outputs["data_quality_exception_register"]
    revenue = outputs["revenue_leakage_review"]
    top_revenue = revenue.iloc[0]

    body = f"""# Executive Findings

## Summary

This lab models a multi-source telehealth reporting environment where operations, finance, and customer success need a trusted weekly KPI layer before making decisions about patient access, provider capacity, account health, and payment capture.

The latest modeled week contains {int(headline['booked_visits']):,} booked appointments with a {headline['completion_rate']:.1%} appointment completion rate, {headline['no_show_drop_rate']:.1%} no-show/drop rate, {headline['visit_quality_rate']:.1%} successful encounter quality rate, and {headline['payer_capture_rate']:.1%} payer-payment capture rate.

## What The Checks Found

- Access pressure is visible in the latest week: median time-to-care is {headline['median_wait_hours']:.1f} hours and {headline['sla_breach_rate']:.1%} of appointments exceed the partner SLA.
- The top partner risk queue entry is {top_partner['partner_name']} with a risk score of {top_partner['risk_score']:.1f}, {top_partner['open_dq_issues']} open data-quality issues, and {top_partner['support_cases']} support cases in the review window.
- Data quality risk is concentrated in {dq.iloc[0]['issue_type']} on the {dq.iloc[0]['source_table']} source, with {int(dq.iloc[0]['open_issues'])} open issues.
- Revenue-cycle leakage is largest for {top_revenue['partner_name']}, where denied, pending, and underpaid claims create ${top_revenue['estimated_leakage_amount']:,.0f} in estimated review exposure.

## Recommendations

1. Review the top 10 partner health queue weekly with customer success because the risk score combines care-funnel completion, no-show/drop pressure, wait-time SLA breaches, support friction, unresolved data-quality issues, and payer capture.
2. Add SQL gate checks before stakeholder reporting: duplicate appointment keys, missing provider assignments, incomplete encounter documentation, missing claims after completed visits, and payer-payment capture exceptions.
3. Give operations a provider capacity exception table rather than only an aggregate dashboard, because high utilization is acceptable only when visit-quality rate and documentation completeness stay healthy.
4. Route finance review toward denied, pending, and underpaid claim clusters by partner and payer type, then measure improvement through payer capture rate and estimated leakage reduction.
5. Track whether fixes reduce repeat data-quality issues, support escalations, SLA breaches, and report rework over the next four weekly reporting cycles.

## Non-Claims

The data is synthetic and does not represent OpenLoop operations, patients, partners, providers, payers, or revenue. The purpose is to demonstrate how a SQL-heavy analyst can structure a reproducible data-quality and KPI workbench for a telehealth infrastructure business.
"""
    (ROOT / "analysis" / "executive_findings.md").write_text(body, encoding="utf-8")


def main() -> None:
    ensure_dirs()
    tables = generate_sources()
    write_sources(tables)
    conn = load_sqlite(tables)
    try:
        outputs = run_sql_checks(conn)
    finally:
        conn.close()
    render_images(outputs)
    write_executive_findings(outputs)

    row_count = sum(len(df) for df in tables.values())
    print(f"Generated {len(tables)} source tables with {row_count:,} rows.")
    print(f"Executed {len(outputs)} SQL checks into {OUTPUT_DIR}.")
    print(f"Rendered evidence images into {IMAGE_DIR}.")


if __name__ == "__main__":
    main()
