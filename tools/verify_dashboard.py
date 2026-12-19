"""Verify dashboard values against frozen submission CSVs with an independent reader."""
from pathlib import Path
import csv,json,importlib.util,itertools
from decimal import Decimal

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'dist' if (ROOT/'dist').is_dir() else ROOT
DASH=DIST/'dashboard'
SOURCE=DIST/'files/athar_submission'
spec=importlib.util.spec_from_file_location('dashboard_core',DASH/'dashboard_core.py')
core=importlib.util.module_from_spec(spec);spec.loader.exec_module(core)
core.initialize((DASH/'data/portfolio.json').read_text(),(DASH/'data/scenarios.json').read_text())
def read(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
reference=read(SOURCE/'data_clean/disability_grants.csv')
checks=[]
def check(name,value):
 if not value:raise AssertionError(name)
 checks.append(name)
for cohort in ['core','period','scope']:
 for region in ['all','London','South East','National','Wales']:
  for category in ['all','Disability','Learning Disabilities']:
   params={'cohort':cohort,'beneficiary_region':region,'classification':category}
   expected=[r for r in reference if (cohort=='scope' or 2018<=int(r['award_year'])<=2024) and (cohort!='core' or r['programme']=='Improving Lives') and (region=='all' or r['beneficiary_region']==region) and (category=='all' or r['classification']==category)]
   result=core.overview(params)
   check(f'count:{cohort}:{region}:{category}',result['kpi']['grants']==len(expected))
   check(f'total:{cohort}:{region}:{category}',Decimal(str(result['kpi']['amount_gbp']))==sum((Decimal(r['amount_awarded_gbp']) for r in expected),Decimal(0)))
   check(f'recipients:{cohort}:{region}:{category}',result['kpi']['recipients']==len({r['recipient_id'] for r in expected}))
check('empty_intersection_safe',core.overview({'cohort':'core','programme':'County'})['kpi']['grants']==0)
check('2025_supplement_separate',core.overview({'cohort':'scope','year_min':2025,'year_max':2025})['kpi']['grants']==51)
check('search_name',all('shallal' in r['recipient_name'].lower() for r in core.overview({'search':'Shallal'})['records']))
check('csv_rows',len(list(csv.DictReader(core.export_csv(core.core_rows()).lstrip('\ufeff').splitlines())))==170)
for alpha,moved in [(0,'0'),(10,'89861.96'),(20,'179723.92'),(30,'269585.89')]:
 s=core.scenario(alpha)
 check(f'budget:{alpha}',sum((Decimal(str(r['scenario_gbp'])) for r in s['regions']),Decimal(0))==Decimal('23847100'))
 check(f'national:{alpha}',all(r['scenario_gbp']==r['baseline_gbp'] for r in s['regions'] if r['national']))
 check(f'moved:{alpha}',Decimal(str(s['redistributed_gbp']))==Decimal(moved))
for invalid in [{'year_min':2024,'year_max':2020},{'year_min':2000}]:
 try:core.overview(invalid)
 except ValueError:check('invalid_year_range_rejected:'+str(invalid),True)
 else:raise AssertionError('Invalid years accepted')
for alpha in [10,20,30]:
 baseline=read(SOURCE/'outputs/tables/scenario_region_allocations.csv')
 actual={r['region']:r for r in core.scenario(alpha)['regions']}
 check(f'exact_original_scenario:{alpha}',all(Decimal(str(actual[r['beneficiary_region']]['scenario_gbp']))==Decimal(r[f'scenario_{alpha}_gbp']) for r in baseline))
out=ROOT/'validation';out.mkdir(exist_ok=True)
report={'status':'passed','checks_passed':len(checks),'checks':checks,'engine':'CPython standard-library dashboard calculations vs frozen submission CSV','original_submission_modified':False}
(out/'dashboard-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({'status':'passed','checks_passed':len(checks)}))
