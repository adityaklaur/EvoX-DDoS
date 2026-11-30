# EvoX-DDoS

**Working offline research prototype — version 0.2.0.**

This project was built and executed inside ChatGPT Work without connecting a Mac, GitHub, or cloud account. It contains an XGBoost classifier, split-conformal prediction, kNN novelty, exact TreeSHAP explanations, class-conditioned residual explanation drift (CCRED), calibrated window monitoring, nine baseline comparisons, and an eight-view Streamlit dashboard.

**The included data and all included experiment results are synthetic. No authentic CIC-DDoS2019 or CICIoT2023 experiments were run. The manuscript is a methods and software-verification draft, not a submission-ready research paper.**

## View the included results immediately

Open `EvoX_DDoS_Offline_Demo.html` in a browser. It is a self-contained interactive results viewer with all JavaScript embedded; it does not train models or require Python, an account, an API key, or an internet connection. The editable Streamlit application adds flow CSV inference and more diagnostics.

## Install and open the full dashboard

Use **Python 3.12** (the tested interpreter). The pinned XGBoost and SHAP packages require at least Python 3.12. Linux CPU execution was verified; macOS installation has not been executed in this workspace.

```bash
cd evox-ddos
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m streamlit run app/streamlit_app.py
```

On a Mac, `bash scripts/start_mac.sh` performs the environment setup and launches the dashboard. Installing dependencies requires package downloads; subsequent demo and inference operations run offline. Open the local URL printed by Streamlit. The dashboard defaults to the already-completed `results/demo` run.

The dashboard includes Overview, Classification, Conformal uncertainty, OOD novelty, SHAP explanations, CCRED drift, Joint risk and alerts, and Experiments. It accepts compatible flow CSVs for inference. The supplied model was trained on generated data; do not use it as a real-network detector.

## Reproduce the demonstration

```bash
python -m evox_ddos.cli demo --config config/default.yaml --out results/demo_new
python -m pytest -q
python scripts/verify_environment.py
```

The demo creates 35,872 generated flows and fits/calibrates all stages. Output folders must be new or empty so an old run is not silently overwritten. The demo data file is deterministic for a seed; use `--save-data data/demo/second_run.parquet` to keep a separate copy.

## Use real datasets

Start with `docs/data_protocol.md`. Download CSV flow data from the official dataset sources yourself, or provide them to a later Work task. The project does not require account connections. Large datasets may need to be supplied as manageable archives or executed on a machine with enough memory.

```bash
python -m evox_ddos.cli audit --csv-dir data/raw/cicddos2019 --out data/raw/audit.json
python -m evox_ddos.cli prepare --manifest data/raw/captures.csv --features config/cic_features.json --dataset cicddos2019 --out data/prepared.parquet
python -m evox_ddos.cli run --data data/prepared.parquet --features config/cic_features.json --config config/default.yaml --out results/real_run_001
```

`config/cic_features.json` must contain your explicitly reviewed normalized feature names. The included `config/demo_features.json` is the fixture schema, not a claim that these exact columns exist in every CIC CSV. The manifest needs `path,capture_id,partition`; paths are relative to the manifest. Use independently justified captures for each partition. Do not invent independence by assigning different IDs to related attack files. Raw ingestion has fixture tests, but authentic ingestion and efficacy remain unverified.

Required partitions: `train`, `model_val`, `conformal_cal`, `reference_fit`, `reference_eval`, `fusion_scale`, `threshold_cal`, `test_known`, `test_unseen`. Optional named test partitions include `test_shift` and `test_mixture`. The held-out family must be absent from every development partition. The default requires at least 99 eligible threshold windows and 20 scaling windows, each with at least 5 predictions per class. If independent captures cannot support these roles, a redesigned grouped cross-fitting protocol is needed; the program does not silently substitute random row splitting.

## Predict a new batch

```bash
python -m evox_ddos.cli predict --model results/demo/model_bundle.joblib --csv data/demo/inference_sample.csv --out results/prediction_new
```

Input needs all saved feature columns. Labels are optional. Preserve `capture_id` and `sequence` when known; otherwise the CSV is treated as one ordered batch. Short batches still produce per-flow predictions; reliability status requires complete windows. Load only trusted, self-created joblib bundles.

## How monitoring works

Training data fits median imputation, standardization, XGBoost and the kNN reference. `model_val` selects an F1-maximizing decision threshold from 0.05–0.95 and supplies the predeclared degradation baseline error. Conformal scores use their own calibration split. CCRED fits separate polynomial ridge regressions per predicted class on `reference_fit`, then constructs residual distributions from untouched `reference_eval` rows. All explanations use raw log-odds.

Complete non-overlapping windows stay within captures. Window U and N are means; explanation drift is the mean standardized marginal Wasserstein distance. Class-conditioned distances use fixed equal class weights. Underrepresented classes produce an explicit insufficient-data status. Risk averages smoothed stable-window percentile ranks of U, N and CCRED. Scaling and alert thresholds use separate partitions. Thresholds are calibrated at nominal 5% warning and 1% escalation rates per eligible window, with conservative ties. These are nominal targets; achieved rates differ and are saved. Risk and `1-risk` are indices, not probabilities of correctness.

Nine comparators: U, N, input drift, pooled SHAP drift, class-conditioned SHAP drift, U+N, U+N+pooled SHAP, CCRED, and U+N+CCRED. Results include scoring availability, held-out null alert rates, event diagnostics, high-confidence-error capture, capture-level paired bootstrap intervals and runtime. Published competing detectors are not reproduced by these internal baselines.

## Main files

| Path | Contents |
|---|---|
| `src/evox_ddos/` | Import, validation, training, monitoring, evaluation and CLI |
| `app/streamlit_app.py` | Interactive dashboard and CSV inference |
| `tests/` | Scientific invariants, import, serialization and dashboard tests |
| `results/demo/summary.json` | Machine-readable executed results and provenance |
| `results/demo/model_bundle.joblib` | Fitted preprocessing, classifier, conformal, kNN, CCRED and fusion |
| `results/demo/xgboost_model.json` | XGBoost model in native JSON format |
| `results/demo/*predictions.parquet` | Every evaluated flow, explanation and prediction set |
| `results/demo/*windows.csv` | Per-window metrics, risk and status |
| `results/demo/figures/` | Reproducible charts derived from the run |
| `validation/` | Actual pytest, inference and server check evidence |
| `paper/` | Manuscript draft, verified references and generated DOCX |
| `docs/completion_report.md` | Acceptance gates and remaining research work |

## Research status

To rebuild the portable HTML viewer, run `python scripts/build_offline_demo.py`. To rebuild the manuscript from this synthetic run, install `paper/requirements-docs.txt` and run `python scripts/build_manuscript.py`. Both builders consume saved results and label their output as synthetic. The manuscript builder deliberately refuses a non-synthetic summary; write and review an authentic-data results narrative after those experiments exist.

The first run demonstrates functioning software and also limitations: unseen generated traffic can trigger alarms while classification remains accurate. Synthetic class-mixture changes can trigger alerts as well. Neither classification accuracy nor alert volume proves CCRED is a useful degradation detector. Authentic capture-aware experiments, additional seeds, reviewed label/feature provenance, reproduced external baselines, and meaningful matched-operating-point comparisons remain necessary. Genuine temporal evaluation and CICIoT2023 transfer are not validated.

The original supplied specification is retained in `docs/original_specification.txt`. The illustrative feature means were adapted from the earlier v0.1 prototype; its demo generator is preserved in `provenance/original_demo_data.py`. Old models/results were not reused as new evidence.
