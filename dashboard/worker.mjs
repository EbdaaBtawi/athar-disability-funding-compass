import { loadPyodide } from './vendor/pyodide/pyodide.mjs';
const ready = (async () => {
  const [py, source, scenarios, code] = await Promise.all([
    loadPyodide({indexURL: new URL('./vendor/pyodide/', self.location.href).href}),
    fetch('./data/portfolio.json').then(r => {if(!r.ok)throw Error('البيانات غير متاحة');return r.text();}),
    fetch('./data/scenarios.json').then(r => r.text()),
    fetch('./dashboard_core.py').then(r => r.text())
  ]);
  py.globals.set('__name__','athar_browser');
  py.runPython(code);
  py.globals.set('source_json', source);py.globals.set('scenario_json',scenarios);
  py.runPython('initialize(source_json, scenario_json)');
  return py;
})();
self.onmessage = async ({data}) => {
  try {
    const py = await ready;
    py.globals.set('request_json', JSON.stringify(data.request));
    const result = py.runPython('json.dumps(handle(json.loads(request_json)), ensure_ascii=False, allow_nan=False)');
    self.postMessage({id:data.id, result:JSON.parse(result)});
  } catch(error) {self.postMessage({id:data.id,error:error.message});}
};
