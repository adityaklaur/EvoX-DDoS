"""Build an evidence-linked methods draft; never invent authentic data results."""
from pathlib import Path
import json
import csv
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'paper'; out.mkdir(exist_ok=True)
s=json.loads((ROOT/'results/demo/summary.json').read_text())
assert s['source']=='synthetic', 'This draft builder is for the explicitly synthetic release only'

# Accurate, authored architecture diagram.
fig,ax=plt.subplots(figsize=(10.5,4.5));ax.set(xlim=(0,10.5),ylim=(0,4.5));ax.axis('off')
def box(x,y,w,h,text):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.06',edgecolor='#35566e',facecolor='#edf4f7',linewidth=1.2))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=9,color='#173248')
def arrow(a,b): ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->','color':'#35566e','lw':1.3})
box(.3,3.4,2,.65,'Audited flow features');box(3,3.4,3,.65,'Training-only preprocessing');box(7,3.4,2.5,.65,'XGBoost classifier')
arrow((2.3,3.72),(2.95,3.72));arrow((6.05,3.72),(6.95,3.72))
box(.5,2.05,2.1,.65,'Conformal uncertainty U');box(3.4,2.05,2.2,.65,'kNN novelty N');box(7.1,2.05,2.2,.65,'Raw-margin TreeSHAP')
arrow((8.2,3.35),(8.2,2.75));arrow((4.4,3.35),(4.4,2.75));arrow((7.4,3.35),(1.6,2.75))
box(2.4,.75,5.6,.75,'Class-specific expected SHAP and held-out residuals\nWindow distances and independently calibrated risk')
for x in [1.55,4.5,8.2]: arrow((x,2),(5.2,1.55))
ax.text(5.2,.2,'Per-flow attack predictions and per-window reliability alerts remain separate',ha='center',fontsize=9)
fig.tight_layout();fig.savefig(out/'architecture.png',dpi=170);plt.close(fig)

refs=[
'[1] Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. https://doi.org/10.1145/2939672.2939785',
'[2] Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems, 30. https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html',
'[3] Lundberg, S. M., Erion, G. G., & Lee, S.-I. (2018). Consistent individualized feature attribution for tree ensembles. arXiv:1802.03888. https://arxiv.org/abs/1802.03888',
'[4] Angelopoulos, A. N., & Bates, S. (2021). A gentle introduction to conformal prediction and distribution-free uncertainty quantification. arXiv:2107.07511. https://arxiv.org/abs/2107.07511',
'[5] Mougan, C., Broelemann, K., Masip, D., Kasneci, G., Thiropanis, T., & Staab, S. (2023). Explanation shift: How did the distribution shift impact the model? arXiv:2303.08081. https://arxiv.org/abs/2303.08081',
'[6] Mougan, C., & Nielsen, D. S. (2023). Monitoring model deterioration with explainable uncertainty estimation via non-parametric bootstrap. Proceedings of the AAAI Conference on Artificial Intelligence, 37(12), 15037–15045. https://doi.org/10.1609/aaai.v37i12.26755',
'[7] Canadian Institute for Cybersecurity. (n.d.). DDoS evaluation dataset CIC-DDoS2019. University of New Brunswick. https://www.unb.ca/cic/datasets/ddos-2019.html',
'[8] Canadian Institute for Cybersecurity. (n.d.). CIC IoT dataset 2023. University of New Brunswick. https://www.unb.ca/cic/datasets/iotdataset-2023.html',
]

sections=[]
def section(title,*paragraphs): sections.append(('section',title,list(paragraphs)))
def table(title,headers,rows,widths): sections.append(('table',title,headers,rows,widths))
def figure(path,caption):sections.append(('figure',path,caption))

section('Abstract',
'EvoX-DDoS is an executable research prototype for separating network-flow attack classification from monitoring the reliability of the classifier. The system combines an XGBoost model, split-conformal prediction sets, k-nearest-neighbor novelty scores and exact tree-based feature attributions. Its proposed Class-Conditioned Residual Explanation Drift component estimates the explanation expected from uncertainty and novelty within each predicted class and compares held-out residual distributions across monitoring windows. Independent data roles separate classifier training, conformal calibration, residual expectation fitting, residual reference construction, score normalization and alert calibration. A reproducible synthetic experiment demonstrates the complete implementation, nine internal monitoring comparisons, a dashboard and saved evidence. Authentic CIC-DDoS2019 and CICIoT2023 evaluation has not been performed. Accordingly, the present document establishes a software implementation and a testable research question; it does not establish novelty, superiority or real-network effectiveness.')
section('Research problem and intended contribution',
'A network-flow classifier may retain high confidence when deployment traffic differs from its training environment. Conversely, a distribution shift may leave its predictions accurate. A useful reliability monitor must therefore distinguish unfamiliarity from actual deterioration. This project asks whether residual explanation monitoring adds information about deterioration beyond uncertainty, novelty and ordinary explanation drift. The primary target is classifier reliability, while benign-versus-DDoS classification supplies the operational task.',
'The proposed contribution is a particular residualization and evaluation design. It learns expected attribution vectors conditional on the model-predicted class and two existing monitoring signals. Subtracting that expected behavior creates residuals whose distribution can be monitored. This construction is a hypothesis about useful additional information. It is not proof that the residuals are statistically independent of the other signals or that the method is new relative to all prior work.')
section('Related work and positioning',
'XGBoost supplies a practical tree-ensemble classifier for tabular flow features [1]. SHAP defines additive feature attributions [2], and tree-specific algorithms make individualized attribution feasible for ensembles [3]. This implementation uses raw model margins so every feature contribution and its baseline value share a consistent additive scale.',
'Split-conformal methods use held-out nonconformity scores to build prediction sets with marginal coverage under exchangeability [4]. Their assumptions motivate separate calibration and explicit evaluation under shift. The project does not interpret conformal uncertainty as an error probability or assume that coverage survives arbitrary network changes.',
'Explanation-shift research already studies changes in the interaction between learned models and data distributions [5]. Monitoring deterioration through uncertainty and explanations is also established research territory [6]. CCRED must therefore be assessed against these ideas, not described as the first use of explanations for monitoring. The current code includes controlled internal drift baselines but does not reproduce the complete published algorithms of these works. A systematic novelty review and external baseline replication remain necessary.')
section('System design',
'Input consists of structured numeric network-flow features and provenance metadata. Median imputation and standardization are fitted on training data. XGBoost receives imputed features and returns an attack probability. A development set selects the decision threshold by maximizing F1 over 0.05–0.95 in steps of 0.01, choosing the value closest to 0.5 in a tie. The model uses fixed CPU-friendly hyperparameters rather than test-guided optimization. Probability quality is examined using Brier score, log loss and ten-bin expected calibration error; no additional probability recalibration is fitted.',
'Per-flow outputs comprise class, probability, conformal p-values, prediction-set membership, novelty and residual anomaly. Model-health outputs use complete capture-local windows. Partial trailing windows are excluded from drift evaluation with their row count reported. The system produces advisory Normal, Warning, Escalate or Insufficient data states and does not block traffic.')
figure(out/'architecture.png','Figure 1. Executable architecture. Each fitted stage has a documented data role; classification and health alerts are distinct outputs.')
section('Conformal uncertainty and novelty',
'For a calibration observation i, the nonconformity score is sᵢ = 1 − p(yᵢ | xᵢ). With n calibration observations, the prediction-set cutoff is the order statistic at k = ceil((n + 1)(1 − alpha)); if k exceeds n, the cutoff is infinite. A candidate class is included when its score does not exceed this cutoff. Conservative candidate-label p-values are (1 + count(sᵢ ≥ s(x, y)))/(n + 1). These use a pooled calibration distribution, so the implementation provides marginal rather than class-conditional coverage.',
'The uncertainty statistic is U(x) = 1 − maxᵧ p_conf(y | x). A window uses its mean U. Novelty N(x) is the mean distance to five neighbors drawn without replacement from a capped training reference in training-standardized feature space. A window uses mean N. Both monitoring features are computed without accessing final labels.')
section('Class conditioned residual explanation drift',
'Let phi(x) be the raw-margin TreeSHAP vector and c the model-predicted class. For each class, a multi-output ridge regression estimates m_c(U, N). Its inputs are the degree-two polynomial expansion of U and N, followed by scaling fitted only within reference_fit. The penalty is fixed at 10. At least twenty reference_fit predictions are required per class. The residual vector is r(x) = phi(x) − m_c(U(x), N(x)).',
'An independent reference_eval split supplies residual reference distributions. This holdout strategy avoids scoring the expectation regressor on its own fitting rows. No expectation model is refitted on reference_eval. Reference arrays are bounded at 512 rows per predicted class using a deterministic seed. Per-feature reference standard deviations have a floor of 0.05 to stabilize nearly constant coordinates. The per-flow residual anomaly is a standardized root-mean-square distance from its class reference mean; it is not the window drift statistic.',
'For a window W, define D_c(W) as the average over features of the one-dimensional Wasserstein distance between current and reference residuals, divided by the corresponding reference scale. CCRED is (D_0(W) + D_1(W))/2, using fixed equal class weights. Both classes must contribute at least five predictions within the default 64-flow window. Otherwise CCRED and the full fused risk remain unavailable. The same construction on unresidualized attributions yields a class-conditioned SHAP baseline; pooled SHAP and standardized input distances provide additional comparators.',
'Equal class weighting removes direct reweighting of class distances but cannot guarantee immunity to mixture shift. Predicted classes can be wrong, available class counts can change and U/N may respond to composition changes. Marginal distances also ignore some dependence changes between features. These are concrete limitations to investigate in authentic experiments.')
section('Fusion and alert calibration',
'Each window signal is transformed using a separate fusion_scale distribution. The fixed transform uses empirical mid-ranks, interpolation within the observed support and exponential tails outside it. Its tail scale is the maximum of the reference standard deviation, five percent of its range, one millionth of its absolute median and 1e-8. This avoids automatically assigning the value one to every observation beyond the reference maximum. The transformation is a normalization, not a probability estimate.',
'The full risk index is the equal-weight mean of transformed U, N and CCRED. Its complement is called the trust index. Independent threshold_cal windows set finite-sample warning and escalation cutoffs at nominal 5% and 1% upper-tail budgets, with strict exceedance and conservative ties. All nine comparators use the same eligible threshold windows. At least 99 such windows are required for the default finite escalation cutoff. Matching a nominal budget does not ensure identical realized false-alarm rates, which are reported separately. No sequential or deployment-wide false-alarm guarantee is claimed.')
section('Data preparation and leakage controls',
'The primary intended source is CIC-DDoS2019 [7]. CICIoT2023 offers a separate IoT environment [8], but its benign/DDoS label selection and feature meaning must be reviewed before any transfer experiment. The software rejects unsupported labels rather than silently treating every attack type as DDoS. Cross-dataset feature harmonization is not validated in this release.',
'A manifest records source paths, capture groups and partition assignments. Source hashes, row identifiers and original row order are retained. Known identifiers, ports, addresses, timestamps, labels and outcome metadata are excluded from predictors. Nonfinite numeric values are imputed using training medians; nonnumeric tokens and entirely missing training features cause explicit errors. Cross-partition duplicate predictor rows and reused capture groups are rejected. Within-partition exact duplicates are removed during raw preparation and counted; conflicting labels for identical predictors require correction. This conservative policy is not a complete near-duplicate or session-leakage audit.',
'The held-out attack family is excluded from every development role. The program requires explicitly justified independent captures; filenames alone do not establish independence. When available captures cannot support the partition structure, a separately designed grouped cross-fitting protocol is needed. The current implementation does not invent a random flow-level substitute.')
table('Table 1. Separation of data roles', ['Role','Purpose'],[
['train','Fit preprocessing, classifier and novelty reference'],['model_val','Select classification threshold and reference error'],
['conformal_cal','Calibrate nonconformity and prediction sets'],['reference_fit','Learn expected class-specific explanations'],
['reference_eval','Construct out-of-sample explanation and residual references'],['fusion_scale','Fit fixed signal normalization'],
['threshold_cal','Calibrate warning and escalation thresholds'],['test_known and test_unseen','Evaluate frozen models and monitors'],
['test_shift and test_mixture','Optional documented shift scenarios']], [1.75,4.9])
section('Experimental design and statistical analysis',
'The planned evaluation covers known-family classification, withheld families, genuine capture or temporal shifts, controlled class mixture changes, cross-dataset validation, ablations and computational efficiency. The present synthetic run exercises the first two tasks, artificial feature and mixture shifts, nine internal comparators and CPU timing. It does not execute genuine temporal E3 or cross-dataset E5. The four generated test scenarios are independent draws from deliberately simple distributions and are not estimates of real traffic behavior.',
'A retrospective candidate degradation window has classification error above model_val error plus 0.10. Two consecutive candidate windows within a capture form an event. The evaluator uses labels only after monitoring scores are fixed. Event delay is measured from the first window of the sustained run to the first escalation during that event. No authentic time delay or early-warning lead time is claimed. Event counts, missed events, alert precision, availability and high-confidence-error capture are reported alongside alert rates.',
'Paired bootstrap intervals use capture-level differences in alert rates, averaging within each capture and then resampling captures. The default uses 1,000 resamples and requires at least five eligible captures. The estimand is an alert-rate difference; a positive value is not evidence of improved deterioration detection. Repeated authentic capture scenarios and external method reproductions are still required for scientific comparisons.')
section('Results status',
'Authentic-dataset results are NOT RUN. No CIC dataset classification metric, field degradation-detection gain or published-method superiority result is claimed. Appendix A reports executed synthetic software-verification outputs so the implementation can be checked against its saved artifacts. These values must not be moved into an authentic-data results section without replacement by genuine experiments.',
'The completed pipeline saves a native XGBoost model, a full fitted monitor bundle, feature schema, configuration, per-flow predictions and explanations, per-window outputs, numerical tables, charts, provenance and file hashes. Automated tests check leakage guards, held-out residual roles, conformal coverage on exchangeable generated data, native-versus-library TreeSHAP agreement, score-tail behavior, serialization, unlabeled inference and all eight dashboard views. Acceptance evidence is stored under validation.')
section('Discussion and threats to validity',
'The prototype permits a reproducible investigation of the research question, but several factors limit interpretation. Generated features are simple and do not reproduce network timing, attacker adaptation or capture dependencies. One configured seed cannot establish robustness. The number of independent stable captures, rather than only the count of windows, matters for reliable false-alarm estimation. Missing-class windows change scoring availability and must not be counted as successful non-alerts.',
'Prediction-set coverage can deteriorate under shift, and an unfamiliar family can remain easy for the classifier while triggering many monitoring alerts. Such behavior illustrates the gap between novelty detection and degradation detection. Residualizing against U and N may remove useful evidence, add estimation variance or extrapolate outside its training context. Equal class weights can improve one kind of mixture control while reducing sensitivity to a rare operationally important class. These possibilities require measured comparisons, not assumptions.',
'Runtime is measured on this CPU workspace and includes batch scoring plus monitoring calculations. Process peak resident memory includes interpreter and library costs and is not an isolated monitor memory estimate. Mac installation, production packet extraction, long-running stateful streaming and automatic incident response have not been validated. The CSV interface implements offline batches; it is not a live network appliance.')
section('Conclusion and work required before submission',
'EvoX-DDoS now exists as functioning, tested research software with a defined residual explanation algorithm and an explicit evidence trail. Its scientific contribution remains a hypothesis. Before journal submission, obtain authentic flow files, validate their provenance and capture grouping, freeze feasible partitions, run the prespecified real-data experiments, reproduce relevant published baselines and assess sensitivity across independent scenarios and seeds. The final manuscript should retain negative and neutral findings and tie every empirical claim to a corresponding saved result.')

section('Appendix A Executed synthetic verification',
f"The included run contains {s['data_audit']['rows']:,} generated flows across eleven partitions. Each of four test scenarios has 4,096 rows. The chosen decision threshold is {s['classification_threshold']:.2f}. The values below are loaded directly from results/demo/summary.json. They describe synthetic software checks only.")
names={'test_known':'Known families','test_unseen':'Withheld family','test_shift':'Artificial feature shift','test_mixture':'Class mixture shift'}
rows=[]
for p,name in names.items():
    m=s['classification'][p]
    rows.append([name,str(m['n']),f"{m['f1']:.4f}",f"{m['false_positive_rate']:.4f}",f"{m['average_precision']:.4f}",f"{m['conformal_coverage']:.4f}"])
table('Table A1. Synthetic classification and prediction-set coverage', ['Scenario','Rows','F1','FPR','AP','Coverage'],rows,[2.0,.65,.8,.8,.8,1.1])
labels={'uncertainty':'Uncertainty','novelty':'Novelty','input_drift':'Input drift','raw_shap':'Pooled SHAP','class_shap':'Class-conditioned SHAP',
        'u_plus_n':'U + N','u_n_raw_shap':'U + N + pooled SHAP','ccred_only':'CCRED','evox_ccred':'U + N + CCRED'}
rows=[]
for method,label in labels.items():
    rows.append([label]+[f"{100*s['monitoring'][p][method]['alert_rate']:.2f}%" for p in names])
table('Table A2. Synthetic escalation rates among eligible windows', ['Method','Known','Withheld','Feature shift','Mixture'],rows,[2.25,1.0,1.05,1.15,.85])
known=s['monitoring']['test_known']['evox_ccred']; unseen=s['monitoring']['test_unseen']['evox_ccred'];shift=s['monitoring']['test_shift']['evox_ccred'];mixture=s['monitoring']['test_mixture']['evox_ccred']
section('Interpretation of the verification run',
f"The full monitor escalated {known['alert_rate']:.1%} of known-family windows, {unseen['alert_rate']:.1%} of withheld-family windows, {shift['alert_rate']:.1%} of artificially shifted windows and {mixture['alert_rate']:.1%} of mixture-shift windows. The withheld-family scenario contained {unseen['events']} retrospectively defined degradation events despite its alerts. This is evidence that the current monitor can react to unfamiliar behavior without the prespecified deterioration outcome. It does not support a broad reliability-detection claim.",
f"Under artificial feature shift, the evaluator identified {shift['events']} synthetic sustained events and the full monitor detected {shift['events_detected']}. The median detected-event delay was {shift['median_detection_delay_windows']} windows. This is a simulation-order diagnostic, not an operational lead-time measurement. The source file also records per-window precision, recall, unscored cases and high-confidence-error capture.",
f"The recorded classifier/reference fitting time was {s['fit_seconds']:.3f} seconds. Total pipeline time before plotting was {s['total_seconds_before_plots']:.3f} seconds, and process peak resident memory was {s['process_peak_rss_mib']:.1f} MiB. These measurements describe one CPU execution and are not hardware-independent performance guarantees.")
figure(ROOT/'results/demo/figures/risk_windows.png','Figure A1. Synthetic feature-shift risk trace from executed outputs. Evaluation order is artificial and must not be represented as real capture chronology.')
section('References',*refs)

doc=Document(); sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.top_margin=sec.bottom_margin=Inches(.78);sec.left_margin=sec.right_margin=Inches(.85)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Caption']:
    style=doc.styles[name];style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
    fonts=style.element.get_or_add_rPr().find(qn('w:rFonts'))
    for key in list(fonts.attrib):
        if key.endswith('Theme'):
            del fonts.attrib[key]
    for attr in ('ascii','hAnsi','eastAsia','cs'):
        fonts.set(qn('w:'+attr),'Times New Roman')
for style in doc.styles:
    for border in list(style.element.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
doc.styles['Normal'].font.size=Pt(11)
doc.styles['Normal'].paragraph_format.line_spacing=1.12
doc.styles['Normal'].paragraph_format.space_after=Pt(7)
doc.styles['Title'].font.size=Pt(19)
doc.styles['Title'].font.bold=True
doc.styles['Heading 1'].font.size=Pt(13)
doc.styles['Heading 1'].paragraph_format.space_before=Pt(12)
doc.styles['Heading 1'].paragraph_format.space_after=Pt(6)
doc.styles['Caption'].font.size=Pt(9)
doc.styles['Caption'].font.italic=True
title='EvoX DDoS Class Conditioned Residual Explanation Drift for Reliability Monitoring of DDoS Classifiers'
doc.add_paragraph(title,'Title')
doc.add_paragraph('Methods and software verification draft', 'Subtitle')
p=doc.add_paragraph();p.add_run('Status: authentic dataset evaluation pending. ').bold=True
p.add_run('This document describes the implemented research prototype and its executed synthetic checks. It is not a submission-ready paper.')
md=['# '+title,'','**Methods and software verification draft — authentic dataset evaluation pending.**','']
evidence=[]
for item in sections:
    if item[0]=='section':
        _,heading,paras=item;doc.add_heading(heading,1);md.extend(['## '+heading,''])
        for text in paras:
            doc.add_paragraph(text);md.extend([text,''])
    elif item[0]=='table':
        _,caption,headers,rows,widths=item
        p=doc.add_paragraph(caption,'Caption');p.paragraph_format.keep_with_next=True
        t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
        for j,(h,w) in enumerate(zip(headers,widths)):
            t.columns[j].width=Inches(w);t.rows[0].cells[j].width=Inches(w);t.rows[0].cells[j].text=h
        for row in rows:
            cells=t.add_row().cells
            for j,(value,w) in enumerate(zip(row,widths)):
                cells[j].width=Inches(w);cells[j].text=str(value)
        for i,row in enumerate(t.rows):
            trpr=row._tr.get_or_add_trPr();ns=OxmlElement('w:cantSplit');trpr.append(ns)
            if i==0:
                repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
            for j,cell in enumerate(row.cells):
                cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                tcpr=cell._tc.get_or_add_tcPr()
                borders=OxmlElement('w:tcBorders')
                for side in ['top','left','bottom','right']:
                    el=OxmlElement('w:'+side);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
                tcpr.append(borders)
                margins=OxmlElement('w:tcMar')
                for side in ['top','left','bottom','right']:
                    el=OxmlElement('w:'+side);el.set(qn('w:w'),'85');el.set(qn('w:type'),'dxa');margins.append(el)
                tcpr.append(margins)
                if i==0:
                    fill=OxmlElement('w:shd');fill.set(qn('w:fill'),'E6EEF5');tcpr.append(fill)
                for par in cell.paragraphs:
                    par.paragraph_format.space_after=Pt(2);par.paragraph_format.line_spacing=1.05
                    if j>0 and len(headers)>2:par.alignment=WD_ALIGN_PARAGRAPH.CENTER
                    for run in par.runs:run.font.size=Pt(9.5);run.bold=(i==0)
        doc.add_paragraph('')
        md.extend([caption,'','| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |'])
        md.extend('| '+' | '.join(row)+' |' for row in rows);md.append('')
        evidence.append({'caption':caption,'headers':headers,'rows':rows})
    else:
        _,path,caption=item
        par=doc.add_paragraph();par.paragraph_format.keep_with_next=True
        par.add_run().add_picture(str(path),width=Inches(6.5))
        doc.add_paragraph(caption,'Caption')
        md.extend([f'![{caption}]({os.path.relpath(path,out)})',''])
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE')
r=OxmlElement('w:r');t=OxmlElement('w:t');t.text='1';r.append(t);fld.append(r);footer._p.append(fld)
doc.core_properties.title=title
doc.core_properties.subject='Executed synthetic software verification; authentic experiments pending'
doc.core_properties.author=''
doc.save(out/'EvoX_DDoS_Methods_and_Verification_Draft.docx')
(out/'manuscript.md').write_text('\n'.join(md),encoding='utf-8')
(out/'table_evidence.json').write_text(json.dumps(evidence,indent=2))
(out/'verified_references.md').write_text('# Verified source records\n\n'+'\n\n'.join(refs)+'\n\nBibliographic records and official dataset pages were checked during this build. These references support the background and method definitions, not the generated experiment outcomes.\n')
print('Built manuscript Markdown, DOCX, evidence tables and verified references')
