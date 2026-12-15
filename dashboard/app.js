'use strict';
const D=JSON.parse(document.getElementById('factory-data').textContent),T=D.tables;
const $=id=>document.getElementById(id);
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const num=v=>v==null?'—':Number(v).toLocaleString('en-US',{maximumFractionDigits:0});
const dec=(v,n=2)=>v==null?'—':Number(v).toFixed(n);
const pct=v=>v==null?'—':dec(v,1)+'%';
const ratio=(a,b)=>b===0?null:a/b*100;
const money=v=>v==null?'—':'$'+(v/100).toLocaleString('en-US',{maximumFractionDigits:0});
const compact=v=>v==null?'—':v>=1e8?'$'+(v/1e8).toFixed(2)+'M':v>=1e5?'$'+(v/1e5).toFixed(1)+'K':money(v);
const month=s=>s?new Intl.DateTimeFormat('en-US',{month:'short',year:'numeric',timeZone:'UTC'}).format(new Date(s+'T00:00:00Z')):'—';
const sum=(rows,k)=>rows.reduce((a,r)=>a+Number(r[k]||0),0);
const names=Object.fromEntries(T.station_year.map(r=>[r.station_id,r.station_name]));
const skuName=s=>s.replace('WP-','');
const policyName={fixed_80:'Fixed 80/day',fixed_88:'Fixed 88/day',net_forecast:'Adaptive • no buffer',net_q80:'Adaptive • q80',net_q90:'Adaptive • q90',unbuffered:'Unbuffered',residual_q80:'q80 buffer',residual_q90:'q90 buffer'};
const modelName={fixed_plan_reference:'Fixed plan reference',expanding_mean:'Expanding average',moving_average_4:'4-week moving average',last_week:'Last week',exponential_smoothing:'Exponential smoothing',prevalence:'Prevalence baseline',age_only:'Age-only logistic',condition_logistic:'Condition logistic',condition_forest:'Condition forest'};
const scenarios=[...new Set(D.reliability.results.map(r=>r.scenario_id))];
const titleCase=s=>s.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
let state={view:'overview',opMonth:'all',opStation:'all',financeMonth:'all',dueMonth:'all',customer:'all',serviceSku:'all',study:'service',forecastSku:'all',inventoryPolicy:'net_q90',penalty:'500',reliabilityScenario:scenarios.find(x=>x==='degradation')||scenarios[0]};
let exportRows=[];
const meta={
 overview:['Plant overview','Annual baseline · January–December 2025'],
 operations:['Production & quality','Annual baseline · local plant calendar and equipment performance'],
 service:['Customer service','Annual baseline · orders grouped by promised delivery month; status at 31 Dec 2025'],
 finance:['Manufacturing finance','Annual baseline · dispatch-based management accounting'],
 planning:['Planning studies','Independent synthetic counterfactual and held-out planning studies'],
 reliability:['Predictive maintenance','Independent held-out synthetic reliability experiment · not connected to plant history'],
 lineage:['Data & methodology','Validated data lineage, provenance and reproducibility']
};
function kpi(label,value,detail,emphasis=false){return '<article class="kpi'+(emphasis?' emphasis':'')+'"><div class="label">'+esc(label)+'</div><div class="val">'+esc(value)+'</div><div class="detail">'+esc(detail)+'</div></article>'}
function kpis(cards){return '<div class="kpis">'+cards.map(c=>kpi(...c)).join('')+'</div>'}
function panel(title,description,body){return '<article class="panel"><h2>'+esc(title)+'</h2><p class="desc">'+esc(description)+'</p>'+body+'</article>'}
function callout(label,content,info=false){return '<div class="callout'+(info?' info':'')+'"><strong>'+esc(label)+'</strong> '+esc(content)+'</div>'}
function table(headers,rows,highlight=-1){return '<div class="table-wrap"><table><thead><tr>'+headers.map(h=>'<th scope="col">'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,i)=>'<tr'+(i===highlight?' class="hi"':'')+'>'+r.map((x,j)=>j===0?'<th scope="row" style="background:transparent">'+esc(x)+'</th>':'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
function bars(rows,max=null,formatter=num){max=max||Math.max(1,...rows.map(r=>Number(r.value)||0));return '<div class="bar-list">'+rows.map(r=>'<div class="bar-row"><span class="bar-label">'+esc(r.label)+'</span><div class="bar-track" aria-hidden="true"><div class="bar-fill '+(r.color||'')+'" style="width:'+Math.max(0,Math.min(100,(r.value||0)/max*100))+'%"></div></div><span class="bar-value">'+esc(formatter(r.value))+'</span></div>').join('')+'</div>'}
function pairs(rows,label,a,b,aName,bName,format=num){let max=Math.max(1,...rows.flatMap(r=>[r[a],r[b]]));return '<div class="legend"><span><i class="swatch blue"></i>'+esc(aName)+'</span><span><i class="swatch"></i>'+esc(bName)+'</span></div><div class="group-bars">'+rows.map(r=>'<div class="group-row"><span>'+esc(label(r))+'</span><div class="pair" aria-hidden="true"><div class="bar-track"><div class="bar-fill secondary" style="width:'+r[a]/max*100+'%"></div></div><div class="bar-track"><div class="bar-fill" style="width:'+r[b]/max*100+'%"></div></div></div><span class="values">'+esc(format(r[a]))+' / '+esc(format(r[b]))+'</span></div>').join('')+'</div>'}
function selectControl(label,key,options){return '<div class="control"><label for="'+key+'">'+esc(label)+'</label><select id="'+key+'" data-filter="'+key+'">'+options.map(([v,l])=>'<option value="'+esc(v)+'"'+(state[key]===v?' selected':'')+'>'+esc(l)+'</option>').join('')+'</select></div>'}
const monthOptions=[['all','Full year'],...T.monthly.map(r=>[r.report_month,month(r.report_month)])];
function segment(key,opts){return '<div class="seg" role="group" aria-label="Planning study">'+opts.map(([v,l])=>'<button type="button" data-seg="'+key+'" data-value="'+v+'" aria-pressed="'+(v===state[key])+'">'+esc(l)+'</button>').join('')+'</div>'}
function grouped(rows,key,fields){const out={};rows.forEach(r=>{let x=out[r[key]]??={ [key]:r[key] };fields.forEach(k=>x[k]=(x[k]||0)+Number(r[k]||0))});return Object.values(out).sort((a,b)=>String(a[key]).localeCompare(String(b[key])))}
function monthSlice(rows,key,value){return value==='all'?rows:rows.filter(r=>r[key]===value)}
function overview(){
 const A=D.totals,S=D.due;
 exportRows=T.monthly;
 return kpis([
 ['Units released',num(A.released_units),num(A.started_units)+' started · '+num(A.scrapped_units)+' scrap',true],
 ['Dispatch fill rate',pct(ratio(S.shipped_units,S.ordered_units)),num(S.shipped_units)+' / '+num(S.ordered_units)+' ordered units'],
 ['Delivery OTIF',pct(ratio(S.otif_lines,S.matured_lines)),num(S.otif_lines)+' / '+num(S.matured_lines)+' matured lines'],
 ['Dispatch revenue',compact(A.revenue_cents),compact(A.modeled_plant_operating_surplus_cents)+' modeled plant surplus']])
 +'<div class="grid2">'+panel('Monthly production','2025 local calendar months · starts versus released units',pairs(T.monthly,r=>month(r.report_month).slice(0,3),'started_units','released_units','Starts','Released'))+panel('Station OEE','Annual OEE = first-pass ideal minutes / planned minutes',bars([...T.station_year].sort((a,b)=>a.oee-b.oee).map(r=>({label:r.station_name,value:r.oee*100,color:r.oee<.7?'warn':''})),100,pct))+'</div>'
 +callout('Service gap.','High dispatch fill is not the same as on-time delivery. Only 412 of 1,548 matured order lines arrived on time and in full. Inspect customer service and the separate planning experiments.',true)
 +panel('Monthly plant performance','Flows sum over months; closing WIP and finished goods are period-end snapshots.',table(['Month','Planned','Started','Released','Scrap','Shipped','Revenue','Modeled surplus'],T.monthly.map(r=>[month(r.report_month),num(r.planned_units),num(r.started_units),num(r.released_units),num(r.scrapped_units),num(r.shipped_units),money(r.revenue_cents),money(r.modeled_plant_operating_surplus_cents)])));
}
function operations(){
 let m=monthSlice(T.monthly,'report_month',state.opMonth), st=monthSlice(T.station_month,'report_month',state.opMonth), period=state.opMonth==='all'?'2025 annual':month(state.opMonth);
 if(state.opStation!=='all')st=st.filter(r=>r.station_id===state.opStation);
 const station=grouped(st,'station_id',['planned_minutes','run_minutes','down_minutes','maintenance_minutes','ideal_minutes','first_pass_ideal_minutes']).map(r=>({...r,oee:ratio(r.first_pass_ideal_minutes,r.planned_minutes),availability:ratio(r.run_minutes,r.planned_minutes),performance:ratio(r.ideal_minutes,r.run_minutes),quality:ratio(r.first_pass_ideal_minutes,r.ideal_minutes)}));
 exportRows=st;
 let flow=state.opMonth==='all'?T.monthly:T.daily.filter(r=>r.local_date.startsWith(state.opMonth.slice(0,7)));
 let quality=T.quality;
 return kpis([['Plant starts',num(sum(m,'started_units')),period+' · plant-wide'],['Plant releases',num(sum(m,'released_units')),num(sum(m,'scrapped_units'))+' scrapped · plant-wide',true],['Selected station OEE',pct(ratio(sum(st,'first_pass_ideal_minutes'),sum(st,'planned_minutes'))),'Weighted by planned minutes'],['Corrective downtime',num(sum(st,'down_minutes')/60)+' h','Selected station scope; not lost units']])
 +'<div class="grid2">'+panel('Production flow','Plant-wide; station filter only applies to equipment performance.',pairs(flow,r=>state.opMonth==='all'?month(r.report_month).slice(0,3):r.local_date.slice(-2),'started_units','released_units','Starts','Released'))+panel('Equipment performance','Selected period; ratios recomputed from summed minutes.',bars(station.map(r=>({label:names[r.station_id]||r.station_id,value:r.oee,color:r.oee<70?'warn':''})),100,pct))+'</div>'
 +panel('Station detail','Do not average OEE percentages across months or stations.',table(['Station','Planned h','Run h','Down h','Maintenance h','Availability','Performance','Quality','OEE'],station.map(r=>[names[r.station_id],num(r.planned_minutes/60),num(r.run_minutes/60),num(r.down_minutes/60),num(r.maintenance_minutes/60),pct(r.availability),pct(r.performance),pct(r.quality),pct(r.oee)])))
 +panel('Product quality · full year','SKU quality is sourced from the annual cohort mart; period and station filters do not apply.',table(['SKU','Started','Released','Scrap','Recovered','First-pass yield'],quality.map(r=>[skuName(r.sku),num(r.started_units),num(r.released_units),num(r.scrapped_units),num(r.recovered_units),pct(r.completed_cohort_first_pass_yield==null?null:r.completed_cohort_first_pass_yield*100)])));
}
function serviceView(){
 let rows=T.service_cohort.filter(r=>(state.dueMonth==='all'||r.due_month===state.dueMonth)&&(state.customer==='all'||r.customer_id===state.customer)&&(state.serviceSku==='all'||r.sku===state.serviceSku));
 let by=grouped(rows,'due_month',['ordered_units','shipped_units','open_units','in_transit_units','matured_lines','otif_lines','order_lines']);
 exportRows=rows;
 let ordered=sum(rows,'ordered_units'),shipped=sum(rows,'shipped_units'),matured=sum(rows,'matured_lines'),otif=sum(rows,'otif_lines');
 return kpis([['Ordered units',num(ordered),'Selected due-date cohorts'],['Dispatch fill',pct(ratio(shipped,ordered)),num(shipped)+' dispatched by year-end',true],['Delivery OTIF',pct(ratio(otif,matured)),num(otif)+' / '+num(matured)+' matured lines'],['Open demand',num(sum(rows,'open_units')),num(sum(rows,'in_transit_units'))+' in transit (dispatched)']])
 +'<div class="grid2">'+panel('Delivery OTIF by due month','Only matured order lines enter this denominator.',bars(by.map(r=>({label:month(r.due_month),value:ratio(r.otif_lines,r.matured_lines)})),100,pct))+panel('Dispatch progress by due month','Status through Dec 31, not a time-of-dispatch revenue series.',bars(by.map(r=>({label:month(r.due_month),value:ratio(r.shipped_units,r.ordered_units),color:'secondary'})),100,pct))+'</div>'
 +callout('Cohort definition.','December orders due after year-end appear in January 2026. They are not matured and should not be scored as late.',true)
 +panel('Selected cohort detail','Order-line delivery metrics and unit dispatch metrics have different denominators.',table(['Due month','Ordered','Dispatched','Open','In transit','Matured lines','OTIF lines','OTIF'],by.map(r=>[month(r.due_month),num(r.ordered_units),num(r.shipped_units),num(r.open_units),num(r.in_transit_units),num(r.matured_lines),num(r.otif_lines),pct(ratio(r.otif_lines,r.matured_lines))])));
}
function finance(){
 let rows=monthSlice(T.monthly,'report_month',state.financeMonth),rev=sum(rows,'revenue_cents'),cogs=sum(rows,'cogs_cents'),sur=sum(rows,'modeled_plant_operating_surplus_cents');
 exportRows=rows;
 return kpis([['Dispatch revenue',compact(rev),'Recognized on modeled dispatch',true],['Cost of goods sold',compact(cogs),'Costs assigned to shipped serials'],['Gross margin',pct(ratio(rev-cogs,rev)),money(rev-cogs)+' gross margin'],['Plant operating surplus',compact(sur),pct(ratio(sur,rev))+' of dispatch revenue']])
 +'<div class="grid2">'+panel('Monthly revenue & COGS','Selected reporting period; integer cents displayed as dollars.',pairs(rows,r=>month(r.report_month).slice(0,3),'revenue_cents','cogs_cents','Revenue','COGS',compact))+panel('Gross-to-surplus bridge','Cost components used to derive modeled plant operating surplus.',table(['Metric','USD'],[['Revenue',money(rev)],['COGS',money(cogs)],['Gross margin',money(rev-cogs)],['Scrap loss',money(sum(rows,'scrap_loss_cents'))],['Period payroll',money(sum(rows,'period_payroll_cents'))],['Unallocated fixed cost',money(sum(rows,'unallocated_fixed_cents'))],['Modeled plant surplus',money(sur)]]))+'</div>'
 +callout('Scope.','Management accounting only. No tax, financing, corporate expenses or actual plant revenue. Annual SKU margins below are not month-filtered.',true)
 +panel('Product gross margin · full year','Gross margin before scrap and period overhead; not SKU net profit.',table(['SKU','Shipped','Revenue','COGS','Gross margin','Margin %'],T.sku_margin.map(r=>[skuName(r.sku),num(r.shipped_units),money(r.revenue_cents),money(r.cogs_cents),money(r.gross_margin_cents),pct(ratio(r.gross_margin_cents,r.revenue_cents))])));
}
function planning(){
 if(state.study==='service'){
   let rows=D.service;exportRows=rows;
   return callout('Annual counterfactual.','Fixed customer orders; three production/replenishment policies on existing modeled equipment. This is a separate annual experiment, not a causal estimate or actual business result.')
   +'<div class="grid2">'+panel('On-time, in-full delivery','Matured order-line OTIF for each annual policy.',bars(rows.map(r=>({label:r.daily_plan+' starts/day',value:r.delivery_otif*100})),100,pct))+panel('Closing inventory value','Raw material + WIP + finished goods; stock value is not an expense.',bars(rows.map(r=>({label:r.daily_plan+' starts/day',value:r.closing_inventory_cents,color:'secondary'})),null,compact))+'</div>'
   +panel('Policy comparison','The highest OTIF is not automatically the right policy.',table(['Daily plan','Shipped','Scrap','OTIF','Open units','Closing FG','Closing inventory','Revenue','Plant surplus'],rows.map(r=>[r.daily_plan,num(r.shipped_units),num(r.scrapped_units),pct(r.delivery_otif*100),num(r.open_demand_units),num(r.closing_fg_units),money(r.closing_inventory_cents),money(r.revenue_cents),money(r.modeled_plant_operating_surplus_cents)])));
 }
 if(state.study==='forecast'){
   const metrics=D.forecast.metrics.filter(r=>r.split==='test');let rows=D.forecast.weekly.filter(r=>state.forecastSku==='all'||r.sku===state.forecastSku);
   exportRows=rows;
   const by=grouped(rows,'week_start',['actual_units','forecast_units']);
   const abs=rows.reduce((a,r)=>a+Math.abs(r.actual_units-r.forecast_units),0);
   return callout('Held-out forecast.','The selected fixed plan reference benefits from the synthetic demand generator being built around that plan. Forecasting study is not a production schedule.')
   +kpis([['Forecast method','Fixed plan','Selected on validation',true],['Test demand',num(sum(rows,'actual_units')),'Selected SKU scope'],['WAPE',pct(ratio(abs,sum(rows,'actual_units'))),'Absolute SKU-week error / demand'],['Test weeks',num(by.length),'Rolling one-week forecasts']])
   +'<div class="grid2">'+panel('Forecast vs. demand','Selected method and SKU scope · actual orders versus planned reference',pairs(by,r=>r.week_start.slice(5),'forecast_units','actual_units','Forecast','Actual'))+panel('All-SKU test model comparison','WAPE, lower is better; SKU filter does not apply.',bars([...metrics].sort((a,b)=>a.wape_pct-b.wape_pct).map(r=>({label:modelName[r.method],value:r.wape_pct,color:r.selected_on_validation?'':'secondary'})),null,v=>dec(v)+'%'))+'</div>'
   +panel('Availability target sensitivity · all SKUs','Unconstrained weekly target coverage, not realized inventory or actual OTIF.',table(['Buffer policy','Covered SKU-weeks','Shortfall target units','Excess target units'],D.forecast.availability.map(r=>[policyName[r.policy],pct(r.coverage_pct),num(r.shortfall_units),num(r.excess_units)])));
 }
 const rows=D.inventory.summary,weekly=D.inventory.weekly.filter(r=>r.policy===state.inventoryPolicy),selected=rows.find(r=>r.policy===state.inventoryPolicy), costs=D.inventory.cost_sensitivity.filter(r=>r.backlog_penalty_cents_per_unit_week===Number(state.penalty));
 exportRows=weekly;
 return callout('Constrained weekly replay.','Includes prior backlog and FG carryover, common assumed capacity and storage, prior-only yields. Same-week unit dispatch is not order-line OTIF. Cost scores use illustrative assumptions.')
 +kpis([['Selected starts',num(selected.allocated_starts),policyName[selected.policy]],['Ending backlog',num(selected.ending_backlog),'After 13 weeks',true],['Ending finished goods',num(selected.ending_fg),'Closing balance'],['Same-week unit dispatch',pct(selected.same_week_unit_dispatch_pct),'New demand only']])
 +'<div class="grid2">'+panel('Backlog & finished stock','Selected policy · end-of-week snapshot; not additive balances.',pairs(weekly,r=>r.week_start.slice(5),'ending_backlog','ending_fg','Backlog','Finished goods'))+panel('Illustrative exposure score','Holding $1/unit-week; selected backlog penalty. Lower score is better; excludes production cost.',bars([...costs].sort((a,b)=>a.total_proxy_cents-b.total_proxy_cents).map(r=>({label:policyName[r.policy],value:r.total_proxy_cents,color:r.policy===state.inventoryPolicy?'':'secondary'})),null,money))+'</div>'
 +panel('All constrained policies','Same 334 opening backlog and 5,214 new demand units.',table(['Policy','Starts','Shipped','Ending backlog','Ending FG','Same-week dispatch','Backlog unit-weeks'],rows.map(r=>[policyName[r.policy],num(r.allocated_starts),num(r.shipped_units),num(r.ending_backlog),num(r.ending_fg),pct(r.same_week_unit_dispatch_pct),num(r.backlog_unit_weeks)]),rows.findIndex(r=>r.policy===state.inventoryPolicy)));
}
function reliability(){
 const rows=D.reliability.results.filter(r=>r.scenario_id===state.reliabilityScenario);exportRows=rows;
 return callout('Research only.','Separate synthetic telemetry histories and chronological tests. The learnable relationship is defined by the generator; no live equipment or deployed model.')
 +'<div class="grid2">'+panel('Held-out discrimination','ROC-AUC measures ranking, not accuracy.',bars(rows.map(r=>({label:modelName[r.model],value:r.test_roc_auc*100})),100,v=>dec(v/100,3)))+panel('Alert policy loss','False alert = 1 cost unit; missed eligible failure = 10. Lower is better.',bars([...rows].sort((a,b)=>a.policy_loss_units-b.policy_loss_units).map(r=>({label:modelName[r.model],value:r.policy_loss_units,color:'secondary'}))))+'</div>'
 +panel('Model evaluation','Policy thresholds selected on validation, then reused on holdout.',table(['Model','AP','ROC-AUC','Brier','Detected / eligible','False alerts','Median lead h','Policy loss'],rows.map(r=>[modelName[r.model],dec(r.test_average_precision,3),dec(r.test_roc_auc,3),dec(r.test_brier,3),num(r.detected_episodes)+' / '+num(r.eligible_failure_episodes),num(r.false_alerts),dec(r.median_lead_operating_hours),num(r.policy_loss_units)])))
 +callout('Interpretation.','Condition-aware models did not consistently improve on the age-only benchmark. The memoryless negative control has near-chance ranking. Describe this as a synthetic research result, not proven field performance.',true);
}
function lineage(){
 const v=D.validation;exportRows=Object.entries(D.sources).map(([key,x])=>({key,...x}));
 return kpis([['Bronze rows',num(v.warehouse_rows),'Mixed grains; not unique events',true],['dbt models',num(v.warehouse_models),'32 silver · 16 gold'],['dbt tests',num(v.warehouse_dbt_tests),'Data quality gates'],['Reconciliation checks',num(v.warehouse_reconciliation_checks),'Cross-layer evidence']])
 +panel('Validated artifacts','The dashboard is a read-only snapshot. Each study retains its source workflow and distinct scope.','<div class="sources">'+Object.values(D.sources).map(x=>'<div class="source"><b>'+esc(x.name)+'</b><a href="https://github.com/vmtl/factoryiq/actions/runs/'+x.run+'" target="_blank" rel="noopener">CI run '+x.run+' ↗</a><p class="desc">Artifact '+x.artifact+'</p></div>').join('')+'</div>')
 +panel('Dashboard integrity checks','Validated at generated build time.',table(['Check','Result'],Object.entries(v.checks).map(([k,val])=>[titleCase(k),val?'Passed':'Failed'])))
 +callout('Data boundary.','All factory history and experiments are generated for a portfolio. No actual equipment, customers, OEM affiliation, proprietary production data or Ghost Warehouse live data. AI-assisted development; personal proficiency must be demonstrated separately.',true)
 +panel('Reproducibility','Build the dashboard from verified artifacts, not hand-entered KPI values.','<p><a href="https://github.com/vmtl/factoryiq/blob/main/docs/DASHBOARD.md" target="_blank" rel="noopener">Dashboard implementation and metric contract ↗</a></p><p style="overflow-wrap:anywhere;color:#64748b;font-size:11px">Warehouse SHA-256: '+esc(v.warehouse_sha256)+'</p>');
}
function render(){
 const [title,sub]=meta[state.view];
 $('page-title').textContent=title;$('subtitle').textContent=sub;
 document.querySelectorAll('[data-view]').forEach(b=>{if(b.dataset.view===state.view)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});
 let controls='';
 if(state.view==='operations')controls=selectControl('Plant period','opMonth',monthOptions)+selectControl('Equipment station','opStation',[['all','All stations'],...T.station_year.map(r=>[r.station_id,r.station_name])]);
 if(state.view==='finance')controls=selectControl('Financial period','financeMonth',monthOptions);
 if(state.view==='service')controls=selectControl('Due month','dueMonth',[['all','All due-date cohorts'],...T.due_month.map(r=>[r.due_month,month(r.due_month)])])+selectControl('Customer','customer',[['all','All customers'],...[...new Set(T.service_cohort.map(r=>r.customer_id))].sort().map(x=>[x,x])])+selectControl('Product','serviceSku',[['all','All products'],...T.quality.map(r=>[r.sku,skuName(r.sku)])]);
 if(state.view==='planning'){controls=segment('study',[['service','Annual service'],['forecast','Forecast backtest'],['inventory','Inventory replay']]);if(state.study==='forecast')controls+=selectControl('Forecast product','forecastSku',[['all','All products'],...T.quality.map(r=>[r.sku,skuName(r.sku)])]);if(state.study==='inventory')controls+=selectControl('Inspect policy','inventoryPolicy',D.inventory.summary.map(r=>[r.policy,policyName[r.policy]]))+selectControl('Backlog penalty','penalty',[200,500,1000,2000].map(x=>[String(x),'$'+x/100+' / unit-week']))}
 if(state.view==='reliability')controls=selectControl('Reliability scenario','reliabilityScenario',scenarios.map(s=>[s,titleCase(s)]));
 $('controls').innerHTML=controls;
 const views={overview,operations,service:serviceView,finance,planning,reliability,lineage};
 $('content').innerHTML=views[state.view]();
 $('export').disabled=exportRows.length===0;
}
function go(view){if(!meta[view])return;state.view=view;location.hash=view;render();}
$('nav').addEventListener('click',e=>{const b=e.target.closest('[data-view]');if(b)go(b.dataset.view)});
$('controls').addEventListener('change',e=>{if(e.target.dataset.filter){state[e.target.dataset.filter]=e.target.value;render();document.getElementById(e.target.dataset.filter)?.focus()}});
$('controls').addEventListener('click',e=>{const b=e.target.closest('[data-seg]');if(b){state[b.dataset.seg]=b.dataset.value;render();document.querySelector('[data-seg="'+b.dataset.seg+'"][data-value="'+b.dataset.value+'"]')?.focus()}});
addEventListener('hashchange',()=>{const v=location.hash.slice(1);if(meta[v]&&v!==state.view){state.view=v;render()}});
$('export').addEventListener('click',()=>{if(!exportRows.length)return;const keys=Object.keys(exportRows[0]);const q=x=>'"'+String(x??'').replaceAll('"','""')+'"';const csv=[keys.map(q).join(','),...exportRows.map(r=>keys.map(k=>q(r[k])).join(','))].join('\r\n');const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='factoryiq-'+state.view+(state.view==='planning'?'-'+state.study:'')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
if(meta[location.hash.slice(1)])state.view=location.hash.slice(1);render();
