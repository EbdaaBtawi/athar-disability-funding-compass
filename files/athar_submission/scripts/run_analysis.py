#!/usr/bin/env python3
"""Athar: a reproducible audit of published disability grants.

No network, API, model or database is required at execution time.
Run: python scripts/run_analysis.py
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import re
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw/henry-smith-grants-original.xlsx"
SOURCE_URL = "https://henrysmith.foundation/wp-content/uploads/2025/06/Henry-Smith-Charity-360Giving-Data-Jan-2012-July-2025.xlsx"
REGISTRY_URL = "https://grantnav.threesixtygiving.org/datasets/"
DATE_STAMP = "2026-10-30"
COLS = {
    "Identifier": "grant_id", "Grant ID": "source_grant_id", "Title": "title",
    "Description": "description", "Currency": "currency",
    "Amount Applied For": "amount_applied_gbp", "Amount Awarded": "amount_awarded_gbp",
    "Award Date": "award_date", "Planned Dates:Duration (months)": "duration_months",
    "Recipient Org:Name": "recipient_name", "Recipient Org:Charity Number": "charity_number",
    "Recipient Org:Company Number": "company_number", "Recipient Org:Identifier": "recipient_id",
    "Recipient Org:Postal Code": "postal_code", "Classifications:Title": "classification",
    "Beneficiary Location:Name": "beneficiary_region", "Funding Org:Identifier": "funder_id",
    "Funding Org:Name": "funder_name", "Grant Programme:Title": "programme",
    "Last modified": "last_modified", "Data Source": "data_source",
    "Organisation Reference": "organisation_reference",
}
DISABILITY_CLASSES = {"Disability", "Learning Disabilities"}
NATIONAL_LABELS = {"National", "UK wide or more than one Nation"}
TEAL, NAVY, GOLD, MUTED = "#087f82", "#162e42", "#d6a84b", "#647582"


def money_pence(values):
    """Exact pence from source values, independent of binary floating-point sums."""
    return sum(int((Decimal(str(v)) * 100).to_integral_value()) for v in values)


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")


def emit_csv(df, path):
    df.to_csv(path, index=False, encoding="utf-8-sig", float_format="%.8f")


def round_preserving_total(weights, budget_pence):
    """Largest remainder allocation, stable ties, exact integer-pence budget."""
    weights = np.asarray(weights, dtype=float)
    if len(weights) == 0 or np.any(weights < 0) or weights.sum() <= 0:
        raise ValueError("Allocation requires nonnegative, nonzero weights")
    weights = weights / weights.sum()
    exact = weights * int(budget_pence)
    result = np.floor(exact).astype(np.int64)
    remainder = int(budget_pence) - int(result.sum())
    order = np.argsort(-(exact - result), kind="stable")
    result[order[:remainder]] += 1
    if int(result.sum()) != int(budget_pence):
        raise AssertionError("Scenario budget is not conserved")
    return result


def region_table(df):
    out = df.groupby("beneficiary_region", dropna=False).agg(
        grants=("grant_id", "size"), amount_gbp=("amount_awarded_gbp", "sum"),
        median_award_gbp=("amount_awarded_gbp", "median"),
        recipients=("recipient_id", "nunique")).reset_index()
    out["grant_share"] = out.grants / len(df)
    out["amount_share"] = out.amount_gbp / out.amount_gbp.sum()
    out["geography_scope"] = np.where(out.beneficiary_region.isin(NATIONAL_LABELS),
                                       "national_or_multi_nation", "source_named_area")
    return out.sort_values("amount_gbp", ascending=False).reset_index(drop=True)


def concentration(df):
    amounts = df.groupby("recipient_id").amount_awarded_gbp.sum().sort_values(ascending=False)
    shares = amounts / amounts.sum()
    return {"unique_recipients": int(len(shares)), "top_10_recipient_share": float(shares.head(10).sum()),
            "largest_recipient_share": float(shares.max()), "hhi": float((shares ** 2).sum())}


def chart_setup():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.spines.left": False, "axes.labelcolor": NAVY, "text.color": NAVY,
        "xtick.color": MUTED, "ytick.color": NAVY, "axes.titleweight": "bold",
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white"})


def finish(fig, path):
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_figures(disability, core, regions, sensitivity, programme_summary, out):
    chart_setup()
    fig, ax = plt.subplots(figsize=(10.1, 4.9))
    data = programme_summary.head(9).sort_values("amount_gbp")
    ax.barh(data.programme, data.amount_gbp / 1e6, color=[TEAL if x == "Improving Lives" else "#9bbfc3" for x in data.programme])
    ax.set_xlabel("Awarded commitments (GBP millions)")
    ax.set_title("Different programmes, different award sizes", loc="left", pad=18)
    ax.grid(axis="x", alpha=.15); ax.set_axisbelow(True)
    fig.text(.01, -.025, "Disability + Learning Disabilities | all 834 awards, 2012-Jul 2025 | nominal GBP", fontsize=8, color=MUTED)
    finish(fig, out / "01_programme_portfolio.png")

    fig, ax = plt.subplots(figsize=(10.1, 5.6))
    r = regions.sort_values("amount_share")
    y = np.arange(len(r))
    ax.barh(y-.17, r.grant_share*100, height=.31, label="Share of awards", color="#b4d5d4")
    ax.barh(y+.17, r.amount_share*100, height=.31, label="Share of awarded GBP", color=TEAL)
    ax.set_yticks(y, r.beneficiary_region)
    ax.set_xlabel("Share of the same programme portfolio (%)")
    ax.set_title("Review the mix before changing regional allocations", loc="left", pad=18)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    ax.grid(axis="x", alpha=.15); ax.set_axisbelow(True)
    fig.text(.01, -.025, "Improving Lives | 170 awards, 2018-2024 | National is a separate scope, not a local region", fontsize=8, color=MUTED)
    finish(fig, out / "02_core_region_shares.png")

    fig, ax = plt.subplots(figsize=(10.1, 4.3))
    d = core.groupby("award_year").agg(grants=("grant_id", "size"), amount_gbp=("amount_awarded_gbp", "sum"))
    ax.bar(d.index.astype(str), d.amount_gbp/1e6, color=TEAL, width=.58)
    for i, (_, row) in enumerate(d.iterrows()):
        ax.text(i, row.amount_gbp/1e6+.07, f"{int(row.grants)} awards", ha="center", fontsize=9)
    ax.set_ylim(0, d.amount_gbp.max()/1e6*1.18)
    ax.set_ylabel("Awarded commitments (GBP millions)")
    ax.set_title("One programme across complete calendar years", loc="left", pad=18)
    ax.grid(axis="y", alpha=.15); ax.set_axisbelow(True)
    fig.text(.01, -.025, "Improving Lives | 2018-2024 | changes in published awards do not establish changes in need", fontsize=8, color=MUTED)
    finish(fig, out / "03_core_awards_by_year.png")

    fig, ax = plt.subplots(figsize=(10.1, 4.4))
    y = np.arange(len(sensitivity))
    ax.barh(y, sensitivity.redistributed_gbp/1e3, color=["#b4d5d4", TEAL, GOLD])
    ax.set_yticks(y, [f"{int(x*100)}% count-share blend" for x in sensitivity.alpha])
    for i, v in enumerate(sensitivity.redistributed_gbp/1e3):
        ax.text(v + max(sensitivity.redistributed_gbp)/1e3*.018, i, f"GBP {v:,.0f}k", va="center", fontsize=9)
    ax.set_xlim(0, max(sensitivity.redistributed_gbp)/1e3*1.25)
    ax.set_xlabel("Amount reallocated within the same historical budget (GBP thousands)")
    ax.set_title("Policy stress test: a scenario, not a needs estimate", loc="left", pad=18)
    fig.text(.01, -.025, "Core portfolio | alpha = 10%, 20%, 30% | exact pence conserved | national allocation held fixed", fontsize=8, color=MUTED)
    finish(fig, out / "04_policy_sensitivity.png")

    groups = disability.groupby("programme").agg(records=("grant_id", "size"),
        request_known=("amount_applied_gbp", "count"))
    groups["missing_pct"] = 100*(1-groups.request_known/groups.records)
    groups = groups[groups.records >= 10].sort_values("missing_pct")
    fig, ax = plt.subplots(figsize=(10.1, 4.8))
    ax.barh(groups.index, groups.missing_pct, color=TEAL)
    ax.set_xlim(0, 108); ax.set_xlabel("Records without a published amount applied for (%)")
    ax.set_title("Document missing request amounts by programme", loc="left", pad=18)
    for i, (_, row) in enumerate(groups.iterrows()):
        ax.text(row.missing_pct+1, i, f"{row.missing_pct:.0f}% ({int(row.records)} records)", va="center", fontsize=8)
    fig.text(.01, -.025, "Disability portfolio | programmes with >=10 awards | missing is not zero and is not automatically an error", fontsize=8, color=MUTED)
    finish(fig, out / "05_request_data_completeness.png")


def run(root=ROOT, make_report=True):
    raw = root / "data_raw/henry-smith-grants-original.xlsx"
    if not raw.exists():
        raise FileNotFoundError(f"Original source workbook is missing: {raw}")
    for name in ["data_clean", "outputs/tables", "outputs/figures", "outputs/validation", "report", "social"]:
        (root/name).mkdir(parents=True, exist_ok=True)
    source_hash = hashlib.sha256(raw.read_bytes()).hexdigest()
    profile = json.loads((root/"config.json").read_text(encoding="utf-8"))
    if source_hash != profile["source_sha256"]:
        raise ValueError("Source SHA-256 differs from the frozen competition snapshot; do not silently replace it")
    source = pd.read_excel(raw, sheet_name=profile["source_sheet"], dtype=object)
    logs = []

    def log(step, field, rows, reason, action):
        logs.append({"step": step, "field": field, "affected_rows": int(rows),
                     "reason": reason, "action": action})

    headers = [str(x).strip() for x in source.columns]
    changed_headers = [f"{a!r} -> {b!r}" for a,b in zip(source.columns, headers) if a != b]
    log("01_headers", "column_names", len(source) if changed_headers else 0,
        "Trailing header whitespace prevents exact joins; 1 changed header", "; ".join(changed_headers))
    source.columns = headers
    if set(headers) != set(COLS):
        raise ValueError("Unexpected source schema; inspect before processing")
    df = source.rename(columns=COLS).copy()
    for col in df.columns:
        if col in {"amount_applied_gbp", "amount_awarded_gbp", "duration_months", "award_date", "last_modified"}:
            continue
        s = df[col].astype("string")
        norm = s.str.replace("\u00a0", " ", regex=False).str.replace(r"\s+", " ", regex=True).str.strip()
        norm = norm.mask(norm.eq(""))
        changed = (s.fillna("<NA>") != norm.fillna("<NA>"))
        log("02_text_normalization", col, changed.sum(),
            "Normalize Unicode/line-break/edge whitespace; preserve meaning and identifiers", "No fuzzy entity merging")
        df[col] = norm
    # Source classification variants are only collapsed when unambiguously synonymous.
    m = df.classification.eq("Holiday Grant")
    log("03_category_mapping", "classification", m.sum(), "Source singular/plural spelling variant", "Holiday Grant -> Holiday Grants")
    df.loc[m, "classification"] = "Holiday Grants"

    for col in ["award_date", "last_modified"]:
        before = df[col]
        parsed = pd.to_datetime(before, format="mixed", errors="coerce")
        invalid = before.notna() & parsed.isna()
        if invalid.any():
            raise ValueError(f"Unparsed non-empty dates in {col}: {int(invalid.sum())}")
        converted_strings = before.map(lambda x: isinstance(x, str)).sum()
        log("04_dates", col, converted_strings, "Mixed Excel datetime cells and ISO text dates", "Parse to ISO date; fail on nonempty unparsed values")
        df[col] = parsed
    for col in ["amount_applied_gbp", "amount_awarded_gbp", "duration_months"]:
        before = df[col]
        parsed = pd.to_numeric(before, errors="coerce")
        if (before.notna() & parsed.isna()).any():
            raise ValueError(f"Invalid numeric source in {col}")
        df[col] = parsed.astype(float)
        log("05_numeric", col, before.notna().sum(), "Preserve typed numerics and real missing values", "No mean/median/zero imputation")

    exact_dupes = df.duplicated().sum()
    log("06_duplicates", "all_columns", exact_dupes, "Check exact duplicate records", "No removal needed" if not exact_dupes else "Reject duplicate snapshot")
    if exact_dupes or df.grant_id.duplicated().any() or df.grant_id.isna().any():
        raise ValueError("Duplicate or missing grant identifiers need explicit adjudication")
    if not df.currency.eq("GBP").all():
        raise ValueError("Mixed currencies: separate them before calculating amounts")
    if df.amount_awarded_gbp.isna().any() or df.amount_awarded_gbp.le(0).any():
        raise ValueError("Awarded amounts must be present and positive")
    if df.duration_months.isna().any() or df.duration_months.lt(0).any():
        raise ValueError("Invalid planned duration")
    df["award_year"] = df.award_date.dt.year
    df["is_disability_scope"] = df.classification.isin(DISABILITY_CLASSES)
    df["is_supplement"] = df.programme.eq("National Insurance Uplift")
    df["is_national_scope"] = df.beneficiary_region.isin(NATIONAL_LABELS)
    df["request_amount_published"] = df.amount_applied_gbp.notna()
    df["award_exceeds_published_request"] = df.request_amount_published & df.amount_awarded_gbp.gt(df.amount_applied_gbp)
    log("07_request_review", "amount_applied_gbp", df.award_exceeds_published_request.sum(),
        "Award above a published request may reflect amendment or reporting scope", "Retain both values; flag for contextual review, not an error or misconduct finding")
    df["positive_duration"] = df.duration_months.gt(0)
    # Rate is a planned commitment normalization, never actual monthly expenditure.
    df["planned_commitment_per_month_gbp"] = df.amount_awarded_gbp.div(df.duration_months.where(df.positive_duration))
    q1, q3 = df.amount_awarded_gbp.quantile([.25, .75])
    df["award_high_iqr_flag"] = df.amount_awarded_gbp.gt(q3+1.5*(q3-q1))
    log("07_outliers", "amount_awarded_gbp", df.award_high_iqr_flag.sum(),
        "Large grants may be genuine, programme-specific and multiyear", "Flag for review; retain every source record")
    log("08_duration", "duration_months", df.duration_months.eq(0).sum(),
        "Zero duration can mark a supplementary/non-duration award", "Retain zero; monthly normalized amount unavailable")
    for col in ["amount_applied_gbp", "charity_number", "company_number"]:
        log("09_missing", col, df[col].isna().sum(), "Missing does not mean zero or an invalid organisation", "Retain missing; report by cohort; stable recipient_id remains the grouping key")
    log("10_recipients", "recipient_id", len(df)-df.recipient_id.nunique(),
        "Multiple grants to the same institution are legitimate", "Retain grant-level records; group by stable identifier when needed")
    log("11_geography", "beneficiary_region", df.is_national_scope.sum(),
        "National and multi-nation awards do not identify a local beneficiary area", "Keep as explicit separate scope; do not apportion or geocode recipient headquarters")
    disability = df[df.is_disability_scope].copy()
    core = disability[disability.programme.eq(profile["core_programme"]) &
                      disability.award_year.between(*profile["core_years"])].copy()
    if len(df) != 8065 or len(disability) != 834 or len(core) != 170:
        raise ValueError("Frozen cohort counts differ from independently inspected source")

    clean, tables, figs = root/"data_clean", root/"outputs/tables", root/"outputs/figures"
    for data, name in [(df,"all_grants_clean.csv"), (disability,"disability_grants.csv"),
                       (core,"core_improving_lives_2018_2024.csv")]:
        emit_csv(data, clean/name)
    emit_csv(pd.DataFrame(logs), tables/"cleaning_log.csv")
    quality = pd.DataFrame({"field": df.columns, "missing_count": df.isna().sum().values})
    quality["missing_share"] = quality.missing_count/len(df)
    emit_csv(quality, tables/"data_quality_profile.csv")
    emit_csv(df[df.award_high_iqr_flag][["grant_id","programme","award_date","amount_awarded_gbp","recipient_id"]], tables/"large_awards_retained.csv")
    emit_csv(df[df.award_exceeds_published_request][["grant_id","programme","award_date","amount_applied_gbp","amount_awarded_gbp","recipient_id"]], tables/"request_award_review.csv")
    p = disability.groupby("programme").agg(grants=("grant_id","size"), amount_gbp=("amount_awarded_gbp","sum"),
        median_gbp=("amount_awarded_gbp","median"), request_known=("amount_applied_gbp","count")).reset_index().sort_values("amount_gbp",ascending=False)
    emit_csv(p, tables/"programme_summary.csv")
    all_regions, regions = region_table(disability), region_table(core)
    emit_csv(all_regions, tables/"all_disability_region_summary.csv")
    emit_csv(regions, tables/"core_region_summary.csv")
    year = disability.groupby(["award_year","programme"]).agg(grants=("grant_id","size"), amount_gbp=("amount_awarded_gbp","sum")).reset_index()
    emit_csv(year, tables/"year_programme_summary.csv")
    q = disability.groupby(["programme","award_year"]).agg(records=("grant_id","size"), request_known=("amount_applied_gbp","count")).reset_index()
    emit_csv(q, tables/"request_completeness_by_programme_year.csv")
    recipients = core.groupby("recipient_id").agg(recipient_name=("recipient_name","first"), grants=("grant_id","size"), amount_gbp=("amount_awarded_gbp","sum")).reset_index().sort_values("amount_gbp",ascending=False)
    emit_csv(recipients, tables/"core_recipient_summary.csv")

    # Transparent policy stress-test of the SAME frozen historical portfolio.
    # Baseline weights = share of published award commitments.
    # Alternative = alpha blend toward count shares, i.e. a more equal average award per grant.
    # Neither share is a measure of need, fairness or cost-effectiveness.
    sim = regions.copy()
    budget_pence = money_pence(core.amount_awarded_gbp)
    baseline = (sim.amount_gbp*100).round().astype(np.int64).to_numpy()
    local_mask = ~sim.beneficiary_region.isin(NATIONAL_LABELS).to_numpy()
    local_budget = int(baseline[local_mask].sum())
    local_amount_share = sim.loc[local_mask,"amount_gbp"].to_numpy()/sim.loc[local_mask,"amount_gbp"].sum()
    local_grant_share = sim.loc[local_mask,"grants"].to_numpy()/sim.loc[local_mask,"grants"].sum()
    scenario_rows = []
    for alpha in profile["scenario_alphas"]:
        weights = (1-alpha)*local_amount_share + alpha*local_grant_share
        values = baseline.copy()
        values[local_mask] = round_preserving_total(weights, local_budget)
        delta = values-baseline
        a = str(int(alpha*100))
        sim[f"scenario_{a}_gbp"] = values/100
        sim[f"delta_{a}_gbp"] = delta/100
        sim[f"delta_{a}_pct"] = delta/baseline*100
        scenario_rows.append({"alpha": alpha, "budget_gbp": budget_pence/100,
            "scenario_budget_gbp": int(values.sum())/100,
            "budget_difference_pence": int(values.sum())-budget_pence,
            "redistributed_gbp": int(delta[delta>0].sum())/100,
            "max_absolute_change_pct": float(np.max(np.abs(delta/baseline))*100),
            "national_delta_gbp": float(delta[sim.beneficiary_region.isin(NATIONAL_LABELS).to_numpy()].sum()/100)})
    sensitivity = pd.DataFrame(scenario_rows)
    emit_csv(sim, tables/"scenario_region_allocations.csv")
    emit_csv(sensitivity, tables/"scenario_sensitivity.csv")

    all_south = all_regions[all_regions.beneficiary_region.eq("South East")].iloc[0]
    core_south = regions[regions.beneficiary_region.eq("South East")].iloc[0]
    same_period = disability[disability.award_year.between(*profile["core_years"])]
    same_south = region_table(same_period).query("beneficiary_region == 'South East'").iloc[0]
    latest = disability[disability.award_year.eq(2025)]
    request_core = core[core.amount_applied_gbp.notna() & core.amount_applied_gbp.gt(0)]
    metrics = {"project_name_ar":"بوصلة تمويل الإعاقة", "team_name_ar":"أثر",
        "snapshot_date":DATE_STAMP, "data_country":"United Kingdom", "currency":"GBP",
        "source_url":SOURCE_URL, "registry_url":REGISTRY_URL, "source_sha256":source_hash,
        "all_records":len(df), "disability_records":len(disability), "core_records":len(core),
        "disability_recipients":int(disability.recipient_id.nunique()),
        "classification_counts":{str(k):int(v) for k,v in disability.classification.value_counts().items()},
        "source_date_min":str(df.award_date.min().date()), "source_date_max":str(df.award_date.max().date()),
        "disability_amount_gbp":money_pence(disability.amount_awarded_gbp)/100,
        "core_amount_gbp":budget_pence/100, "core_years":profile["core_years"],
        "all_south_east_grant_share":float(all_south.grant_share),
        "core_south_east_grant_share":float(core_south.grant_share),
        "same_period_all_disability_records":len(same_period),
        "same_period_south_east_grant_share":float(same_south.grant_share),
        "same_period_south_east_amount_share":float(same_south.amount_share),
        "all_south_east_amount_share":float(all_south.amount_share),
        "core_south_east_amount_share":float(core_south.amount_share),
        "latest_2025_records":len(latest), "latest_2025_all_supplement":bool(latest.is_supplement.all()),
        "latest_2025_amount_gbp":money_pence(latest.amount_awarded_gbp)/100,
        "disability_zero_durations":int(disability.duration_months.eq(0).sum()),
        "disability_missing_applied":int(disability.amount_applied_gbp.isna().sum()),
        "core_missing_applied":int(core.amount_applied_gbp.isna().sum()),
        "core_award_above_published_request":int(core.award_exceeds_published_request.sum()),
        "core_request_known_records":len(request_core),
        "core_observed_award_to_request_ratio":float(request_core.amount_awarded_gbp.sum()/request_core.amount_applied_gbp.sum()) if len(request_core) else None,
        "core_concentration":concentration(core),
        "core_largest_region":str(regions.iloc[0].beneficiary_region),
        "core_largest_region_amount_share":float(regions.iloc[0].amount_share),
        "scenario_sensitivity":scenario_rows,
        "scenario_main_alpha":profile["main_alpha"],
        "retained_high_award_flags":int(df.award_high_iqr_flag.sum()),
        "checks": {"unique_grant_ids":bool(df.grant_id.is_unique),
                   "source_unchanged":hashlib.sha256(raw.read_bytes()).hexdigest()==source_hash,
                   "all_scenario_budgets_conserved":bool(sensitivity.budget_difference_pence.eq(0).all()),
                   "core_excludes_2025":bool(core.award_year.max()<=2024),
                   "zero_duration_rates_missing":bool(df.loc[~df.positive_duration,"planned_commitment_per_month_gbp"].isna().all()),
                   "national_scenario_allocation_fixed":bool(sensitivity.national_delta_gbp.eq(0).all()),
                   "no_rows_dropped":len(df)==len(source)}}
    save_json(root/"outputs/metrics.json", metrics)
    packages = {}
    for name in ["pandas","numpy","openpyxl","matplotlib","reportlab","Pillow","arabic-reshaper","python-bidi"]:
        try: packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: packages[name] = "not installed"
    save_json(root/"outputs/validation/run_environment.json", {"python":platform.python_version(),"packages":packages,"source_sha256":source_hash})
    if not all(metrics["checks"].values()):
        raise AssertionError("At least one core integrity check failed")
    make_figures(disability, core, regions, sensitivity, p, figs)
    if make_report:
        from build_report import build
        build(root, metrics)
    print(json.dumps({k:metrics[k] for k in ["all_records","disability_records","core_records","core_amount_gbp","all_south_east_grant_share","core_south_east_grant_share","checks"]},ensure_ascii=False,indent=2))
    return metrics


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-report",action="store_true",help="Run analysis and figures without rebuilding the PDF")
    args=parser.parse_args()
    run(make_report=not args.skip_report)
