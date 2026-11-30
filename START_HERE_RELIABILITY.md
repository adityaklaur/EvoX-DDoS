# EvoX-DDoS reliability study edition

This edition completes the authorized reliability investigation and consolidates the research manuscript. It includes negative results and is not evidence that all research requirements are satisfied. Start with `paper/EvoX_Consolidated_Research_Manuscript.docx` or its Markdown counterpart and `docs/reliability_completion.md`.

## Run the dashboard

Use Python 3.12, the tested interpreter. From this project directory:

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m streamlit run app/streamlit_app.py
```

The sidebar selects six original/control runs. Each offers eight views and three scenarios. The original runs remain the defaults; control runs are marked exploratory. Linux execution was tested; native Windows/macOS installation was not executed here.

## Findings

| IoT held-out attack evaluation | Accuracy | Conformal coverage |
|---|---:|---:|
| Original, 38 features | 100.00% | 49.33% |
| Original classifier, remove packet_count and total_sum | 93.50% | 48.48% |
| Development-selected classifier, 36 features, pooled | 76.85% | 47.48% |
| Development-selected classifier, 36 features, class-conditional | 76.85% | 48.00% |

These pools are balanced binary evaluations, not deployment prevalences. Every eligible unknown-family window escalated in all four runs. This does not show that the monitor distinguishes accurate classification from classifier degradation. Class-conditional calibration did not consistently improve coverage; pooled calibration remains the software default. Removing two fields is an aggregation sensitivity control, not proof that every collection artifact has been removed.

For CIC-DDoS2019, grouped development validation selected the original classifier; the optional class-conditional control worsened unseen-pool coverage and known-pool alerting. Historical seed sensitivity therefore remains unresolved. A post-hoc threshold table is diagnostic only; no threshold was promoted using final-test labels.

## Reproduce the controls

Seed-42 prepared subsets are bundled. Use a new or empty output directory. The commands below consume only training/model-validation roles for selection; held-out historical tests are evaluated afterward and remain exploratory because their earlier results had already been inspected.

```bash
python scripts/reliability_study.py --dataset ddos --out results/new_ddos_conditional
python scripts/reliability_study.py --dataset iot --out results/new_iot_conditional
python scripts/reliability_study.py --dataset iot --selected-config results/iot_development_selection.json --mode pooled --out results/new_iot_pooled
python scripts/reliability_study.py --dataset iot --selected-config results/iot_original_fixed.json --mode pooled --out results/new_iot_exclusion_only
python scripts/reliability_study.py --dataset ddos --selected-config results/ddos_development_selection.json --mode pooled --out results/new_ddos_pooled
python -m pytest -q
python scripts/check_reliability_dashboard.py
python scripts/consolidate_paper.py
```

Selection commands regenerate the corresponding `results/*_development_selection.json`; archive that small file first if preserving a prior selection record. The manuscript generator reads the bundled canonical run directories. New result directory names are not automatically incorporated.

The full IoT source, full sampled reservoir and secondary-seed fitted models are omitted from the package. Primary seed-42 prepared subsets, original/control models, predictions and all seed summaries are retained. See `START_HERE_TWO_DATASETS.md` for full-source download/sampling and `START_HERE.md` for the supplied DDoS source. `package_manifest.json` lists exact packaged bytes.

## New-batch inference

```bash
python -m evox_ddos.cli predict --model results/iot_feature_control/model_bundle.joblib --csv data/iot/inference_sample.csv --out results/new_predictions
```

Use the feature schema from the chosen model; unrelated extra columns are ignored. IoT and DDoS schemas cannot be interchanged. Monitoring requires complete windows; this package does not capture live traffic.

## Verification

48 automated tests passed. All 144 dashboard page/scenario combinations and six run selectors passed. The consolidated nine-page manuscript was rendered and visually reviewed. These are engineering checks, not proof of scientific effectiveness.
