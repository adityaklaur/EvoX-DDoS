Consolidated technical research manuscript • 18 November 2026

## Abstract

We investigate whether class-conditioned residual explanation drift provides useful reliability information beyond uncertainty and novelty in DDoS classifiers. EvoX DDoS combines XGBoost, split conformal prediction, nearest-neighbour novelty estimation, TreeSHAP explanations and a residual explanation monitor. We implement nine monitoring baselines, separate development roles and reproducible offline experiments on CIC-DDoS2019 and CICIoT2023 derivatives. Three original runs per dataset reveal strong classification in several conditions but substantial limitations in reliability monitoring. CIC-DDoS2019 known-family accuracy ranges from 87.39% to 99.85%. Original IoT runs achieve at least 99.975% known-family accuracy, yet held-out-family conformal coverage remains below 50% and all eligible unknown-family windows escalate. A subsequent development-only selection study and feature-exclusion controls show that high IoT accuracy is sensitive to aggregation-related predictors. Removing packet count and total packet-size sum lowers held-out-family accuracy to 93.50% with the original classifier; a development-selected alternative reaches 76.85%. Class-conditional conformal calibration does not consistently improve coverage under shift. These are exploratory reanalyses of previously inspected test sets, not independent confirmation. The results support the engineering feasibility of the framework but do not establish CCRED superiority, temporal early-warning effectiveness or direct cross-dataset transfer. We provide source code, trained artifacts, numerical outputs, audit trails and an interactive dashboard.

## Introduction and objectives

A network classifier answers whether traffic resembles a known attack. A reliability monitor asks a different question: whether the conditions supporting that classifier remain sufficiently stable. A confident DDoS prediction can be correct while unfamiliar, and a distribution alert can occur without classifier failure. Treating these outputs as interchangeable would overstate monitoring effectiveness. The present work therefore separates attack classification, per-record uncertainty and novelty, window-level explanation drift, and retrospective measurements of classifier deterioration.

The objectives are to implement a reproducible binary detector, quantify uncertainty, identify unfamiliar inputs, explain decisions, estimate residual explanation drift and compare a combined risk index against simpler monitors. The research question is whether residualizing explanations against uncertainty and novelty adds useful information about deterioration. Success is defined by detection and false-alarm behavior under comparable conditions, not by high classifier accuracy alone. The deliverable is an offline research system; packet capture, traffic blocking and production deployment are outside this study.

## Related work and methodological position

XGBoost provides a practical tree-boosting implementation for tabular prediction [1]. SHAP frames explanations as additive feature contributions, and tree-specific algorithms enable efficient, locally additive explanations for ensembles [2,3]. These methods supply the classifier and attribution representation; neither by itself establishes that an explanation change indicates a classification error. Conformal prediction constructs prediction sets from calibration nonconformity scores under exchangeability assumptions [4]. Those assumptions require explicit scrutiny when the deployment environment changes.

Explanation-shift research has already proposed monitoring changes in attribution distributions [5]. CCRED is therefore positioned as a hypothesis about residual conditional structure, not as the first use of explanations for monitoring. Its distinctive proposed step is to remove an estimated expected explanation conditional on predicted class, uncertainty and novelty before comparing distributions. This study implements internal raw and class-conditioned explanation baselines, but does not reproduce published external detectors. It consequently cannot establish a literature-wide superiority or priority claim.

## Classifier and uncertainty

The classifier uses numeric predictors after training-only median imputation. A training-fitted standardizer defines the novelty space; the tree model receives the imputed features. The baseline uses 100 trees, depth four, learning rate 0.08 and row/column sampling fractions of 0.9. A development-set search over thresholds from 0.05 to 0.95 maximizes binary F1, with ties resolved toward 0.5. The final test labels do not determine these thresholds. Exact native TreeSHAP contributions are computed on raw model margins, and an additivity check verifies that feature contributions plus the bias reproduce each margin.

For binary probability p and true label y, nonconformity is 1 minus the probability assigned to y. The pooled calibration threshold is the order statistic at ceil((n+1)(1-alpha)), with alpha equal to 0.1; an unavailable order statistic yields an infinite threshold. Each candidate label belongs to the prediction set when its nonconformity does not exceed that threshold. Candidate-label p-values use conservative greater-than-or-equal counts. The monitored statistic U equals one minus the largest candidate-label p-value. It measures lack of conformity and should not be interpreted as a direct error probability.

The optional class-conditional implementation uses separate true-class calibration distributions and thresholds. It requires both classes in calibration and preserves conservative treatment of ties and small samples. This adjustment targets class-conditional coverage under the relevant exchangeability assumptions; it does not restore validity under arbitrary shift. Pooled calibration remains the software default because the executed alternative did not show consistent improvement. Empirical coverage, empty-set rate and mean set size are saved separately from classification accuracy.

## Novelty estimation

Novelty N is mean distance to five neighbours in the training-standardized representation, using a seeded reference cap of 1,500 rows. A held-out reference distribution supplies an empirical percentile and a 99th-percentile per-record unfamiliarity threshold. An unfamiliarity flag indicates distance from the reference environment, not malicious intent or a confirmed classification mistake. Features and units must be compatible with the selected model; absent fields are not silently fabricated.

## Residual explanation drift and calibrated fusion

For each predicted class c, a separate degree-two polynomial ridge model estimates m_c(U,N), the expected raw-margin SHAP vector. These regressions use reference_fit records. Residuals are calculated as r(x) = SHAP(x) - m_c(U(x),N(x)). Independent reference_eval rows define the residual reference distributions, avoiding same-row fitting of the expectation model and its evaluation reference. This is a held-out reference design, not a claim of independent capture-level sampling.

For a monitoring window, the implementation computes one-dimensional Wasserstein distances for each residual coordinate within each predicted class. Distances are divided by reference standard deviations with a 0.05 lower bound, averaged across features and combined with fixed equal class weights. The resulting statistic measures marginal distribution discrepancies and can miss changes in joint feature dependence. A separate standardized per-record residual anomaly score is exported; it is not labelled as window-level drift.

Each complete window contains 64 records. CCRED requires at least five predictions of each class. A window failing this rule retains an unavailable CCRED score rather than being labelled stable. For operational continuity, a separate recommendation uses the independently calibrated uncertainty-plus-novelty monitor when CCRED is unavailable. Its method name, score and status are explicit. This fallback does not replace the CCRED score in ablation statistics or inflate CCRED availability.

Uncertainty, novelty and drift are mapped to comparable empirical percentile indices using fusion_scale windows, with interpolated ranks and monotone exponential tails. The full risk index is the equal-weight mean of U, N and residual-drift indices. Trust is defined as one minus risk. These are monitoring indices, not calibrated probabilities of correctness. Warning and escalation thresholds are calibrated on a distinct threshold_cal role at nominal 5% and 1% per eligible window. A common eligible calibration subset is used for all nine baselines. Achieved test escalation rates may differ sharply from these budgets.

## Baselines and evaluation measures

The comparison includes uncertainty alone, novelty alone, input-feature drift, raw SHAP drift, class-conditioned SHAP drift, uncertainty plus novelty, uncertainty plus novelty plus raw SHAP, CCRED alone and full CCRED fusion. Classification outputs include precision, recall, F1, average precision, ROC-AUC, false-positive rate, Brier score and calibration diagnostics. Monitoring outputs include score availability, escalation rate, nondegraded-window alert rate, event detection, delay in windows and high-confidence error capture. CPU time, throughput, SHAP time and process peak memory are measured.

Retrospective degradation candidates exceed the development classification error by more than 0.10, and events require at least two consecutive candidate windows. The monitor operates without these evaluation labels. Because the executed windows are shuffled simulations, resulting event sequences and delays are not authenticated network chronology. Events identify behavior under an artificial ordering only. Capture-level confidence intervals are withheld when independent captures cannot be established. Repeated random seeds measure sensitivity, not independent experimental replication.

## Dataset preparation and provenance

CIC-DDoS2019 is represented by the user-supplied 17-file Parquet export attributed to the dhoogla Kaggle distribution [7,8]. It contains 431,371 rows. Binary-label conflicts remove 88 rows; exact predictor groups spanning the supplied training/testing filename roles remove 11,735 rows; further exact duplicates remove 5,342 rows. The seed-42 execution uses 120,511 selected rows and 65 nonconstant features, with classifier training capped at 20,000. Source filenames and attack families are retained as metadata, not predictors. The filename roles are preserved without asserting that they prove official chronological training/testing days.

Seven development roles cover classifier training, model validation, conformal calibration, expectation fitting, residual reference estimation, fusion scaling and threshold calibration. In this export they use stratified disjoint rows, because capture identifiers and timestamps are absent. Known and naturally test-only attack-family pools each contain 10,000 selected test rows at 50% attack prevalence; the mixture pool contains 6,000 rows at 90% attack prevalence. Exact duplicate checks cannot rule out correlations among related flows. The balanced pools do not estimate precision at natural deployment prevalence.

The CICIoT2023 version-two Parquet source contains 46,776,697 rows and 309 source files; its published SHA-256 was verified [6,9]. A uniform seeded priority reservoir retains at most 60,000 benign or 3,000 DDoS records per source file, producing 768,000 sampled rows before duplicate auditing. Other attack categories are excluded. For seed 42, 75,754 sampled rows in predictor groups spanning development/test source roles and another 50,482 duplicate rows are removed. No conflicting binary-label groups are found in that sample. These are sampled-pool audit counts, not a global duplicate census.

The IoT execution uses 88,000 selected records and initially 38 predictors. Final-test source files are excluded from every development role. Only four benign files exist, so seven entirely source-independent development roles cannot be constructed: development stages share source groups but use disjoint unique rows. Known tests contain 8,000 rows, unknown tests 4,000 and the 90%-attack mixture 4,000. HTTP flood and SlowLoris are excluded from all development stages. Three runs vary source assignments and development splits over the same seed-42 reservoir. Final scenarios can share source files while keeping rows distinct.

## Aggregation control and transfer boundary

The IoT dataset paper describes different aggregation window sizes for benign and DDoS classes [6]. Development data in the cleaned export show median packet_count values of 10 and 100, respectively. We therefore exclude packet_count and total_sum in a sensitivity control, leaving 36 features. This does not prove that all aggregation artifacts have been removed. Additional summaries may still reflect collection or aggregation choices, and source files are not necessarily independent collection sessions.

CIC-DDoS2019 and CICIoT2023 do not provide a validated common representation in these exports. Similar-looking rates, flags and packet summaries can differ in units, observation units and extraction semantics. The cleaned IoT schema lacks flow_duration and timestamps; time_to_live is not a replacement for duration. Separate IoT training is framework evaluation in another environment, not direct model transfer. A sound transfer experiment requires verified equivalent measurements or common extraction from raw captures.

## Original experimental results

The original seed-42 runs illustrate why high accuracy cannot establish reliability. CIC-DDoS2019 classifies the selected known-family pool accurately while producing many nondegradation alerts. IoT achieves perfect sampled known and unknown classification while the unknown set has low conformal coverage and universal full-monitor escalation. These results are retained as negative evidence concerning the relationship between novelty and deterioration.

| Run | Scenario | Accuracy | Coverage | Alerts |
| --- | --- | --- | --- | --- |
| DDoS original | known | 99.85% | 71.16% | 30.13% |
| DDoS original | unseen | 99.74% | 78.28% | 100.00% |
| DDoS original | mixture | 99.83% | 69.83% | 0.00% |
| IoT original | known | 100.00% | 92.64% | 0.80% |
| IoT original | unseen | 100.00% | 49.33% | 100.00% |
| IoT original | mixture | 99.98% | 91.95% | 2.17% |

Table 1. Seed-42 results. Alerts are escalation fractions among eligible windows, not attack-detection rates. Availability and tail-row exclusions are supplied in the numerical files. No seed-42 scenario satisfies the prespecified sustained-error event rule. Therefore universal unknown-family alerts are not evidence of successful degradation-event detection.

Across original CIC-DDoS2019 seeds, known-family accuracy ranges from 87.39% to 99.85%. The chosen development thresholds are 0.28, 0.20 and 0.61. In the third run, known-family recall falls to 74.84%. A post-hoc threshold sensitivity table shows that the same saved probabilities produce materially different recall at different cutoffs. This is a diagnosis of sensitivity, not permission to select a cutoff using final-test labels. The historical threshold table is included and no test-optimal cutoff was promoted.

Across original IoT seeds, known-family accuracy ranges from 99.975% to 100%. Unknown-family coverage ranges from 44.98% to 49.33%, with all eligible unknown windows escalating. Known-family escalation also varies, reaching 15.2% in one run despite perfect classification. In class-mixture scenarios, CCRED availability can fall to roughly three quarters of windows because too few benign predictions remain. Reported alert fractions therefore need to be read alongside availability and the separately identified fallback.

## Interpretation of original findings

The two datasets exhibit different weaknesses. CIC-DDoS2019 exposes decision-threshold and environment sensitivity. IoT exposes the possibility that easy classification coexists with poor uncertainty transfer and aggregation-related shortcuts. In both cases, an alert primarily indicates departure from the monitor reference, not verified performance deterioration. The evidence does not support interpreting the risk index as an error probability or treating every unfamiliar family as a successful reliability-detection event.

## Development-only selection and exploratory reanalysis

The revision compares three prespecified classifier configurations using only train and model_val records. Outer development folds hold out source files. Within each outer training fold, an 80/20 row split fits the classifier and selects its classification threshold; the outer validation labels do not choose that threshold. CIC-DDoS2019 uses three grouped folds and IoT uses two folds, each with a benign source group. Candidate selection maximizes mean grouped balanced accuracy, with ties resolved by fixed candidate order. Final-test labels do not enter this selection procedure.

| Dataset | Candidate | Grouped score | Selected |
| --- | --- | --- | --- |
| ddos | deterministic | 0.9969 | No |
| ddos | original | 0.9975 | Yes |
| ddos | regularized | 0.9974 | No |
| iot | deterministic | 0.9990 | No |
| iot | original | 0.9989 | No |
| iot | regularized | 0.9992 | Yes |

Table 2. Development grouped balanced accuracy. Original uses 100 trees of depth four with stochastic sampling. Deterministic uses 250 trees of depth four without row/column subsampling. Regularized uses 250 trees of depth three, minimum child weight 10 and L2 regularization 10. These few folds do not establish a statistically significant difference among candidates.

The original CIC-DDoS2019 classifier is selected, so its historical instability is not declared solved. IoT selects the regularized model on the reduced feature representation. A separate exclusion-only run preserves the original classifier configuration, isolating the feature-control comparison more closely. Pooled and class-conditional conformal modes are evaluated separately for the selected configuration. Historical final-test outcomes had already been inspected before this revision; all new test results are therefore explicitly exploratory reanalyses, even though numerical candidate selection uses development data only.

| Unknown-family run | Accuracy | Recall | Coverage | Alerts |
| --- | --- | --- | --- | --- |
| DDoS original | 99.74% | 99.66% | 78.28% | 100.00% |
| IoT original | 100.00% | 100.00% | 49.33% | 100.00% |
| DDoS conditional | 99.74% | 99.66% | 61.49% | 100.00% |
| IoT exclusion only | 93.50% | 87.10% | 48.48% | 100.00% |
| IoT selected pooled | 76.85% | 53.70% | 47.48% | 100.00% |
| IoT selected conditional | 76.85% | 53.70% | 48.00% | 100.00% |

Table 3. Unknown-family controls. Removing the two aggregation-related fields reduces original IoT held-out-family accuracy from 100% to 93.50%. Development-selected regularization yields 76.85%, demonstrating that a better grouped development score need not imply better unseen-family transfer. Class-conditional calibration remains inadequate under shift and worsens some CIC-DDoS2019 coverage outcomes. No revised control is advertised as a validated replacement for the originals.

## Monitoring comparisons and implementation verification

![IoT controls](reliability_figures/iot_controls.png)

Figure 1. IoT unknown-family controls. Accuracy and conformal coverage differ substantially, while every eligible window escalates under full CCRED fusion in all four variants. This constancy prevents using the full-monitor alert fraction alone to distinguish the accurate baseline from the substantially weaker selected classifier.

All nine internal monitoring baselines are evaluated in each saved run, with common eligible calibration windows and the same nominal alarm budget. Their test populations can differ when class-conditioned scores are unavailable. Matched nominal calibration budgets are not equivalent to matched achieved false-alarm rates on shifted tests. The present results therefore do not establish an incremental advantage for residual explanations. Lower alert frequency on one scenario also cannot be labelled an improvement without confirming that meaningful deterioration remains detectable.

The modular implementation exposes loading, audit, preprocessing, training, conformal inference, novelty, SHAP, residual drift, fusion, windows and retrospective evaluation. Saved artifacts include preprocessing objects, feature schemas, classifier models, reference distributions, thresholds, source and partition assignments, per-record predictions and window logs. The dashboard allows original and control runs to be inspected separately, explicitly displays calibration mode, and warns when a run is an exploratory reanalysis.

Automated tests cover label handling, duplicate and partition safeguards, explanation additivity, monitor calibration, missing-class behavior and inference. New tests check class-specific nonconformity thresholds and p-values, conservative small-sample sets, rejection of single-class conditional calibration, compatibility with older pooled artifacts and invalid hyperparameter rejection. The updated suite passes 48 tests. Dashboard and saved-model checks are recorded separately in validation logs; passing software checks establishes executable behavior, not scientific effectiveness.

## Reproducibility

The package includes commands for original data preparation, source-file sampling, development selection, control runs and document generation. Source hashes and cleaning reports identify the specific exports used. The full IoT source file is downloaded separately with hash verification; bounded prepared subsets and fitted primary/control models are packaged. Numerical summaries for additional original seeds are retained. Re-running a documented experiment must use an empty output directory so earlier evidence is not overwritten. Python and package versions, seeds and CPU measurements accompany saved runs.

## Discussion and threats to validity

The central finding is a separation between engineering completion and empirical validation. The system executes its intended monitoring computations and produces inspectable results. However, residual explanation sensitivity is not consistently aligned with classifier deterioration. Unknown attacks may change confidence, novelty and explanations even when predictions remain correct. Conversely, threshold-sensitive errors can increase without proportionate changes in the combined monitor. A useful future degradation monitor needs evidence about this relationship, not merely a larger alarm rate.

Class-conditional conformal calibration addresses one possible source of heterogeneity, but cannot neutralize arbitrary changes in the feature-label relationship. The observed failures are therefore reported as limitations rather than corrected by test-based threshold inflation. Likewise, feature exclusion is a diagnostic control, not proof that the remaining IoT representation is free of shortcuts. Different aggregation windows may influence several summaries indirectly. The marked changes under exclusion caution against treating the original perfect sampled accuracy as deployment evidence.

The independence limitations are substantial. CIC-DDoS2019 lacks capture metadata in the supplied export and uses row-level development splits. IoT has disjoint final-test source files but only four benign source groups, forcing development roles to share files. Files may themselves be fragments of related captures. Exact deduplication addresses one form of leakage but does not identify related flows or near duplicates. Final scenarios share environments, and repeated seeds reuse the same source data. Row-level confidence intervals would understate these dependencies and are not used to claim research significance.

Test sets were inspected during the earlier project stages. The revised controls are motivated partly by those observed limitations, although candidate fitting and selection use development records only. Their test results are therefore exploratory, and an untouched external confirmation set is needed before accepting improvements. The control study is performed at seed 42; its apparent differences should not be generalized to a distribution of independent deployments. Fixed known and unknown pools also cover only selected families and prevalences.

No verified timestamp sequence is available. Artificially shuffled windows can support software checks and distribution comparisons but cannot establish authentic detection delays or early warning. Direct CIC-DDoS2019-to-IoT model transfer is also unresolved because feature compatibility is unproven. Independently fitting an IoT model does not satisfy that transfer experiment. Published external drift detectors, broader degradation scenarios and achieved-false-alarm matching remain additional work. Live packet extraction, blocking and production reliability were not evaluated.

## Conclusion and future work

EvoX DDoS provides a reproducible implementation of class-conditioned residual explanation monitoring with conventional uncertainty, novelty and explanation baselines. The executed experiments show that strong DDoS classification can coexist with weak uncertainty transfer, excessive reliability alerts and dependence on dataset construction. Development-grouped selection and class-conditional calibration did not provide a consistent solution; feature-exclusion controls exposed substantial unknown-family sensitivity. These negative results limit claims about the proposed CCRED contribution.

The next empirical stage requires timestamped or raw captures, a common extraction protocol where transfer is intended, more independent benign sessions and an untouched confirmation set. Monitor revisions should be evaluated on explicitly defined degradation and nondegradation controls at comparable achieved false-alarm rates. The present manuscript consolidates the available implementation and evidence without asserting that those remaining validations have been completed.

## References

[1] T. Chen and C. Guestrin, “XGBoost: A scalable tree boosting system,” Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 2016. https://doi.org/10.1145/2939672.2939785

[2] S. M. Lundberg and S.-I. Lee, “A unified approach to interpreting model predictions,” Advances in Neural Information Processing Systems, vol. 30, 2017. https://arxiv.org/abs/1705.07874

[3] S. M. Lundberg, G. G. Erion and S.-I. Lee, “Consistent individualized feature attribution for tree ensembles,” arXiv:1802.03888, 2018. https://arxiv.org/abs/1802.03888

[4] A. N. Angelopoulos and S. Bates, “A gentle introduction to conformal prediction and distribution-free uncertainty quantification,” arXiv:2107.07511, 2021. https://arxiv.org/abs/2107.07511

[5] C. Mougan, K. Broelemann, D. Masip, G. Kasneci, T. Thiropanis and S. Staab, “Explanation shift: How did the distribution shift impact the model?” arXiv:2303.08081, 2023. https://arxiv.org/abs/2303.08081

[6] E. C. P. Neto, S. Dadkhah, R. Ferreira, A. Zohourian, R. Lu and A. A. Ghorbani, “CICIoT2023: A real-time dataset and benchmark for large-scale attacks in IoT environment,” Sensors, vol. 23, no. 13, article 5941, 2023. https://doi.org/10.3390/s23135941

[7] I. Sharafaldin, A. H. Lashkari, S. Hakak and A. A. Ghorbani, “Developing realistic distributed denial of service (DDoS) attack dataset and taxonomy,” IEEE International Carnahan Conference on Security Technology, 2019. Official dataset and citation: https://www.unb.ca/cic/datasets/ddos-2019.html

[8] L. D’hooge, CIC-DDoS2019, Kaggle dataset derivative. https://www.kaggle.com/datasets/dhoogla/cicddos2019 (source identified by the user; uploaded file hashes retained).

[9] L. D’hooge, CIC-IoT-Dataset2023, Kaggle dataset, version 2. https://www.kaggle.com/datasets/dhoogla/ciciotdataset2023 (downloaded artifact and cleaning report verified).

### Evidence index

Primary evidence: results/supplied, results/iot and the original seed directories. Revision evidence: results/ddos_development_selection.json, results/iot_development_selection.json, results/reliability_comparison.csv, results/historical_threshold_sensitivity.csv and the revised/control run directories. Reproducibility and validation: scripts/reliability_study.py, tests/test_reliability.py and validation/pytest_reliability.log. Feature-transfer limitations: docs/feature_compatibility.md. All source links were checked during the project; numerical claims derive from the local executed artifacts, not the cited background literature.