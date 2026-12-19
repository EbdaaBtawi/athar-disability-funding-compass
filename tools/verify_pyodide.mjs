import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
let dist=root;try{await fs.access(path.join(root,'dist/dashboard'));dist=path.join(root,'dist');}catch{}
const d=path.join(dist,'dashboard');
const {loadPyodide}=await import(path.join(d,'vendor/pyodide/pyodide.mjs'));
const py=await loadPyodide({indexURL:path.join(d,'vendor/pyodide/')});
py.globals.set('__name__','athar_verification');
py.runPython(await fs.readFile(path.join(d,'dashboard_core.py'),'utf8'));
py.globals.set('source_json',await fs.readFile(path.join(d,'data/portfolio.json'),'utf8'));
py.globals.set('scenario_json',await fs.readFile(path.join(d,'data/scenarios.json'),'utf8'));
py.runPython('initialize(source_json, scenario_json)');
const cases=[{action:'overview',filters:{cohort:'core'}},{action:'overview',filters:{cohort:'period'}},{action:'overview',filters:{cohort:'scope'}},{action:'overview',filters:{beneficiary_region:'South East'}},{action:'scenario',alpha:10},{action:'scenario',alpha:20},{action:'scenario',alpha:30}];
const results=[];
for(const request of cases){py.globals.set('request_json',JSON.stringify(request));const r=JSON.parse(py.runPython('json.dumps(handle(json.loads(request_json)), allow_nan=False)'));results.push({request,kpi:r.kpi,redistributed_gbp:r.redistributed_gbp,checks:r.checks});}
const ok=results[0].kpi.grants===170&&results[0].kpi.amount_gbp===23847100&&results[1].kpi.grants===346&&results[2].kpi.grants===834&&results[3].kpi.grants===22&&results[5].redistributed_gbp===179723.92&&results.slice(4).every(x=>Object.values(x.checks).every(Boolean));
if(!ok)throw Error('Browser Python runtime verification failed');
await fs.mkdir(path.join(root,'validation'),{recursive:true});
await fs.writeFile(path.join(root,'validation/pyodide-verification.json'),JSON.stringify({status:'passed',runtime:'Pyodide 0.27.7',cases:results},null,2));
console.log(JSON.stringify({status:'passed',runtime:'Pyodide 0.27.7',cases:results.length}));
