# Dataset and leakage protocol

The program can ingest local CSV files without account connections. The included fixture is wholly synthetic. Official sources are [CIC-DDoS2019](https://www.unb.ca/cic/datasets/ddos-2019.html) and [CICIoT2023](https://www.unb.ca/cic/datasets/iotdataset-2023.html).

## Audit first

`audit` reads the first 500 rows of each file to report headers and sampled labels. It is not a complete label census. `prepare` reads all supplied rows in chunks, hashes every source file, normalizes column names, validates numeric predictors and applies explicit label mappings. It currently concatenates the selected rows in memory after chunked parsing; full-dataset training is limited by RAM. `--max-rows-per-file N` is an explicitly logged file-prefix development subset, not a representative random sample or a publication evaluation.

Normalize spaces, slashes and punctuation to underscores and lowercase. For example, `Flow Packets/s` becomes `flow_packets_s`. Give `--features` a JSON list of reviewed numeric columns. IDs, IPs, ports, timestamp, inbound direction, source filenames, labels and attack metadata are excluded from predictors. Definitions and units still require human review; column-name equality alone does not establish equivalence.

## Capture manifest

Create a CSV with `path,capture_id,partition`. One row describes one file and its assignment. Relative paths resolve next to the manifest. Multiple files from one capture must share the same capture ID and partition. Different filenames are not evidence of independent captures. If a raw file combines multiple real captures, separate it using verified capture metadata before manifest creation.

The required assignments have these roles:

| Partition | Use |
|---|---|
| train | Fit imputer, scaler, XGBoost and bounded kNN reference |
| model_val | Choose the classifier decision threshold and baseline error |
| conformal_cal | Fit pooled nonconformity ranks and prediction-set threshold |
| reference_fit | Fit per-predicted-class expected SHAP regressions |
| reference_eval | Define independent residual, SHAP and input references |
| fusion_scale | Fit signal-to-percentile mappings using stable windows |
| threshold_cal | Set warning/escalation quantiles on common eligible stable windows |
| test_known | Frozen evaluation of known attack families and benign traffic |
| test_unseen | Frozen evaluation containing withheld attack families |

The number of independent captures in a dataset may be too small for this protocol. In that case report the limitation and implement a separately justified grouped cross-fitting design before research claims; do not manufacture independence from flow rows. This release implements explicit holdout roles, not grouped cross-fitting.

## Label and duplicate rules

CIC-DDoS2019 benign and supported DDoS family strings map explicitly to 0/1 while retaining a canonical family name. Unknown labels raise an error. CICIoT2023 ingestion accepts only benign and enumerated DDoS labels. Other attack categories raise an error; make a documented benign/DDoS subset first. These schema adapters do not establish cross-dataset feature compatibility.

Exact predictor duplicates across partitions cause an error. Within-partition duplicates are removed during raw preparation and counted in the audit; conflicting labels/families for the same predictors raise an error. Already-prepared datasets with any remaining duplicate predictors are rejected. This conservative rule can discard legitimate repeated flows; report the effect. Fuzzy near-duplicate detection and network-session reconstruction are not implemented.

Generated `row_id` values combine source-file SHA-256 and original row number. Partition assignment logs retain all IDs. Original file order is recorded as `sequence`, with offsets when a capture has multiple files. This is deterministic manifest order, not authenticated temporal order. Captured timestamps are preserved when present but are not validated or used as predictors.

## Cross-dataset experiments

Do not apply the CIC-DDoS2019 model directly to CICIoT2023 columns solely because names resemble one another. Review extraction procedure, units, missingness, label semantics and feature definitions. If that representation cannot be justified, train a separate within-dataset replication and report it separately. E5 transfer remains NOT VALIDATED in this release.
