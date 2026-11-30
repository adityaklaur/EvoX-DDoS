# CICIoT2023 executed evaluation

## Purpose and conclusion

The EvoX DDoS framework was trained and evaluated separately on the audited CICIoT2023 Parquet export. This extends evaluation to a second network environment. It is not transfer of the CIC-DDoS2019 model. Classification is strong on the selected examples, but uncertainty coverage and alert behavior under held-out attacks remain problematic. These results do not establish CCRED superiority.

## Data audit

The source contains 46,776,697 rows and 309 source files. The downloaded file matched the published SHA-256 digest. A seeded per-source reservoir retained 768,000 benign or DDoS observations before overlap checks; other attack categories were excluded. Within this sampled pool, 75,754 rows belonged to predictor groups spanning development/test roles and were removed. A further 50,482 duplicate observations were removed; no conflicting binary-label groups were found. These counts describe the sample, not all duplicates in the full release.

## Evaluation protocol

The primary run uses 88,000 records and 38 predictor features, including 24,000 classifier-training examples. HTTP flood and SlowLoris are excluded from every development stage and used as unknown families. Known evaluation uses 4,000 benign and 4,000 attack records; unknown evaluation uses 2,000 of each. The mixture condition uses 400 benign and 3,600 attack records. Source files in final testing are excluded from every development role. However, only four benign source files exist, so seven development roles cannot all use independent benign files. Development roles use disjoint unique rows but share source files. Final scenarios also share some source files while keeping rows distinct.

## Calibration and monitoring

All learned transformations, classifier settings and monitoring thresholds are fitted without final-test labels. The previously specified monitoring pipeline was retained for comparability. There was no test-based tuning. Monitoring uses shuffled, non-overlapping 64-record windows; trailing partial windows are excluded and counted. The nominal escalation budget is 1% of common eligible calibration windows. It is not a deployment guarantee. Capture-level confidence intervals and authentic temporal detection claims are withheld.

## Primary results

For seed 42, known-family and unknown-family classification were both 100% correct on their sampled test sets. Mixture accuracy was 99.975%. Known-family conformal coverage was 92.64%, but unknown-family coverage fell to 49.33%, below the nominal 90%. The full monitor escalated 0.8% of eligible known windows and 100% of eligible unknown windows. There were no classification-degradation events under the prespecified sustained-error criterion in this seed. Thus the unknown-family alerts indicate distribution sensitivity, not demonstrated detection of classifier deterioration.

## Repeated source assignments

Three runs varied source assignments and development splits using the same seed-42 reservoir sample. Known-family accuracy ranged from 99.975% to 100.000%. All outcomes, including poor coverage or excessive alerts, are retained in results/iot_seed_sensitivity.csv. These runs test sensitivity and are not independent captures or replications. No seed was selected on the basis of test accuracy.

## Operational fallback

CCRED remains unscored if a monitoring window has fewer than five predictions of either class. A separately labelled operational recommendation then uses the uncertainty-plus-novelty baseline and its own calibrated thresholds. The original CCRED risk, availability and ablation statistics are preserved. This handles unavailable scores without pretending that a residual explanation score was calculated.

## What remains incomplete

No genuine temporal experiment was possible because the export has no timestamps. Source filenames are not proof of independent capture sessions or chronological ordering. Direct cross-dataset transfer remains unperformed because the 65-feature CIC-DDoS2019 representation is not validated as equivalent to the 38-feature IoT representation. E5 would require verified common measurements or re-extraction from raw captures. Independent statistical validation, monitoring improvements, resolution of earlier CIC-DDoS2019 instability and consolidation of the final research manuscript remain outstanding.

## Numerical results

 seed     scenario    n  accuracy   recall       f1  coverage  alert_rate  availability  events
   42   test_known 8000   1.00000 1.000000 1.000000  0.926375    0.008000      1.000000       0
   42  test_unseen 4000   1.00000 1.000000 1.000000  0.493250    1.000000      1.000000       0
   42 test_mixture 4000   0.99975 0.999722 0.999861  0.919500    0.021739      0.741935       0
   43   test_known 8000   0.99975 0.999500 0.999750  0.878375    0.008000      1.000000       0
   43  test_unseen 4000   1.00000 1.000000 1.000000  0.456750    1.000000      1.000000       0
   43 test_mixture 4000   1.00000 1.000000 1.000000  0.854750    0.000000      0.790323       0
   44   test_known 8000   1.00000 1.000000 1.000000  0.884375    0.152000      1.000000       0
   44  test_unseen 4000   1.00000 1.000000 1.000000  0.449750    1.000000      1.000000       0
   44 test_mixture 4000   1.00000 1.000000 1.000000  0.920750    0.000000      0.741935       0
