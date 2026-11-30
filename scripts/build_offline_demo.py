"""Create a self-contained interactive HTML viewer from executed results."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
from plotly.offline import get_plotlyjs
from sklearn.metrics import roc_curve, precision_recall_curve

parser=argparse.ArgumentParser()
parser.add_argument('--run',default='results/demo')
parser.add_argument('--out',default='EvoX_DDoS_Offline_Demo.html')
args=parser.parse_args()
run=Path(args.run)
summary=json.loads((run/'summary.json').read_text())
data={'summary':summary,'scenarios':{}}
for scenario in summary['classification']:
    p=pd.read_parquet(run/f'{scenario}_predictions.parquet')
    w=pd.read_csv(run/f'{scenario}_windows.csv')
    fpr,tpr,_=roc_curve(p.label,p.prob_attack)
    precision,recall,_=precision_recall_curve(p.label,p.prob_attack)
    data['scenarios'][scenario]={
        'windows':json.loads(w.to_json(orient='records')),
        'samples':json.loads(p.iloc[::max(1,len(p)//1000)].to_json(orient='records')),
        'local':json.loads(p.head(20).to_json(orient='records')),
        'importance':{f:float(p['shap__'+f].abs().mean()) for f in summary['features']},
        'roc':{'x':fpr.tolist(),'y':tpr.tolist()},'pr':{'x':recall.tolist(),'y':precision.tolist()}}
html=r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EvoX-DDoS | Offline demonstration</title><style>
*{box-sizing:border-box}body{margin:0;background:#f2f5fa;color:#17304a;font:15px/1.55 system-ui,-apple-system,sans-serif}
header{background:#10283f;color:white;padding:28px max(5vw,24px) 34px}header small{color:#8bced1;letter-spacing:.16em;font-size:11px;font-weight:700}
h1{font-size:34px;letter-spacing:-.04em;margin:6px 0}header p{max-width:780px;color:#bfcddd;margin:8px 0}
main{max-width:1280px;margin:auto;padding:26px 30px 50px}.notice{background:#fff4d9;color:#704f19;border-left:4px solid #e4ac43;border-radius:5px;padding:13px 18px;margin:0 0 22px}
.toolbar{display:flex;align-items:center;justify-content:space-between;gap:18px;margin-bottom:22px}select,button,input{font:inherit}select{border:1px solid #ccd6e2;border-radius:7px;background:white;padding:9px 12px;color:#17304a}
nav{display:flex;gap:5px;flex-wrap:wrap;margin:0 0 23px}nav button{border:0;padding:10px 13px;background:transparent;border-radius:7px;cursor:pointer;color:#64778b;font-weight:600}nav button.active{background:#117e88;color:white}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:17px;margin-bottom:22px}.card,.panel{background:white;border:1px solid #e0e7ef;border-radius:12px;padding:20px;box-shadow:0 3px 9px #12233b03}.card span{font-size:12px;color:#687e92;display:block}.card strong{display:block;font-size:29px;letter-spacing:-.04em;margin-top:6px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:22px}.panel{margin-bottom:22px;min-width:0}.panel h2{font-size:18px;margin:0 0 4px}.muted{font-size:13px;color:#708294}.chart{height:340px}.widechart{height:390px}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:10px;border-bottom:1px solid #e4ebf1}th{color:#61788d;font-size:11px;text-transform:uppercase}.scroll{overflow:auto}.pill{display:inline-block;background:#e3f2ef;color:#176c65;border-radius:20px;font-size:11px;padding:4px 10px}.warn{background:#fff0cf;color:#856124}footer{margin-top:30px;border-top:1px solid #dfe6ef;padding-top:18px;font-size:12px;color:#6c7e91}#localPicker{margin:12px 0}
@media(max-width:800px){main{padding:20px}.cards{grid-template-columns:1fr 1fr}.grid{grid-template-columns:1fr}.toolbar{align-items:flex-start;flex-direction:column}h1{font-size:29px}header{padding:24px}.card strong{font-size:25px}}
</style><script>__PLOTLY__</script></head><body>
<header><small>RESEARCH SOFTWARE / EXECUTED DEMONSTRATION</small><h1>EvoX-DDoS</h1><p>Explore attack predictions, uncertainty, explanations and model reliability across four generated traffic scenarios.</p></header>
<main><div class="notice"><b>SUPPLIED DATA EXPLORATORY RESULTS.</b> Windows are shuffled simulations; capture independence and chronology are unverified. This offline viewer displays saved experiment outputs; it does not train or run a detector.</div>
<div class="toolbar"><div><b>Experiment explorer</b><div class="muted">35,872 generated flows · CPU run · independent calibration stages</div></div><label>Scenario &nbsp;<select id="scenario" aria-label="Evaluation scenario"></select></label></div>
<nav id="tabs"></nav><div id="cards" class="cards"></div><div id="content"></div>
<footer>Classification is per flow. Reliability status is per complete capture-local window. Risk and trust are indices, not probabilities of correctness. No account, API key or external network request is required. The full Python project contains the Streamlit application, inference pipeline and reproducible outputs.</footer></main>
<script>
const data=__DATA__;
const titles=['Overview','Classification','Uncertainty','Novelty','SHAP','CCRED','Joint risk','Experiments'];
let selectedPage='Overview';const cfg={responsive:true,displaylogo:false};
const label=s=>s.replace('test_','').replaceAll('_',' ');
const num=v=>v==null?'N/A':Number(v).toFixed(3);const pct=v=>v==null?'N/A':(100*v).toFixed(1)+'%';
const panel=(id,title,note='')=>`<section class="panel"><h2>${title}</h2><div class="muted">${note}</div><div class="chart" id="${id}"></div></section>`;
function chart(id,traces,layout={}){Plotly.newPlot(id,traces,{margin:{t:24,r:24,b:62,l:62},paper_bgcolor:'white',plot_bgcolor:'white',font:{family:'system-ui',color:'#476077',size:12},colorway:['#137f89','#cf5868','#6b77bd','#d7a747'],...layout},cfg)}
function table(headers,rows){return '<div class="scroll"><table><thead><tr>'+headers.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
function risk(w){let t=data.summary.thresholds.evox_ccred;chart('risk',[{x:w.map((_,i)=>i),y:w.map(x=>x.risk),type:'scatter',mode:'lines+markers',marker:{size:5},name:'Risk index'}],{yaxis:{range:[0,1.04],title:{text:'Risk index'}},xaxis:{title:{text:'Window in evaluation order'}},shapes:['warning','escalation'].filter(k=>t[k]!=null).map(k=>({type:'line',x0:0,x1:1,xref:'paper',y0:t[k],y1:t[k],line:{color:k==='warning'?'#d7a747':'#cf5868',dash:'dash',width:1.5}}))})}
function render(){
 const scenario=document.getElementById('scenario').value,s=data.scenarios[scenario],m=data.summary.classification[scenario],w=s.windows,full=data.summary.monitoring[scenario].evox_ccred;
 document.querySelectorAll('#tabs button').forEach(b=>b.className=b.textContent===selectedPage?'active':'');
 document.getElementById('cards').innerHTML=[['Evaluated flows',m.n.toLocaleString()],['Classification F1',num(m.f1)],['Escalated windows',w.filter(x=>x.status==='Escalate').length+' / '+w.length],['Conformal coverage',pct(m.conformal_coverage)]].map(([a,b])=>`<div class="card"><span>${a}</span><strong>${b}</strong></div>`).join('');
 const c=document.getElementById('content');
 if(selectedPage==='Overview'||selectedPage==='Joint risk'){
  c.innerHTML=panel('risk','Reliability across windows','Dashed lines show warning and escalation thresholds. Evaluation order is not verified capture time.')+'<section class="panel"><h2>Window outcomes</h2>'+table(['Capture','Window','Risk','Status'],w.slice(0,selectedPage==='Joint risk'?w.length:8).map(x=>[x.capture_id,x.window_index,num(x.risk),'<span class="pill '+(x.status==='Normal'?'':'warn')+'">'+x.status+'</span>']))+'</section>';
  risk(w);
 }else if(selectedPage==='Classification'){
  c.innerHTML='<div class="grid">'+panel('cm','Confusion matrix')+panel('roc','ROC curve')+'</div>'+panel('pr','Precision and recall');
  chart('cm',[{z:m.confusion_matrix,x:['Benign','DDoS'],y:['Benign','DDoS'],type:'heatmap',colorscale:'Blues',showscale:false,text:m.confusion_matrix,texttemplate:'%{text}'}],{xaxis:{title:{text:'Predicted'}},yaxis:{title:{text:'True'},autorange:'reversed'}});
  chart('roc',[{...s.roc,type:'scatter',mode:'lines'}],{xaxis:{title:{text:'False positive rate'}},yaxis:{title:{text:'True positive rate'}}});
  chart('pr',[{...s.pr,type:'scatter',mode:'lines'}],{xaxis:{title:{text:'Recall'}},yaxis:{title:{text:'Precision'},range:[0,1.03]}});
 }else if(selectedPage==='Uncertainty'||selectedPage==='Novelty'){
  const key=selectedPage==='Uncertainty'?'U':'N';
  c.innerHTML='<div class="grid">'+panel('hist',key==='U'?'Conformal uncertainty':'Novelty distance','Deterministic sample of approximately 1,000 flows for display')+panel('win','Window means')+'</div><section class="panel"><h2>Interpretation</h2><p>'+ (key==='U'?'U is one minus the largest candidate-label conformal p-value. Prediction sets use an independent calibration split; empirical coverage can fall under shift.':'N is the mean distance to five training-reference neighbors in standardized feature space. Novelty indicates unfamiliarity, not necessarily maliciousness or model error.')+'</p></section>';
  chart('hist',[{x:s.samples.map(x=>x[key]),type:'histogram',nbinsx:40}],{xaxis:{title:{text:key}}});
  chart('win',[{y:w.map(x=>x[key]),type:'scatter',mode:'lines'}],{xaxis:{title:{text:'Evaluation window'}},yaxis:{title:{text:key}}});
 }else if(selectedPage==='SHAP'){
  c.innerHTML='<div class="grid">'+panel('global','Global explanations','Mean absolute contribution in raw log-odds')+'<section class="panel"><h2>Local explanation</h2><label>Flow <select id="localPicker"></select></label><div class="chart" id="local"></div><div class="muted" id="localInfo"></div></section></div>';
  const entries=Object.entries(s.importance).sort((a,b)=>a[1]-b[1]);chart('global',[{x:entries.map(x=>x[1]),y:entries.map(x=>x[0]),type:'bar',orientation:'h'}],{margin:{t:18,b:40,r:20,l:190}});
  const picker=document.getElementById('localPicker');picker.innerHTML=s.local.map((x,i)=>`<option value="${i}">${x.row_id}</option>`).join('');
  const update=()=>{const row=s.local[Number(picker.value)],entries=data.summary.features.map(f=>[f,row['shap__'+f]]).sort((a,b)=>a[1]-b[1]);chart('local',[{x:entries.map(x=>x[1]),y:entries.map(x=>x[0]),type:'bar',orientation:'h',marker:{color:entries.map(x=>x[1]<0?'#cf5868':'#137f89')}}],{margin:{t:18,b:40,r:20,l:190}});document.getElementById('localInfo').textContent=`Attack probability ${num(row.prob_attack)} · raw margin ${num(row.raw_margin)} · bias ${num(row.shap_bias)}`};picker.onchange=update;update();
 }else if(selectedPage==='CCRED'){
  c.innerHTML=panel('drift','Explanation drift comparisons','Raw SHAP, class-conditioned SHAP and residual explanation drift')+'<section class="panel"><h2>Residual explanation monitoring</h2><p>Separate reference splits fit expected explanations and measure residual distributions. Distances use fixed equal class weights and standardized marginal Wasserstein comparisons. Windows with too few predictions from either class remain unscored.</p></section>';
  chart('drift',['raw_shap','class_shap','ccred'].map(key=>({y:w.map(x=>x[key]),name:key,type:'scatter',mode:'lines'})),{yaxis:{title:{text:'Distribution distance'}},xaxis:{title:{text:'Evaluation window'}}});
 }else{
  const rows=Object.entries(data.summary.monitoring[scenario]);
  c.innerHTML=panel('baselines','Nine monitoring baselines','An increased alert rate does not necessarily mean better degradation detection.')+'<section class="panel"><h2>Comparisons</h2>'+table(['Method','Availability','Escalation rate','Events detected','Error capture'],rows.map(([k,v])=>[k,pct(v.availability),pct(v.alert_rate),v.events_detected+' / '+v.events,pct(v.high_confidence_error_capture)]))+'</section><section class="panel"><h2>Research status</h2>'+table(['Experiment','Status'],Object.entries(data.summary.experiments))+'</section>';
  chart('baselines',[{x:rows.map(x=>x[0]),y:rows.map(x=>x[1].alert_rate),type:'bar'}],{xaxis:{tickangle:-25},yaxis:{title:{text:'Eligible windows escalated'},range:[0,1.05]},margin:{t:20,l:65,r:20,b:115}});
 }
}
document.getElementById('scenario').innerHTML=Object.keys(data.scenarios).map(s=>`<option value="${s}">${label(s)}</option>`).join('');
document.getElementById('scenario').onchange=render;
document.getElementById('tabs').innerHTML=titles.map(t=>`<button type="button">${t}</button>`).join('');
document.querySelectorAll('#tabs button').forEach(b=>b.onclick=()=>{selectedPage=b.textContent;render()});render();
</script></body></html>'''
if summary['source'] == 'synthetic':
    html = html.replace('<b>SUPPLIED DATA EXPLORATORY RESULTS.</b> Windows are shuffled simulations; capture independence and chronology are unverified.', '<b>DEMO / SYNTHETIC.</b> Generated verification flows, not authentic traffic results.')
Path(args.out).write_text(html.replace('__PLOTLY__',get_plotlyjs()).replace('__DATA__',json.dumps(data,separators=(',',':')).replace('</','<\\/')),encoding='utf-8')
print(f'Created {args.out}')
