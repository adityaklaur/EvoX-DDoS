from pathlib import Path
import json, sys
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches
ROOT=Path(__file__).resolve().parents[1]
rows=[]
for name in ['supplied','seed43','seed44']:
 s=json.loads((ROOT/'results'/name/'summary.json').read_text())
 for part,m in s['classification'].items():
  mon=s['monitoring'][part]['evox_ccred']
  rows.append(dict(seed=s['config']['seed'],scenario=part,n=m['n'],accuracy=m['accuracy'],precision=m['precision'],recall=m['recall'],f1=m['f1'],false_positive_rate=m['false_positive_rate'],coverage=m['conformal_coverage'],alert_rate=mon['alert_rate'],availability=mon['availability'],events=mon['events']))
r=pd.DataFrame(rows);r.to_csv(ROOT/'results/seed_sensitivity.csv',index=False)
s=json.loads((ROOT/'results/supplied/summary.json').read_text());a=json.loads((ROOT/'data/supplied_42/audit.json').read_text())
# Descriptive per-family support and correctness for the primary run.
family=[]
for part in s['classification']:
 p=pd.read_parquet(ROOT/'results/supplied'/f'{part}_predictions.parquet')
 for f,g in p.groupby('attack_family'):
  family.append(dict(scenario=part,family=f,n=len(g),correct=int((g.label==g.prediction).sum()),accuracy=float((g.label==g.prediction).mean())))
pd.DataFrame(family).to_csv(ROOT/'results/supplied/per_family_support.csv',index=False)
sections=[('Scope and outcome',f'The updated EvoX DDoS project executes the classifier and reliability monitor on the supplied Parquet export. The export contains {a["input_rows"]:,} records across 17 files. The primary run uses {a["executed_rows"]:,} selected records and {len(s["features"])} nonconstant features. Three random seeds were executed. The primary seed performs strongly, but substantial split sensitivity and unreliable monitoring prevent a validated effectiveness claim.'),
('Data preparation',f'Labels were normalized, including Portmap and DrDoS variants. Predictor groups with conflicting binary labels removed {a["conflicting_binary_label_rows_removed"]:,} rows. Groups crossing the supplied training and testing filename roles removed {a["cross_role_overlap_rows_removed"]:,} rows. Further exact duplicates removed {a["other_duplicate_rows_removed"]:,} rows, leaving {a["retained_unique_rows"]:,} unique records. Constant-feature decisions use training rows only. Nonfinite values become missing and training medians provide imputation. Feature hashes and source row identifiers are retained. This does not exclude near-duplicate or session-level correlation.'),
('Evaluation protocol','Original training/testing filename roles are preserved. Seven separate development roles use seeded stratified row allocation within the supplied training pool. Training is capped at 20,000 rows. Main known-family and unseen-family test pools each contain 5,000 benign and 5,000 attack rows. The separate mixture pool contains 600 benign and 5,400 attack rows. Every selected row is unique within a run. Seeds reuse the same source export and are sensitivity analyses, not independent research replicates. Test-only attack families are excluded from every development role. This is a joint holdout of naturally test-only families, not exhaustive leave-one-family-out testing.'),
('Monitoring method','XGBoost probabilities are thresholded using development labels. Split conformal calibration produces sets and p-values; standardized k-nearest-neighbour distances estimate novelty. A separate reference distribution defines a 99th percentile per-flow novelty threshold. TreeSHAP explains raw model margins. Class-specific polynomial ridge models estimate expected explanations from uncertainty and novelty. Independent reference residuals support class-conditioned marginal Wasserstein comparisons. Signals are normalized and fused using separate development windows. Nine internal baselines use a common nominal 1% escalation budget. The risk index is not a probability of correctness.'),
('Simulation limitations','All 64-row monitoring windows are formed from shuffled records, with SIMULATED_POOL identifiers explicitly identifying artificial pools. No timestamps or capture/session identifiers are supplied. Genuine E3 temporal validation, independent capture confidence intervals and authentic early-warning lead times cannot be estimated. Class-conditioned scores require at least five predictions of each class; insufficient windows remain unscored rather than falsely normal. Natural deployment prevalence is not represented by balanced evaluation pools.'),
('Results and interpretation',f'For seed 42, known-family accuracy is {s["classification"]["test_known"]["accuracy"]:.4%} and unseen-family accuracy is {s["classification"]["test_unseen"]["accuracy"]:.4%}. Conformal coverage is {s["classification"]["test_known"]["conformal_coverage"]:.2%} and {s["classification"]["test_unseen"]["conformal_coverage"]:.2%}, respectively, below the nominal 90%. The full monitor escalates {s["monitoring"]["test_known"]["evox_ccred"]["alert_rate"]:.2%} of eligible known-family windows and {s["monitoring"]["test_unseen"]["evox_ccred"]["alert_rate"]:.2%} of eligible unseen-family windows. For seed 42, no scenario meets the prespecified sustained-error degradation criterion. Therefore these alerts are not evidence of successful degradation detection. The observed calibration budget does not transfer to these test distributions. Thresholds were not retuned on test outcomes.'),
('Sensitivity across seeds','Known-family accuracy ranges from 87.39% to 99.85% across the three executed seeds. Seed 44 reaches only 74.84% known-family attack recall, and mixture accuracy falls to 76.12%. Its shuffled known-family and mixture sequences produce degradation events under the retrospective error criterion. These events are simulated ordering artifacts, not verified temporal incidents. This sensitivity must be investigated with independent captures and improved development validation before deployment. The full monitor does not consistently track the deterioration. No seed was discarded or selected as an unbiased final performance estimate.'),
('Completed work','Parquet ingestion, label normalization, overlap auditing, reproducible partitions, supplied-data model artifacts, three seeded runs, per-family support tables, nine-baseline comparisons, measured CPU timings, reference novelty thresholds, normalized inference schemas and scenario-specific dashboard curves are included. The full automated test suite passed 40 tests. Saved flow predictions and window results are included for seed 42; numerical tables and execution logs are retained for seeds 43 and 44.'),
('Remaining research work','E3 genuine temporal/capture shifts and E5 CICIoT2023 transfer remain unperformed. CICIoT2023 data and validated feature harmonization are absent. A capture-aware protocol, repeated independent environments, matched achieved false-alarm comparisons, richer degradation scenarios, independent literature-baseline reproduction and final manuscript review remain necessary. The rarest families require more test support. The current mixture result cannot isolate every effect of class composition and random sampling. This package is an executed exploratory research prototype, not a validated publication-ready contribution.')]
md='# EvoX DDoS supplied data results\n\n'+'\n\n'.join('## '+h+'\n\n'+t for h,t in sections)
md+='\n\n## Seed sensitivity\n\n'+r.to_string(index=False)+'\n\nSee results/seed_sensitivity.csv for machine-readable values.\n'
(ROOT/'docs/supplied_results.md').write_text(md)
doc=Document();doc.add_heading('EvoX DDoS supplied data evaluation',0)
for h,t in sections: doc.add_heading(h,1);doc.add_paragraph(t)
doc.add_page_break()
doc.add_heading('Primary classification results',1)
t=doc.add_table(rows=1,cols=4);t.style='Light Shading Accent 1'
for c,v in zip(t.rows[0].cells,['Scenario','Accuracy','F1','Coverage']): c.text=v
for part,m in s['classification'].items():
 for c,v in zip(t.add_row().cells,[part.removeprefix('test_'),f'{m["accuracy"]:.4f}',f'{m["f1"]:.4f}',f'{m["conformal_coverage"]:.4f}']):c.text=v
doc.add_heading('Classification and monitoring figures',1)
for name in ['confusion_matrix','monitor_comparison']:
 doc.add_picture(str(ROOT/'results/supplied/figures'/f'{name}.png'),width=Inches(3.8 if name=="confusion_matrix" else 6))
 doc.add_paragraph('Executed supplied-data results. Alerts measure monitoring concern, not attack classification accuracy.')
for sec in doc.sections: sec.top_margin=sec.bottom_margin=Inches(.75)
doc.styles['Normal'].font.name='Times New Roman';doc.styles['Normal'].font.size=Pt(11)
from docx.shared import RGBColor
from docx.oxml.ns import qn
for style in doc.styles:
 for border in list(style.element.iter(qn('w:pBdr'))): border.getparent().remove(border)
doc.styles['Title'].font.color.rgb=RGBColor(0,0,0)
for border in list(doc.element.iter(qn('w:pBdr'))): border.getparent().remove(border)
doc.save(ROOT/'paper/EvoX_Supplied_Data_Evaluation.docx')
# Preserve historical paper, adding an explicit pointer to current experimental evidence.
p=ROOT/'paper/manuscript.md'
text=p.read_text()
if not text.startswith('# Current evidence'):
 p.write_text('# Current evidence update\n\nThe original manuscript below documents synthetic verification. For the executed supplied-data evaluation, read EvoX_Supplied_Data_Evaluation.docx and ../docs/supplied_results.md. Its negative monitoring findings must be incorporated before submission.\n\n'+text)
print(r.to_string(index=False))
