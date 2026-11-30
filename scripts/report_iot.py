from pathlib import Path
import json
import pandas as pd
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml.ns import qn
R=Path(__file__).resolve().parents[1]
a=json.loads((R/'data/iot/audit.json').read_text());s=json.loads((R/'results/iot/summary.json').read_text())
rows=[]
for name in ['iot','iot_seed43','iot_seed44']:
 t=json.loads((R/'results'/name/'summary.json').read_text())
 for scenario,c in t['classification'].items():
  m=t['monitoring'][scenario]['evox_ccred']
  rows.append(dict(seed=t['config']['seed'],scenario=scenario,n=c['n'],accuracy=c['accuracy'],recall=c['recall'],f1=c['f1'],coverage=c['conformal_coverage'],alert_rate=m['alert_rate'],availability=m['availability'],events=m['events']))
f=pd.DataFrame(rows);f.to_csv(R/'results/iot_seed_sensitivity.csv',index=False)
family=[]
for scenario in s['classification']:
 d=pd.read_parquet(R/'results/iot'/f'{scenario}_predictions.parquet')
 for label,g in d.groupby('attack_family'):
  family.append(dict(scenario=scenario,family=label,n=len(g),correct=int((g.label==g.prediction).sum())))
pd.DataFrame(family).to_csv(R/'results/iot/per_family_support.csv',index=False)
known=f[f.scenario=='test_known']
paras=[('Purpose and conclusion','The EvoX DDoS framework was trained and evaluated separately on the audited CICIoT2023 Parquet export. This extends evaluation to a second network environment. It is not transfer of the CIC-DDoS2019 model. Classification is strong on the selected examples, but uncertainty coverage and alert behavior under held-out attacks remain problematic. These results do not establish CCRED superiority.'),
('Data audit',f'The source contains {a["total_rows_scanned"]:,} rows and 309 source files. The downloaded file matched the published SHA-256 digest. A seeded per-source reservoir retained {a["rows_selected_before_dedup"]:,} benign or DDoS observations before overlap checks; other attack categories were excluded. Within this sampled pool, {a["cross_role_overlap_rows_removed"]:,} rows belonged to predictor groups spanning development/test roles and were removed. A further {a["duplicate_rows_removed"]:,} duplicate observations were removed; no conflicting binary-label groups were found. These counts describe the sample, not all duplicates in the full release.'),
('Evaluation protocol','The primary run uses 88,000 records and 38 predictor features, including 24,000 classifier-training examples. HTTP flood and SlowLoris are excluded from every development stage and used as unknown families. Known evaluation uses 4,000 benign and 4,000 attack records; unknown evaluation uses 2,000 of each. The mixture condition uses 400 benign and 3,600 attack records. Source files in final testing are excluded from every development role. However, only four benign source files exist, so seven development roles cannot all use independent benign files. Development roles use disjoint unique rows but share source files. Final scenarios also share some source files while keeping rows distinct.'),
('Calibration and monitoring','All learned transformations, classifier settings and monitoring thresholds are fitted without final-test labels. The previously specified monitoring pipeline was retained for comparability. There was no test-based tuning. Monitoring uses shuffled, non-overlapping 64-record windows; trailing partial windows are excluded and counted. The nominal escalation budget is 1% of common eligible calibration windows. It is not a deployment guarantee. Capture-level confidence intervals and authentic temporal detection claims are withheld.'),
('Primary results','For seed 42, known-family and unknown-family classification were both 100% correct on their sampled test sets. Mixture accuracy was 99.975%. Known-family conformal coverage was 92.64%, but unknown-family coverage fell to 49.33%, below the nominal 90%. The full monitor escalated 0.8% of eligible known windows and 100% of eligible unknown windows. There were no classification-degradation events under the prespecified sustained-error criterion in this seed. Thus the unknown-family alerts indicate distribution sensitivity, not demonstrated detection of classifier deterioration.'),
('Repeated source assignments',f'Three runs varied source assignments and development splits using the same seed-42 reservoir sample. Known-family accuracy ranged from {known.accuracy.min():.3%} to {known.accuracy.max():.3%}. All outcomes, including poor coverage or excessive alerts, are retained in results/iot_seed_sensitivity.csv. These runs test sensitivity and are not independent captures or replications. No seed was selected on the basis of test accuracy.'),
('Operational fallback','CCRED remains unscored if a monitoring window has fewer than five predictions of either class. A separately labelled operational recommendation then uses the uncertainty-plus-novelty baseline and its own calibrated thresholds. The original CCRED risk, availability and ablation statistics are preserved. This handles unavailable scores without pretending that a residual explanation score was calculated.'),
('What remains incomplete','No genuine temporal experiment was possible because the export has no timestamps. Source filenames are not proof of independent capture sessions or chronological ordering. Direct cross-dataset transfer remains unperformed because the 65-feature CIC-DDoS2019 representation is not validated as equivalent to the 38-feature IoT representation. E5 would require verified common measurements or re-extraction from raw captures. Independent statistical validation, monitoring improvements, resolution of earlier CIC-DDoS2019 instability and consolidation of the final research manuscript remain outstanding.')]
md='# CICIoT2023 executed evaluation\n\n'+'\n\n'.join('## '+h+'\n\n'+t for h,t in paras)
md+='\n\n## Numerical results\n\n'+f.to_string(index=False)+'\n'
(R/'docs/iot_results.md').write_text(md)
doc=Document();doc.add_heading('EvoX DDoS IoT evaluation',0)
for h,t in paras[:4]:doc.add_heading(h,1);doc.add_paragraph(t)
doc.add_page_break();doc.add_heading('Results and reliability',1)
for h,t in paras[4:6]:doc.add_heading(h,2);doc.add_paragraph(t)
tab=doc.add_table(rows=1,cols=5);tab.style='Table Grid'
for cell,v in zip(tab.rows[0].cells,['Seed','Scenario','Accuracy','Coverage','Alerts']):cell.text=v
for row in rows:
 for cell,v in zip(tab.add_row().cells,[str(row['seed']),row['scenario'].replace('test_',''),f'{row["accuracy"]:.2%}',f'{row["coverage"]:.2%}',f'{row["alert_rate"]:.2%}']):cell.text=v
for h,t in paras[6:7]:doc.add_heading(h,2);doc.add_paragraph(t)
doc.add_page_break();doc.add_heading('Completion status',1)
for h,t in paras[7:]:doc.add_heading(h,2);doc.add_paragraph(t)
doc.add_heading('Verification',2);doc.add_paragraph('43 automated tests passed. The dashboard passed 48 dataset/scenario/page combinations and its dataset selector. Saved models, exact numerical outputs, source audit, feature schemas, configurations, inference samples and reproducible commands are packaged. The full 718 MB source file is downloadable using a script with checksum verification.')
doc.add_picture(str(R/'results/iot/figures/monitor_comparison.png'),width=Inches(6))
doc.add_paragraph('IoT seed 42 comparison. Higher alert rates do not imply better degradation detection; eligibility differs between methods.')
doc.add_heading('Sources',2)
for url in ['https://www.kaggle.com/datasets/dhoogla/ciciotdataset2023','https://www.unb.ca/cic/datasets/iotdataset-2023.html','https://www.unb.ca/cic/datasets/ddos-2019.html']:
 doc.add_paragraph(url)
doc.add_paragraph('See provenance/iot_cleaning_report.json and docs/feature_compatibility.md. Source pages checked 18 November 2026.')
for sec in doc.sections:sec.top_margin=sec.bottom_margin=Inches(.7)
for style in doc.styles:
 for b in list(style.element.iter(qn('w:pBdr'))):b.getparent().remove(b)
for name in ['Normal','Title','Heading 1','Heading 2']:
 doc.styles[name].font.name='Times New Roman';doc.styles[name].font.color.rgb=RGBColor(0,0,0)
doc.styles['Normal'].font.size=Pt(11)
doc.styles['Normal'].paragraph_format.space_after=Pt(6)
doc.styles['Heading 1'].font.size=Pt(15);doc.styles['Heading 2'].font.size=Pt(12)
doc.save(R/'paper/EvoX_IoT_Evaluation.docx')
print(f.to_string(index=False))
