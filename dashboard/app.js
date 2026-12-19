'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const regionsAr={'London':'لندن','South East':'جنوب شرق إنجلترا','North West':'شمال غرب إنجلترا','Scotland':'اسكتلندا','South West':'جنوب غرب إنجلترا','West Midlands':'غرب الميدلاندز','Eastern':'شرق إنجلترا','Yorkshire & the Humber':'يوركشاير وهامبر','Northern Ireland':'أيرلندا الشمالية','North East':'شمال شرق إنجلترا','National':'نطاق وطني','East Midlands':'شرق الميدلاندز','Wales':'ويلز','UK wide or more than one Nation':'المملكة المتحدة أو عدة دول'};
const titles={overview:['المحفظة والنتائج','مقارنة محددة بالبرنامج والفترة، قبل مناقشة قرار التمويل.'],comparison:['مقارنة البرامج','الفترة نفسها، مع فصل البرامج وشروطها قبل تفسير التوزيع.'],scenario:['مختبر السيناريو','حساسية سياسة التوزيع تحت ميزانية ثابتة وافتراضات معلنة.'],quality:['جودة البيانات','نواقص وأعلام مراجعة ظاهرة، دون تغيير قيم المصدر.'],records:['سجل المنح','تتبّع كل مؤشر إلى المنح التي تكوّنه، ثم نزّل المجموعة المحددة.'],method:['المنهجية والمصادر','مصادر واضحة وحسابات قابلة للمراجعة وحدود محددة للاستنتاج.']};
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=(x,d=0)=>Number(x).toLocaleString('en-GB',{minimumFractionDigits:d,maximumFractionDigits:d});
const money=(x,d=0)=>'£'+num(x,d), pct=(x,d=1)=>x===null?'غير متاح':num(x*100,d)+'%';
const moneyShort=x=>Math.abs(x)>=1e6?'£'+num(x/1e6,2)+'m':money(x);
const nameRegion=x=>regionsAr[x]||x;
const state={ready:false,view:'overview',alpha:20,data:null,scenario:null,page:0,pageSize:20,revision:0};
let worker,seq=0;const pending=new Map();
function rpc(request){return new Promise((resolve,reject)=>{const id=++seq;const timer=setTimeout(()=>{pending.delete(id);reject(Error('انتهت مهلة الحساب'));},45000);pending.set(id,{resolve,reject,timer});worker.postMessage({id,request});});}
function readFilters(){return {cohort:$('#cohort').value,programme:$('#programme').value,beneficiary_region:$('#region').value,classification:$('#classification').value,year_min:Number($('#year-min').value),year_max:Number($('#year-max').value),search:$('#record-search').value};}
function kpi(value,label,note=''){return `<div class="kpi"><div class="kpi-value">${esc(value)}</div><div class="kpi-label">${esc(label)}</div><div class="kpi-note">${esc(note)}</div></div>`;}
function empty(text='لا توجد منح تطابق هذه التصفية'){return `<div class="empty">${esc(text)}</div>`;}
function renderOverview(data){
 const k=data.kpi;
 $('#overview-kpis').innerHTML=kpi(num(k.grants),'منحة في المجموعة المحددة','كل صف يمثل منحة ممنوحة')+kpi(moneyShort(k.amount_gbp),'التزامات المنح بالجنيه','GBP اسمية عند تاريخ المنح')+kpi(num(k.recipients),'جهة متلقية','تجميع بمعرف الجهة المستقر')+kpi(pct(k.request_completeness,0),'اكتمال مبلغ الطلب',`${num(k.request_known)} من ${num(k.grants)} سجلًا`);
 const maxShare=Math.max(...data.regions.flatMap(r=>[r.count_share,r.amount_share]),.01);
 $('#region-chart').innerHTML=data.regions.length?data.regions.map(r=>`<div class="region-row"><span class="region-label" title="${esc(r.label)}">${esc(nameRegion(r.label))}</span><div class="paired-bars" aria-label="${esc(nameRegion(r.label))}: عدد ${pct(r.count_share)}، مبلغ ${pct(r.amount_share)}"><i style="width:${r.count_share/maxShare*100}%"></i><i style="width:${r.amount_share/maxShare*100}%"></i></div><span class="region-value">${pct(r.count_share)}<br><strong>${pct(r.amount_share)}</strong></span></div>`).join(''):empty();
 const maxYear=Math.max(...data.years.map(r=>r.amount_gbp),1);
 $('#year-chart').innerHTML=data.years.length?data.years.map(r=>`<div class="year-col"><span class="year-value">${moneyShort(r.amount_gbp)}</span><span class="year-count">${num(r.grants)} منحة</span><div class="year-bar" style="height:${Math.max(2,r.amount_gbp/maxYear*80)}%"></div><span class="year-label">${esc(r.label)}</span></div>`).join(''):empty();
 const cohort={core:'Improving Lives في 2018–2024',period:'جميع البرامج في 2018–2024',scope:'جميع البرامج في 2012–2025'}[$('#cohort').value];
 $('#selection-context').textContent=`${cohort} · ${num(k.grants)} منحة · ${num(k.recipients)} جهة · ${money(k.amount_gbp)} التزامات`;
 renderQuality(data);renderRecords(data);
}
function renderQuality(data){const k=data.kpi;
 $('#quality-kpis').innerHTML=kpi(num(k.request_missing),'مبلغ طلب غير منشور','في المجموعة المحددة')+kpi(num(k.award_above_request),'منحة أعلى من الطلب','وسم مراجعة دون تغيير القيم')+kpi(num(k.zero_durations),'مدة مخططة صفرية','المعدل الشهري يبقى غير متاح')+kpi(num(k.national_grants),'منحة بنطاق وطني','النطاق الوطني منفصل');
 $('#quality-chart').innerHTML=data.quality_by_programme.length?data.quality_by_programme.map(r=>{const share=r.request_completeness;return `<div class="simple-row"><div class="simple-top"><span dir="ltr">${esc(r.programme)}</span><strong>${pct(share,0)}</strong></div><div class="simple-track"><i style="width:${share*100}%"></i></div><span class="small-note">${num(r.request_known)} مبلغ طلب منشور من ${num(r.grants)} سجلًا</span></div>`;}).join(''):empty();
}
function renderRecords(data){const records=data.records;const pages=Math.max(1,Math.ceil(records.length/state.pageSize));state.page=Math.min(state.page,pages-1);const slice=records.slice(state.page*state.pageSize,(state.page+1)*state.pageSize);
 $('#records-count').textContent=`${num(records.length)} منحة مطابقة · القيم كما في المصدر بعد التنظيف الموثق`;
 $('#records-table').innerHTML=slice.length?slice.map(r=>`<tr><td title="${esc(r.grant_id)}">${esc(r.recipient_name)}<br><span class="small-note" dir="ltr">${esc(r.grant_id)}</span></td><td dir="ltr">${esc(r.programme)}</td><td>${esc(nameRegion(r.beneficiary_region))}</td><td dir="ltr">${esc(r.award_date)}</td><td class="number">${num(r.amount_awarded_gbp,2)}</td><td class="number">${r.amount_applied_gbp===null?'غير منشور':num(r.amount_applied_gbp,2)}</td><td class="number">${num(r.duration_months)}</td></tr>`).join(''):`<tr><td colspan="7">${empty()}</td></tr>`;
 $('#page-info').textContent=`صفحة ${state.page+1} من ${pages}`;$('#page-prev').disabled=state.page===0;$('#page-next').disabled=state.page===pages-1;
}
function renderComparison(metadata,data){const story=Object.fromEntries(metadata.story.map(r=>[r.cohort,r]));const tiles=[['all_programmes','جميع البرامج في الفترة نفسها'],['without_county','بعد فصل برنامج County'],['core','داخل Improving Lives']];
 $('#comparison-story').innerHTML=tiles.map(([key,label],i)=>{const r=story[key];return `<article class="comparison-tile ${i===2?'primary':''}"><div class="big">${pct(r.south_east_share)}</div><h3>${label}</h3><p>${r.south_east_grants} من ${r.grants} منحة في South East</p></article>`;}).join('');
 const max=Math.max(...data.programmes.map(r=>r.grants),1);$('#programme-chart').innerHTML=[...data.programmes].sort((a,b)=>b.grants-a.grants).map(r=>`<div class="simple-row"><div class="simple-top"><span dir="ltr">${esc(r.label)}</span><strong>${r.grants}</strong></div><div class="simple-track"><i style="width:${r.grants/max*100}%"></i></div></div>`).join('');
}
function renderScenario(data){state.scenario=data;
 $('#scenario-kpis').innerHTML=kpi(moneyShort(data.budget_gbp),'ميزانية المحفظة الثابتة',money(data.budget_gbp))+kpi(money(data.redistributed_gbp,2),'مخصصات تتغير افتراضيًا','داخل الميزانية نفسها')+kpi(money(data.budget_difference_gbp,2),'فرق مجموع الميزانية','محفوظة بالبنسات')+kpi(moneyShort(data.national_gbp),'مخصص National الثابت','التغير £0.00');
 $('#scenario-blend').textContent=data.alpha?`${100-data.alpha}% مبلغ تاريخي + ${data.alpha}% حصة عدد`:'التوزيع التاريخي دون مزج';
 const max=Math.max(...data.regions.map(r=>Math.abs(r.delta_gbp)),1);
 $('#scenario-chart').innerHTML=data.regions.map(r=>`<div class="scenario-row"><span title="${esc(r.region)}">${esc(nameRegion(r.region))}</span><div class="scenario-track"><div class="negative-side">${r.delta_gbp<0?`<i style="width:${Math.abs(r.delta_gbp)/max*100}%"></i>`:''}</div><div class="positive-side">${r.delta_gbp>0?`<i style="width:${Math.abs(r.delta_gbp)/max*100}%"></i>`:''}</div></div><span class="scenario-number ${r.delta_gbp>0?'pos':r.delta_gbp<0?'neg':''}">${r.delta_gbp>0?'+':''}${money(r.delta_gbp,2)}</span></div>`).join('');
 $('#scenario-table').innerHTML=data.regions.map(r=>`<tr><td>${esc(nameRegion(r.region))}</td><td class="number">${num(r.grants)}</td><td class="number">${num(r.baseline_gbp,2)}</td><td class="number">${num(r.scenario_gbp,2)}</td><td class="number ${r.delta_gbp>0?'pos':r.delta_gbp<0?'neg':''}">${r.delta_gbp>0?'+':''}${num(r.delta_gbp,2)}</td><td class="number">${r.delta_pct>0?'+':''}${num(r.delta_pct,2)}%</td></tr>`).join('');
 $$('[data-alpha]').forEach(b=>b.classList.toggle('selected',Number(b.dataset.alpha)===data.alpha));
}
async function refresh(){if(!state.ready)return;const revision=++state.revision;document.body.classList.add('busy');try{const d=await rpc({action:'overview',filters:readFilters()});if(revision!==state.revision)return;state.data=d;state.page=0;renderOverview(d);$('#engine-state').textContent='اللوحة جاهزة للتفاعل · نسخة المصدر محفوظة حتى يوليو 2025';$('#engine-state').className='engine-state ready';}catch(e){showError('تعذر تطبيق التصفية. راجع نطاق السنوات أو أعد الضبط.');}finally{if(revision===state.revision)document.body.classList.remove('busy');}}
function navigate(view){state.view=view;$$('.view').forEach(v=>v.classList.toggle('active',v.id==='view-'+view));$$('.nav').forEach(n=>n.classList.toggle('active',n.dataset.view===view));$('#view-title').textContent=titles[view][0];$('#view-description').textContent=titles[view][1];$('#filters').hidden=!['overview','quality','records'].includes(view);$('#selection-context').hidden=!['overview','quality','records'].includes(view);history.replaceState(null,'','#'+view);window.scrollTo({top:0,behavior:'instant'});}
function showError(text){const e=$('#engine-state');e.textContent=text;e.className='engine-state error';}
function download(text,name){const blob=new Blob([text],{type:'text/csv;charset=utf-8'});const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
function reset(){ $('#cohort').value='core';$('#programme').value='all';$('#region').value='all';$('#classification').value='all';$('#year-min').value='2018';$('#year-max').value='2024';$('#record-search').value='';refresh();}
async function init(){
 $$('button,select,input').forEach(x=>x.disabled=true);
 for(let y=2012;y<=2025;y++){for(const s of ['#year-min','#year-max']){const o=document.createElement('option');o.value=y;o.textContent=y;$(s).append(o);}}
 $('#year-min').value='2018';$('#year-max').value='2024';
 worker=new Worker('worker.mjs',{type:'module'});worker.onmessage=({data})=>{const p=pending.get(data.id);if(!p)return;clearTimeout(p.timer);pending.delete(data.id);data.error?p.reject(Error(data.error)):p.resolve(data.result);};
 worker.onerror=()=>showError('تعذر تشغيل اللوحة التفاعلية. افتح الرابط مجددًا أو استخدم نسخة التشغيل المحلية.');
 try{const metadata=await rpc({action:'metadata'});for(const [field,values] of [['#programme',metadata.programmes],['#region',metadata.regions],['#classification',metadata.classifications]]){for(const v of values){const o=document.createElement('option');o.value=v;o.textContent=field==='#region'?nameRegion(v):v;$(field).append(o);}}
  const [data,period,sim]=await Promise.all([rpc({action:'overview',filters:readFilters()}),rpc({action:'overview',filters:{cohort:'period'}}),rpc({action:'scenario',alpha:20})]);
  state.ready=true;state.data=data;renderOverview(data);renderComparison(metadata,period);renderScenario(sim);$$('button,select,input').forEach(x=>x.disabled=false);renderRecords(data);
  $('#engine-state').textContent='اللوحة جاهزة للتفاعل · نسخة المصدر محفوظة حتى يوليو 2025';$('#engine-state').className='engine-state ready';
  const first=location.hash.slice(1);navigate(titles[first]?first:'overview');
 }catch(e){showError('تعذر تجهيز التحليل التفاعلي. أعد فتح الصفحة، أو شغّل النسخة المحلية المرفقة.');}
}
$$('[data-view]').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.view)));
$$('[data-go]').forEach(b=>b.addEventListener('click',()=>navigate(b.dataset.go)));
$$('#filters select').forEach(s=>s.addEventListener('change',()=>{if(s.id==='cohort'){const scope=s.value==='scope';$('#year-min').value=scope?'2012':'2018';$('#year-max').value=scope?'2025':'2024';$('#programme').value='all';$('#region').value='all';$('#classification').value='all';$('#record-search').value='';}refresh();}));
$('#reset').addEventListener('click',reset);
$$('[data-alpha]').forEach(b=>b.addEventListener('click',async()=>{if(!state.ready)return;state.alpha=Number(b.dataset.alpha);try{renderScenario(await rpc({action:'scenario',alpha:state.alpha}));}catch(e){showError('تعذر حساب السيناريو. أعد اختيار النسبة.');}}));
let searchTimer;$('#record-search').addEventListener('input',()=>{clearTimeout(searchTimer);searchTimer=setTimeout(refresh,180);});
$('#page-prev').addEventListener('click',()=>{if(state.page>0){state.page--;renderRecords(state.data);}});$('#page-next').addEventListener('click',()=>{state.page++;renderRecords(state.data);});
$('#export-records').addEventListener('click',async()=>{const r=await rpc({action:'export',filters:readFilters()});download(r.csv,'athar-filtered-grants.csv');});
$('#export-scenario').addEventListener('click',async()=>{const r=await rpc({action:'export_scenario',alpha:state.alpha});download(r.csv,`athar-scenario-${state.alpha}.csv`);});
init();
