# EvoX DDoS supplied data results

## Scope and outcome

The updated EvoX DDoS project executes the classifier and reliability monitor on the supplied Parquet export. The export contains 431,371 records across 17 files. The primary run uses 120,511 selected records and 65 nonconstant features. Three random seeds were executed. The primary seed performs strongly, but substantial split sensitivity and unreliable monitoring prevent a validated effectiveness claim.

## Data preparation

Labels were normalized, including Portmap and DrDoS variants. Predictor groups with conflicting binary labels removed 88 rows. Groups crossing the supplied training and testing filename roles removed 11,735 rows. Further exact duplicates removed 5,342 rows, leaving 414,206 unique records. Constant-feature decisions use training rows only. Nonfinite values become missing and training medians provide imputation. Feature hashes and source row identifiers are retained. This does not exclude near-duplicate or session-level correlation.

## Evaluation protocol

Original training/testing filename roles are preserved. Seven separate development roles use seeded stratified row allocation within the supplied training pool. Training is capped at 20,000 rows. Main known-family and unseen-family test pools each contain 5,000 benign and 5,000 attack rows. The separate mixture pool contains 600 benign and 5,400 attack rows. Every selected row is unique within a run. Seeds reuse the same source export and are sensitivity analyses, not independent research replicates. Test-only attack families are excluded from every development role. This is a joint holdout of naturally test-only families, not exhaustive leave-one-family-out testing.

## Monitoring method

XGBoost probabilities are thresholded using development labels. Split conformal calibration produces sets and p-values; standardized k-nearest-neighbour distances estimate novelty. A separate reference distribution defines a 99th percentile per-flow novelty threshold. TreeSHAP explains raw model margins. Class-specific polynomial ridge models estimate expected explanations from uncertainty and novelty. Independent reference residuals support class-conditioned marginal Wasserstein comparisons. Signals are normalized and fused using separate development windows. Nine internal baselines use a common nominal 1% escalation budget. The risk index is not a probability of correctness.

## Simulation limitations

All 64-row monitoring windows are formed from shuffled records, with SIMULATED_POOL identifiers explicitly identifying artificial pools. No timestamps or capture/session identifiers are supplied. Genuine E3 temporal validation, independent capture confidence intervals and authentic early-warning lead times cannot be estimated. Class-conditioned scores require at least five predictions of each class; insufficient windows remain unscored rather than falsely normal. Natural deployment prevalence is not represented by balanced evaluation pools.

## Results and interpretation

For seed 42, known-family accuracy is 99.8500% and unseen-family accuracy is 99.7400%. Conformal coverage is 71.16% and 78.28%, respectively, below the nominal 90%. The full monitor escalates 30.13% of eligible known-family windows and 100.00% of eligible unseen-family windows. For seed 42, no scenario meets the prespecified sustained-error degradation criterion. Therefore these alerts are not evidence of successful degradation detection. The observed calibration budget does not transfer to these test distributions. Thresholds were not retuned on test outcomes.

## Sensitivity across seeds

Known-family accuracy ranges from 87.39% to 99.85% across the three executed seeds. Seed 44 reaches only 74.84% known-family attack recall, and mixture accuracy falls to 76.12%. Its shuffled known-family and mixture sequences produce degradation events under the retrospective error criterion. These events are simulated ordering artifacts, not verified temporal incidents. This sensitivity must be investigated with independent captures and improved development validation before deployment. The full monitor does not consistently track the deterioration. No seed was discarded or selected as an unbiased final performance estimate.

## Completed work

Parquet ingestion, label normalization, overlap auditing, reproducible partitions, supplied-data model artifacts, three seeded runs, per-family support tables, nine-baseline comparisons, measured CPU timings, reference novelty thresholds, normalized inference schemas and scenario-specific dashboard curves are included. The full automated test suite passed 40 tests. Saved flow predictions and window results are included for seed 42; numerical tables and execution logs are retained for seeds 43 and 44.

## Remaining research work

E3 genuine temporal/capture shifts and E5 CICIoT2023 transfer remain unperformed. CICIoT2023 data and validated feature harmonization are absent. A capture-aware protocol, repeated independent environments, matched achieved false-alarm comparisons, richer degradation scenarios, independent literature-baseline reproduction and final manuscript review remain necessary. The rarest families require more test support. The current mixture result cannot isolate every effect of class composition and random sampling. This package is an executed exploratory research prototype, not a validated publication-ready contribution.

## Seed sensitivity

 seed     scenario     n  accuracy  precision   recall       f1  false_positive_rate  coverage  alert_rate  availability  events
   42   test_known 10000  0.998500   0.998799 0.998200 0.998500             0.001200  0.711600    0.301282      1.000000       0
   42  test_unseen 10000  0.997400   0.998197 0.996600 0.997398             0.001800  0.782800    1.000000      1.000000       0
   42 test_mixture  6000  0.998333   0.999815 0.998333 0.999073             0.001667  0.698333    0.000000      0.774194       0
   43   test_known 10000  0.983900   0.986136 0.981600 0.983863             0.013800  0.696000    0.275641      1.000000       0
   43  test_unseen 10000  0.990300   0.985157 0.995600 0.990351             0.015000  0.754500    0.948718      1.000000       0
   43 test_mixture  6000  0.979000   0.998865 0.977778 0.988209             0.010000  0.679167    0.012658      0.849462       0
   44   test_known 10000  0.873900   0.999199 0.748400 0.855803             0.000600  0.693200    0.128205      1.000000      27
   44  test_unseen 10000  0.987000   0.998975 0.975000 0.986842             0.001000  0.738500    1.000000      1.000000       0
   44 test_mixture  6000  0.761167   1.000000 0.734630 0.847016             0.000000  0.678000    0.000000      1.000000       1

See results/seed_sensitivity.csv for machine-readable values.
