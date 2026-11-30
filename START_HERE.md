# EvoX DDoS supplied dataset edition

This package extends the supplied prototype with executed experiments on the uploaded Parquet export. Read `docs/supplied_results.md` first for actual findings and remaining limitations. The scientific contribution is not yet validated.

## Install and open

Use Python 3.12. From this folder:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m streamlit run app/streamlit_app.py
```

The default dashboard reads `results/supplied`. `EvoX_Supplied_Results.html` is a saved-results viewer that opens without Python. It does not perform inference.

## Reproduce

Extract the original `archive.zip` supplied by the user to a folder named `raw_data`. Then:

```bash
python scripts/run_supplied.py --data-dir raw_data --out results/new_run --seed 42
python -m pytest -q
```

Repeat with seeds 43 and 44 and distinct output directories. The original full dataset is not duplicated in this package. The prepared seed-42 subset is included; run it directly using:

```bash
python -m evox_ddos.cli run --data data/supplied_42/prepared.parquet --features data/supplied_42/features.json --out results/reproduced
```

Use `run_supplied.py` for authoritative protocol-aware experiment labelling. The generic CLI cannot reconstruct missing capture metadata. Outputs must be written to empty folders. Seeds 43 and 44 include numerical summaries, logs and comparison tables; their bulky model and prediction files can be regenerated.

## New flow inference

```bash
python -m evox_ddos.cli predict --model results/supplied/model_bundle.joblib --csv new_flows.csv --out results/new_predictions
```

Column names are normalized. All features listed in `results/supplied/feature_schema.json` are required. Only load trusted local joblib files. The saved model is CPU-based and does not capture packets or block traffic.

## Interpretation

The original training/testing filename roles are preserved. Exact cross-role overlaps and conflicting binary labels are removed before fitting. Seven separate development roles are assigned by stratified rows, because timestamps and session/capture identifiers are absent. The `SIMULATED_POOL` identifiers describe shuffled evaluation pools, not independent captures. These controls prevent exact-row leakage but cannot rule out correlated-flow leakage. There are no defensible capture-level confidence intervals, genuine temporal event delays or CICIoT2023 transfer results.

Primary classification evaluations use balanced sampled test pools; their precision does not estimate natural deployment precision. Mixture evaluation uses 90% attack rows. Rare families may have little or no representation after sampling; examine per-family support. Internal monitoring baselines use a common nominal 1% calibration budget; achieved test false alarms must be reported separately.

The original demonstration results and manuscript are retained as historical synthetic verification, and are distinct from the supplied-data results. `docs/completion_report.md` describes the older version; the current status is in `docs/supplied_results.md`.
