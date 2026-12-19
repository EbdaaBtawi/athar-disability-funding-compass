"""Athar dashboard calculations, filters and exports. Python standard library only.

The same module runs in CPython for verification and in a browser Web Worker
using the bundled Pyodide runtime. JavaScript renders results; it does not
calculate grant indicators or allocation scenarios.
"""
import csv
import io
import json
from collections import defaultdict
from decimal import Decimal, ROUND_FLOOR
from statistics import median

DATA = []
FROZEN_SCENARIOS = []
NATIONAL = {"National", "UK wide or more than one Nation"}


def initialize(source_json, scenario_json="[]"):
    global DATA, FROZEN_SCENARIOS
    DATA = json.loads(source_json)
    FROZEN_SCENARIOS = json.loads(scenario_json)
    if len(DATA) != 834 or len({r["grant_id"] for r in DATA}) != 834:
        raise ValueError("Unexpected disability portfolio snapshot")


def amount(row):
    return Decimal(str(row["amount_awarded_gbp"]))


def total(rows):
    return sum((amount(row) for row in rows), Decimal(0))


def core_rows():
    return [r for r in DATA if r["programme"] == "Improving Lives" and 2018 <= int(r["award_year"]) <= 2024]


def selected_rows(filters):
    cohort = filters.get("cohort", "core")
    if cohort not in {"core", "period", "scope"}:
        raise ValueError("Unknown comparison cohort")
    rows = core_rows() if cohort == "core" else [r for r in DATA if cohort == "scope" or 2018 <= int(r["award_year"]) <= 2024]
    low = int(filters.get("year_min", 2012))
    high = int(filters.get("year_max", 2025))
    if low > high or low < 2012 or high > 2025:
        raise ValueError("Invalid year range")
    for field in ["programme", "beneficiary_region", "classification"]:
        value = filters.get(field)
        if value and value != "all":
            rows = [r for r in rows if r[field] == value]
    search = str(filters.get("search", "")).strip().casefold()
    if search:
        rows = [r for r in rows if search in (r["recipient_name"]+" "+r["grant_id"]).casefold()]
    return [r for r in rows if low <= int(r["award_year"]) <= high]


def grouped(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    budget = total(rows)
    result = []
    for label, records in groups.items():
        value = total(records)
        result.append({"label": label, "grants": len(records), "amount_gbp": float(value),
                       "count_share": len(records)/len(rows) if rows else 0,
                       "amount_share": float(value/budget) if budget else 0,
                       "recipients": len({r["recipient_id"] for r in records}),
                       "median_gbp": float(median([amount(r) for r in records]))})
    return sorted(result, key=lambda g: (-g["amount_gbp"], str(g["label"])))


def overview(filters):
    rows = selected_rows(filters)
    budget = total(rows)
    known = [r for r in rows if r["amount_applied_gbp"] is not None]
    excess = [r for r in known if amount(r) > Decimal(str(r["amount_applied_gbp"]))]
    recipient_groups = defaultdict(list)
    for row in rows:
        recipient_groups[row["recipient_id"]].append(row)
    recipients = sorted([{"recipient_id": k, "recipient_name": v[0]["recipient_name"], "grants": len(v),
                          "amount_gbp": float(total(v))} for k, v in recipient_groups.items()], key=lambda x: (-x["amount_gbp"],x["recipient_id"]))
    top10 = sum((Decimal(str(r["amount_gbp"])) for r in recipients[:10]), Decimal(0))
    national = [r for r in rows if r["beneficiary_region"] in NATIONAL]
    yearly = grouped(rows, "award_year")
    yearly.sort(key=lambda r: int(r["label"]))
    return {"filters": filters, "kpi": {"grants": len(rows), "recipients": len(recipient_groups),
            "amount_gbp": float(budget), "request_known": len(known), "request_missing": len(rows)-len(known),
            "request_completeness": len(known)/len(rows) if rows else None,
            "zero_durations": sum(float(r["duration_months"])==0 for r in rows),
            "award_above_request": len(excess), "national_grants": len(national),
            "national_amount_gbp": float(total(national)),
            "top10_recipient_share": float(top10/budget) if budget else None,
            "median_award_gbp": float(median([amount(r) for r in rows])) if rows else None},
            "regions": grouped(rows,"beneficiary_region"), "programmes": grouped(rows,"programme"),
            "years": yearly, "recipients": recipients[:15], "records": rows,
            "quality_by_programme": [{"programme": name, "grants": len(group),
                 "missing_requests": sum(r["amount_applied_gbp"] is None for r in group),
                 "request_known": sum(r["amount_applied_gbp"] is not None for r in group),
                 "request_completeness": sum(r["amount_applied_gbp"] is not None for r in group)/len(group)}
                for name, group in _groups(rows,"programme").items()]}


def _groups(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row[field]].append(row)
    return dict(sorted(groups.items()))


def comparison_story():
    period = [r for r in DATA if 2018 <= int(r["award_year"]) <= 2024]
    county = [r for r in period if r["programme"] == "County"]
    without = [r for r in period if r["programme"] != "County"]
    groups = [("all_programmes", period), ("county", county), ("without_county", without), ("core", core_rows())]
    return [{"cohort": label, "grants": len(rows), "south_east_grants": sum(r["beneficiary_region"] == "South East" for r in rows),
             "south_east_share": sum(r["beneficiary_region"] == "South East" for r in rows)/len(rows)} for label, rows in groups]


def scenario(alpha=20):
    # Presets reproduce the exact frozen, independently verified Python output.
    # The analytical pipeline run_analysis.py defines and generates these values.
    # Decimal independently checks the continuous formula and exact conservation.
    alpha = int(alpha)
    if alpha not in {0,10,20,30}:
        raise ValueError("Choose one of the verified scenario presets: 0, 10, 20, 30")
    baseline = grouped(core_rows(),"beneficiary_region")
    national_budget = sum((Decimal(str(g["amount_gbp"])) for g in baseline if g["label"] in NATIONAL), Decimal(0))
    local_budget = sum((Decimal(str(g["amount_gbp"])) for g in baseline if g["label"] not in NATIONAL), Decimal(0))
    local_grants = sum(g["grants"] for g in baseline if g["label"] not in NATIONAL)
    lookup = {r["beneficiary_region"]: r for r in FROZEN_SCENARIOS}
    a = Decimal(alpha)/100
    result = []
    for group in baseline:
        label = group["label"]
        original = Decimal(str(group["amount_gbp"]))
        new = original if alpha == 0 else Decimal(str(lookup[label][f"scenario_{alpha}_gbp"]))
        expected = original if label in NATIONAL else (1-a)*original + a*local_budget*Decimal(group["grants"])/local_grants
        if abs(new-expected) > Decimal("0.01"):
            raise ArithmeticError("Scenario does not match independent Decimal formula")
        if label in NATIONAL and new != original:
            raise ArithmeticError("National allocation changed")
        delta = new-original
        result.append({"region": label,"grants": group["grants"],"baseline_gbp":float(original),"scenario_gbp":float(new),
                       "delta_gbp":float(delta),"delta_pct":float(delta/original*100),"national":label in NATIONAL})
    budget = total(core_rows())
    scenario_budget = sum((Decimal(str(g["scenario_gbp"])) for g in result),Decimal(0))
    moved = sum((Decimal(str(g["delta_gbp"])) for g in result if g["delta_gbp"]>0),Decimal(0))
    if scenario_budget != budget:
        raise ArithmeticError("Scenario budget not conserved")
    return {"alpha": alpha,"budget_gbp":float(budget),"scenario_budget_gbp":float(scenario_budget),
            "redistributed_gbp":float(moved),"budget_difference_gbp":float(scenario_budget-budget),
            "national_gbp":float(national_budget),"national_delta_gbp":0.0,
            "max_change_pct": max(abs(r["delta_pct"]) for r in result),
            "local_budget_gbp":float(local_budget),"local_grants":local_grants,"regions":result,
            "checks":{"exact_budget_conserved":True,"national_fixed":True,"independent_decimal_formula":True}}


def export_csv(rows):
    if not rows:
        rows = []
        fields = list(DATA[0])
    else:
        fields = list(rows[0])
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return "\ufeff"+stream.getvalue()


def metadata():
    return {"source_grants":8065,"scope_grants":834,"core_grants":170,"core_recipients":133,
            "core_amount_gbp":23847100,"source_country":"United Kingdom","currency":"GBP",
            "source_snapshot":"2012-01-10 / 2025-07-25","original_checks_passed":25,
            "classifications":sorted({r["classification"] for r in DATA}),
            "programmes":sorted({r["programme"] for r in DATA}),
            "regions":sorted({r["beneficiary_region"] for r in DATA}),
            "years":sorted({int(r["award_year"]) for r in DATA}),"story":comparison_story()}


def handle(request):
    action = request.get("action","overview")
    if action == "metadata":
        return metadata()
    if action == "overview":
        return overview(request.get("filters",{}))
    if action == "scenario":
        return scenario(request.get("alpha",20))
    if action == "export":
        return {"csv":export_csv(selected_rows(request.get("filters",{})))}
    if action == "export_scenario":
        return {"csv":export_csv(scenario(request.get("alpha",20))["regions"])}
    raise ValueError("Unknown dashboard action")


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument("--action",default="overview")
    parser.add_argument("--cohort",default="core")
    parser.add_argument("--alpha",type=int,default=20)
    args = parser.parse_args()
    root = Path(__file__).parent
    initialize((root/"data/portfolio.json").read_text(), (root/"data/scenarios.json").read_text())
    print(json.dumps(handle({"action":args.action,"filters":{"cohort":args.cohort},"alpha":args.alpha}),ensure_ascii=False,indent=2))
