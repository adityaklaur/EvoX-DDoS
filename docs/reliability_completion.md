# Current completion status — 18 November 2026

## Completed in this revision

- Development-only selection among three classifier configurations, using three source-group folds for CIC-DDoS2019 and two for CICIoT2023. Outer validation sources are withheld from fitting and threshold selection.
- IoT aggregation-feature sensitivity controls excluding packet_count and total_sum, including an original-classifier exclusion-only control.
- Optional class-conditional split conformal calibration with conservative finite-sample thresholds and old-model compatibility. Pooled calibration remains the default because results did not justify promotion.
- Five executed control runs, saved models and numerical outputs; explicit exploratory provenance for historical-test reanalysis.
- Historical threshold sensitivity diagnosis, kept separate from development selection.
- Six-run dashboard, consolidated nine-page research manuscript, updated reproduction instructions and validation evidence.

## Still required to complete the original research claims

| Requirement | Current evidence | What is needed |
|---|---|---|
| Stable reliability monitoring | High false alerts/poor shifted coverage in several pools; negative controls recorded | Revised monitor hypothesis with independent development/evaluation, degradation and nondegradation controls at matched achieved false-alarm rates |
| Genuine temporal evaluation (E3) | Shuffled simulated windows only | Timestamped ordered captures or raw traffic with verified chronology and session boundaries |
| Direct cross-dataset transfer (E5) | Separate models trained for each dataset | Validated common feature definitions/units or common extraction from both raw datasets; freeze source model before target evaluation |
| Independent statistical confirmation | Seeds share data; source independence limited | Untouched confirmation data and enough independent benign/attack sessions for uncertainty estimates |
| External baseline comparison | Nine internal monitoring comparators | Reproduced relevant external detectors with fair matched-operating-point comparisons |
| Final research submission | Consolidated methods/results/limitations draft complete | Resolve empirical gaps, researcher review and target venue formatting |

The available source exports cannot establish real chronology or equivalent cross-dataset features. More analysis of the same historical tests cannot create independent confirmation. Additional raw/timestamped/session-labelled data is the principal external input needed for those goals. No account connection or user action is needed merely to inspect this deliverable.

The implementation runs; the original project is not fully empirically validated. A completed investigation with negative findings is not a validated reliability improvement.
