# Current evidence update

The original manuscript below documents synthetic verification. For the executed supplied-data evaluation, read EvoX_Supplied_Data_Evaluation.docx and ../docs/supplied_results.md. Its negative monitoring findings must be incorporated before submission.

# EvoX DDoS Class Conditioned Residual Explanation Drift for Reliability Monitoring of DDoS Classifiers

**Methods and software verification draft — authentic dataset evaluation pending.**

## Abstract

EvoX-DDoS is an executable research prototype for separating network-flow attack classification from monitoring the reliability of the classifier. The system combines an XGBoost model, split-conformal prediction sets, k-nearest-neighbor novelty scores and exact tree-based feature attributions. Its proposed Class-Conditioned Residual Explanation Drift component estimates the explanation expected from uncertainty and novelty within each predicted class and compares held-out residual distributions across monitoring windows. Independent data roles separate classifier training, conformal calibration, residual expectation fitting, residual reference construction, score normalization and alert calibration. A reproducible synthetic experiment demonstrates the complete implementation, nine internal monitoring comparisons, a dashboard and saved evidence. Authentic CIC-DDoS2019 and CICIoT2023 evaluation has not been performed. Accordingly, the present document establishes a software implementation and a testable research question; it does not establish novelty, superiority or real-network effectiveness.

## Research problem and intended contribution

A network-flow classifier may retain high confidence when deployment traffic differs from its training environment. Conversely, a distribution shift may leave its predictions accurate. A useful reliability monitor must therefore distinguish unfamiliarity from actual deterioration. This project asks whether residual explanation monitoring adds information about deterioration beyond uncertainty, novelty and ordinary explanation drift. The primary target is classifier reliability, while benign-versus-DDoS classification supplies the operational task.

The proposed contribution is a particular residualization and evaluation design. It learns expected attribution vectors conditional on the model-predicted class and two existing monitoring signals. Subtracting that expected behavior creates residuals whose distribution can be monitored. This construction is a hypothesis about useful additional information. It is not proof that the residuals are statistically independent of the other signals or that the method is new relative to all prior work.

## Related work and positioning

XGBoost supplies a practical tree-ensemble classifier for tabular flow features [1]. SHAP defines additive feature attributions [2], and tree-specific algorithms make individualized attribution feasible for ensembles [3]. This implementation uses raw model margins so every feature contribution and its baseline value share a consistent additive scale.

Split-conformal methods use held-out nonconformity scores to build prediction sets with marginal coverage under exchangeability [4]. Their assumptions motivate separate calibration and explicit evaluation under shift. The project does not interpret conformal uncertainty as an error probability or assume that coverage survives arbitrary network changes.

Explanation-shift research already studies changes in the interaction between learned models and data distributions [5]. Monitoring deterioration through uncertainty and explanations is also established research territory [6]. CCRED must therefore be assessed against these ideas, not described as the first use of explanations for monitoring. The current code includes controlled internal drift baselines but does not reproduce the complete published algorithms of these works. A systematic novelty review and external baseline replication remain necessary.

## System design

Input consists of structured numeric network-flow features and provenance metadata. Median imputation and standardization are fitted on training data. XGBoost receives imputed features and returns an attack probability. A development set selects the decision threshold by maximizing F1 over 0.05–0.95 in steps of 0.01, choosing the value closest to 0.5 in a tie. The model uses fixed CPU-friendly hyperparameters rather than test-guided optimization. Probability quality is examined using Brier score, log loss and ten-bin expected calibration error; no additional probability recalibration is fitted.

Per-flow outputs comprise class, probability, conformal p-values, prediction-set membership, novelty and residual anomaly. Model-health outputs use complete capture-local windows. Partial trailing windows are excluded from drift evaluation with their row count reported. The system produces advisory Normal, Warning, Escalate or Insufficient data states and does not block traffic.

![Figure 1. Executable architecture. Each fitted stage has a documented data role; classification and health alerts are distinct outputs.](architecture.png)

## Conformal uncertainty and novelty

For a calibration observation i, the nonconformity score is sᵢ = 1 − p(yᵢ | xᵢ). With n calibration observations, the prediction-set cutoff is the order statistic at k = ceil((n + 1)(1 − alpha)); if k exceeds n, the cutoff is infinite. A candidate class is included when its score does not exceed this cutoff. Conservative candidate-label p-values are (1 + count(sᵢ ≥ s(x, y)))/(n + 1). These use a pooled calibration distribution, so the implementation provides marginal rather than class-conditional coverage.

The uncertainty statistic is U(x) = 1 − maxᵧ p_conf(y | x). A window uses its mean U. Novelty N(x) is the mean distance to five neighbors drawn without replacement from a capped training reference in training-standardized feature space. A window uses mean N. Both monitoring features are computed without accessing final labels.

## Class conditioned residual explanation drift

Let phi(x) be the raw-margin TreeSHAP vector and c the model-predicted class. For each class, a multi-output ridge regression estimates m_c(U, N). Its inputs are the degree-two polynomial expansion of U and N, followed by scaling fitted only within reference_fit. The penalty is fixed at 10. At least twenty reference_fit predictions are required per class. The residual vector is r(x) = phi(x) − m_c(U(x), N(x)).

An independent reference_eval split supplies residual reference distributions. This holdout strategy avoids scoring the expectation regressor on its own fitting rows. No expectation model is refitted on reference_eval. Reference arrays are bounded at 512 rows per predicted class using a deterministic seed. Per-feature reference standard deviations have a floor of 0.05 to stabilize nearly constant coordinates. The per-flow residual anomaly is a standardized root-mean-square distance from its class reference mean; it is not the window drift statistic.

For a window W, define D_c(W) as the average over features of the one-dimensional Wasserstein distance between current and reference residuals, divided by the corresponding reference scale. CCRED is (D_0(W) + D_1(W))/2, using fixed equal class weights. Both classes must contribute at least five predictions within the default 64-flow window. Otherwise CCRED and the full fused risk remain unavailable. The same construction on unresidualized attributions yields a class-conditioned SHAP baseline; pooled SHAP and standardized input distances provide additional comparators.

Equal class weighting removes direct reweighting of class distances but cannot guarantee immunity to mixture shift. Predicted classes can be wrong, available class counts can change and U/N may respond to composition changes. Marginal distances also ignore some dependence changes between features. These are concrete limitations to investigate in authentic experiments.

## Fusion and alert calibration

Each window signal is transformed using a separate fusion_scale distribution. The fixed transform uses empirical mid-ranks, interpolation within the observed support and exponential tails outside it. Its tail scale is the maximum of the reference standard deviation, five percent of its range, one millionth of its absolute median and 1e-8. This avoids automatically assigning the value one to every observation beyond the reference maximum. The transformation is a normalization, not a probability estimate.

The full risk index is the equal-weight mean of transformed U, N and CCRED. Its complement is called the trust index. Independent threshold_cal windows set finite-sample warning and escalation cutoffs at nominal 5% and 1% upper-tail budgets, with strict exceedance and conservative ties. All nine comparators use the same eligible threshold windows. At least 99 such windows are required for the default finite escalation cutoff. Matching a nominal budget does not ensure identical realized false-alarm rates, which are reported separately. No sequential or deployment-wide false-alarm guarantee is claimed.

## Data preparation and leakage controls

The primary intended source is CIC-DDoS2019 [7]. CICIoT2023 offers a separate IoT environment [8], but its benign/DDoS label selection and feature meaning must be reviewed before any transfer experiment. The software rejects unsupported labels rather than silently treating every attack type as DDoS. Cross-dataset feature harmonization is not validated in this release.

A manifest records source paths, capture groups and partition assignments. Source hashes, row identifiers and original row order are retained. Known identifiers, ports, addresses, timestamps, labels and outcome metadata are excluded from predictors. Nonfinite numeric values are imputed using training medians; nonnumeric tokens and entirely missing training features cause explicit errors. Cross-partition duplicate predictor rows and reused capture groups are rejected. Within-partition exact duplicates are removed during raw preparation and counted; conflicting labels for identical predictors require correction. This conservative policy is not a complete near-duplicate or session-leakage audit.

The held-out attack family is excluded from every development role. The program requires explicitly justified independent captures; filenames alone do not establish independence. When available captures cannot support the partition structure, a separately designed grouped cross-fitting protocol is needed. The current implementation does not invent a random flow-level substitute.

Table 1. Separation of data roles

| Role | Purpose |
| --- | --- |
| train | Fit preprocessing, classifier and novelty reference |
| model_val | Select classification threshold and reference error |
| conformal_cal | Calibrate nonconformity and prediction sets |
| reference_fit | Learn expected class-specific explanations |
| reference_eval | Construct out-of-sample explanation and residual references |
| fusion_scale | Fit fixed signal normalization |
| threshold_cal | Calibrate warning and escalation thresholds |
| test_known and test_unseen | Evaluate frozen models and monitors |
| test_shift and test_mixture | Optional documented shift scenarios |

## Experimental design and statistical analysis

The planned evaluation covers known-family classification, withheld families, genuine capture or temporal shifts, controlled class mixture changes, cross-dataset validation, ablations and computational efficiency. The present synthetic run exercises the first two tasks, artificial feature and mixture shifts, nine internal comparators and CPU timing. It does not execute genuine temporal E3 or cross-dataset E5. The four generated test scenarios are independent draws from deliberately simple distributions and are not estimates of real traffic behavior.

A retrospective candidate degradation window has classification error above model_val error plus 0.10. Two consecutive candidate windows within a capture form an event. The evaluator uses labels only after monitoring scores are fixed. Event delay is measured from the first window of the sustained run to the first escalation during that event. No authentic time delay or early-warning lead time is claimed. Event counts, missed events, alert precision, availability and high-confidence-error capture are reported alongside alert rates.

Paired bootstrap intervals use capture-level differences in alert rates, averaging within each capture and then resampling captures. The default uses 1,000 resamples and requires at least five eligible captures. The estimand is an alert-rate difference; a positive value is not evidence of improved deterioration detection. Repeated authentic capture scenarios and external method reproductions are still required for scientific comparisons.

## Results status

Authentic-dataset results are NOT RUN. No CIC dataset classification metric, field degradation-detection gain or published-method superiority result is claimed. Appendix A reports executed synthetic software-verification outputs so the implementation can be checked against its saved artifacts. These values must not be moved into an authentic-data results section without replacement by genuine experiments.

The completed pipeline saves a native XGBoost model, a full fitted monitor bundle, feature schema, configuration, per-flow predictions and explanations, per-window outputs, numerical tables, charts, provenance and file hashes. Automated tests check leakage guards, held-out residual roles, conformal coverage on exchangeable generated data, native-versus-library TreeSHAP agreement, score-tail behavior, serialization, unlabeled inference and all eight dashboard views. Acceptance evidence is stored under validation.

## Discussion and threats to validity

The prototype permits a reproducible investigation of the research question, but several factors limit interpretation. Generated features are simple and do not reproduce network timing, attacker adaptation or capture dependencies. One configured seed cannot establish robustness. The number of independent stable captures, rather than only the count of windows, matters for reliable false-alarm estimation. Missing-class windows change scoring availability and must not be counted as successful non-alerts.

Prediction-set coverage can deteriorate under shift, and an unfamiliar family can remain easy for the classifier while triggering many monitoring alerts. Such behavior illustrates the gap between novelty detection and degradation detection. Residualizing against U and N may remove useful evidence, add estimation variance or extrapolate outside its training context. Equal class weights can improve one kind of mixture control while reducing sensitivity to a rare operationally important class. These possibilities require measured comparisons, not assumptions.

Runtime is measured on this CPU workspace and includes batch scoring plus monitoring calculations. Process peak resident memory includes interpreter and library costs and is not an isolated monitor memory estimate. Mac installation, production packet extraction, long-running stateful streaming and automatic incident response have not been validated. The CSV interface implements offline batches; it is not a live network appliance.

## Conclusion and work required before submission

EvoX-DDoS now exists as functioning, tested research software with a defined residual explanation algorithm and an explicit evidence trail. Its scientific contribution remains a hypothesis. Before journal submission, obtain authentic flow files, validate their provenance and capture grouping, freeze feasible partitions, run the prespecified real-data experiments, reproduce relevant published baselines and assess sensitivity across independent scenarios and seeds. The final manuscript should retain negative and neutral findings and tie every empirical claim to a corresponding saved result.

## Appendix A Executed synthetic verification

The included run contains 35,872 generated flows across eleven partitions. Each of four test scenarios has 4,096 rows. The chosen decision threshold is 0.60. The values below are loaded directly from results/demo/summary.json. They describe synthetic software checks only.

Table A1. Synthetic classification and prediction-set coverage

| Scenario | Rows | F1 | FPR | AP | Coverage |
| --- | --- | --- | --- | --- | --- |
| Known families | 4096 | 0.9945 | 0.0079 | 0.9998 | 0.9080 |
| Withheld family | 4096 | 0.9986 | 0.0025 | 1.0000 | 0.9045 |
| Artificial feature shift | 4096 | 0.8581 | 0.4979 | 0.9985 | 0.6445 |
| Class mixture shift | 4096 | 0.9959 | 0.0060 | 0.9999 | 0.9099 |

Table A2. Synthetic escalation rates among eligible windows

| Method | Known | Withheld | Feature shift | Mixture |
| --- | --- | --- | --- | --- |
| Uncertainty | 1.56% | 32.81% | 15.62% | 0.00% |
| Novelty | 0.00% | 100.00% | 100.00% | 6.25% |
| Input drift | 1.56% | 100.00% | 100.00% | 59.38% |
| Pooled SHAP | 1.56% | 100.00% | 100.00% | 76.56% |
| Class-conditioned SHAP | 0.00% | 100.00% | 100.00% | 84.38% |
| U + N | 0.00% | 50.00% | 17.19% | 0.00% |
| U + N + pooled SHAP | 0.00% | 87.50% | 60.94% | 9.38% |
| CCRED | 1.56% | 100.00% | 100.00% | 78.12% |
| U + N + CCRED | 0.00% | 87.50% | 48.44% | 6.25% |

## Interpretation of the verification run

The full monitor escalated 0.0% of known-family windows, 87.5% of withheld-family windows, 48.4% of artificially shifted windows and 6.2% of mixture-shift windows. The withheld-family scenario contained 0 retrospectively defined degradation events despite its alerts. This is evidence that the current monitor can react to unfamiliar behavior without the prespecified deterioration outcome. It does not support a broad reliability-detection claim.

Under artificial feature shift, the evaluator identified 16 synthetic sustained events and the full monitor detected 14. The median detected-event delay was 1.0 windows. This is a simulation-order diagnostic, not an operational lead-time measurement. The source file also records per-window precision, recall, unscored cases and high-confidence-error capture.

The recorded classifier/reference fitting time was 0.927 seconds. Total pipeline time before plotting was 11.975 seconds, and process peak resident memory was 286.2 MiB. These measurements describe one CPU execution and are not hardware-independent performance guarantees.

![Figure A1. Synthetic feature-shift risk trace from executed outputs. Evaluation order is artificial and must not be represented as real capture chronology.](../results/demo/figures/risk_windows.png)

## References

[1] Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining. https://doi.org/10.1145/2939672.2939785

[2] Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems, 30. https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html

[3] Lundberg, S. M., Erion, G. G., & Lee, S.-I. (2018). Consistent individualized feature attribution for tree ensembles. arXiv:1802.03888. https://arxiv.org/abs/1802.03888

[4] Angelopoulos, A. N., & Bates, S. (2021). A gentle introduction to conformal prediction and distribution-free uncertainty quantification. arXiv:2107.07511. https://arxiv.org/abs/2107.07511

[5] Mougan, C., Broelemann, K., Masip, D., Kasneci, G., Thiropanis, T., & Staab, S. (2023). Explanation shift: How did the distribution shift impact the model? arXiv:2303.08081. https://arxiv.org/abs/2303.08081

[6] Mougan, C., & Nielsen, D. S. (2023). Monitoring model deterioration with explainable uncertainty estimation via non-parametric bootstrap. Proceedings of the AAAI Conference on Artificial Intelligence, 37(12), 15037–15045. https://doi.org/10.1609/aaai.v37i12.26755

[7] Canadian Institute for Cybersecurity. (n.d.). DDoS evaluation dataset CIC-DDoS2019. University of New Brunswick. https://www.unb.ca/cic/datasets/ddos-2019.html

[8] Canadian Institute for Cybersecurity. (n.d.). CIC IoT dataset 2023. University of New Brunswick. https://www.unb.ca/cic/datasets/iotdataset-2023.html
