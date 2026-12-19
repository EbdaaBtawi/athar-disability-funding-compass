#!/usr/bin/env python3
"""Independent source reconciliation and decision-scenario checks.

Uses openpyxl + Decimal directly, not pandas or functions from run_analysis.py.
"""
import csv
import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import openpyxl

ROOT=Path(__file__).resolve().parents[1]


def verify(root=ROOT):
    results=[]
    def check(name, condition, detail):
        results.append({"check":name,"passed":bool(condition),"detail":detail})
        if not condition:raise AssertionError(f"{name}: {detail}")
    metrics=json.loads((root/"outputs/metrics.json").read_text(encoding="utf-8"))
    config=json.loads((root/"config.json").read_text(encoding="utf-8"))
    raw=root/"data_raw/henry-smith-grants-original.xlsx"
    check("original_source_hash",hashlib.sha256(raw.read_bytes()).hexdigest()==config["source_sha256"],"Original source bytes match the frozen snapshot")
    wb=openpyxl.load_workbook(raw,read_only=True,data_only=True)
    rows=iter(wb[config["source_sheet"]].values);header=[str(x).strip() for x in next(rows)]
    records=[dict(zip(header,row)) for row in rows if any(x is not None for x in row)]
    wb.close()
    def text(x):return re.sub(r"\s+"," ",str(x)).strip()
    def date(x):return x if isinstance(x,datetime) else datetime.fromisoformat(str(x))
    disabled=[d for d in records if text(d["Classifications:Title"]) in {"Disability","Learning Disabilities"}]
    core=[d for d in disabled if text(d["Grant Programme:Title"])==config["core_programme"] and config["core_years"][0]<=date(d["Award Date"]).year<=config["core_years"][1]]
    def total(data):return sum((Decimal(str(x["Amount Awarded"])) for x in data),Decimal(0))
    check("independent_cohort_counts",(len(records),len(disabled),len(core))==(8065,834,170),"Independent raw workbook counts: 8065 / 834 / 170")
    check("disability_total_decimal",total(disabled)==Decimal(str(metrics["disability_amount_gbp"])),f"Independent total GBP {total(disabled)}")
    check("core_total_decimal",total(core)==Decimal(str(metrics["core_amount_gbp"])),f"Independent total GBP {total(core)}")
    excess=sum(d["Amount Applied For"] is not None and Decimal(str(d["Amount Awarded"]))>Decimal(str(d["Amount Applied For"])) for d in core)
    check("request_review_flag_count",excess==metrics["core_award_above_published_request"],f"{excess} source comparisons flagged without changing source amounts")
    ids=[text(d["Identifier"]) for d in records]
    check("grant_grain",len(ids)==len(set(ids)),"One row per unique grant ID; repeated recipient IDs remain legitimate")
    def read_csv(fn):
        with open(fn,encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
    cleaned=read_csv(root/"data_clean/all_grants_clean.csv")
    raw_by_id={text(d["Identifier"]):d for d in records}
    check("all_rows_preserved",{d["grant_id"] for d in cleaned}==set(ids) and len(cleaned)==len(ids),"No source grants were lost or duplicated")
    check("all_award_values_preserved",all(Decimal(d["amount_awarded_gbp"])==Decimal(str(raw_by_id[d["grant_id"]]["Amount Awarded"])) for d in cleaned),"All 8065 source award amounts reconcile by grant ID")
    check("no_request_imputation",all((d["amount_applied_gbp"]=="")==(raw_by_id[d["grant_id"]]["Amount Applied For"] is None) for d in cleaned),"Missing source request amounts remain missing")
    check("zero_duration_safety",all(d["planned_commitment_per_month_gbp"]=="" for d in cleaned if Decimal(d["duration_months"])==0),"No division by zero or fabricated monthly rate")
    source_regions={}
    for d in core:
        k=text(d["Beneficiary Location:Name"])
        v=source_regions.setdefault(k,{"count":0,"amount":Decimal(0)})
        v["count"]+=1;v["amount"]+=Decimal(str(d["Amount Awarded"]))
    table=read_csv(root/"outputs/tables/core_region_summary.csv")
    check("independent_region_reconciliation",all(int(d["grants"])==source_regions[d["beneficiary_region"]]["count"] and Decimal(d["amount_gbp"])==source_regions[d["beneficiary_region"]]["amount"] for d in table),"Each region count and amount recomputed independently from raw source")
    scenarios=read_csv(root/"outputs/tables/scenario_region_allocations.csv")
    national={"National","UK wide or more than one Nation"}
    local=[d for d in scenarios if d["beneficiary_region"] not in national]
    local_total=sum((Decimal(d["amount_gbp"]) for d in local),Decimal(0));local_count=sum(int(d["grants"]) for d in local)
    for alpha in config["scenario_alphas"]:
        col=f"scenario_{int(alpha*100)}_gbp"
        total_scenario=sum((Decimal(d[col]) for d in scenarios),Decimal(0))
        check(f"budget_conserved_alpha_{alpha}",total_scenario==total(core),f"Same nominal GBP budget {total(core)} to the penny")
        check(f"national_fixed_alpha_{alpha}",all(Decimal(d[col])==Decimal(d["amount_gbp"]) for d in scenarios if d["beneficiary_region"] in national),"National-scope amount is unchanged")
        a=Decimal(str(alpha))
        errors=[]
        for d in local:
            expected=(1-a)*Decimal(d["amount_gbp"])+a*local_total*Decimal(d["grants"])/Decimal(local_count)
            errors.append(abs(Decimal(d[col])-expected))
        check(f"independent_scenario_formula_alpha_{alpha}",max(errors)<Decimal("0.011"),"Independent Decimal formula agrees within one penny per region")
        check(f"nonnegative_alpha_{alpha}",all(Decimal(d[col])>=0 for d in scenarios),"No negative allocation")
    latest=[d for d in disabled if date(d["Award Date"]).year==2025]
    check("2025_programme_gate",len(latest)==51 and all(d["Grant Programme:Title"]=="National Insurance Uplift" for d in latest),"2025 partial/supplement cohort is not mixed into the core programme")
    required=["README.md","requirements.txt","config.json","scripts/run_analysis.py","scripts/build_report.py","scripts/build_documentation.py","scripts/package_submission.py","scripts/verify_project.py","data_raw/henry-smith-grants-original.xlsx","data_clean/all_grants_clean.csv","data_clean/disability_grants.csv","data_clean/core_improving_lives_2018_2024.csv","outputs/tables/cleaning_log.csv","outputs/tables/scenario_sensitivity.csv","outputs/tables/request_award_review.csv","outputs/metrics.json","report/executive_report_ar.pdf","social/project_snapshot.png","ai_usage_log.md","docs/data_dictionary.md","docs/methodology.md","docs/rubric_mapping.md","docs/source_and_license.md","submission/form_fields_ar.md","submission/presentation_notes_ar.md","social/x_post_ar.txt"]
    check("complete_submission_files",all((root/p).is_file() and (root/p).stat().st_size>0 for p in required),"Every required submission artifact exists and is nonempty")
    report={"status":"passed","checks_passed":len(results),"checks":results,"source_sha256":config["source_sha256"],"method":"Independent openpyxl + Decimal reconciliation; CSV checks; scenario conservation"}
    (root/"outputs/validation/independent_verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"status":"passed","checks_passed":len(results)},indent=2))
    return report


if __name__=="__main__":verify()
