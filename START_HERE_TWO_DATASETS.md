# EvoX DDoS two dataset edition

This edition adds an executed CICIoT2023 evaluation to the previous CIC-DDoS2019 project. Read `docs/iot_results.md` and `paper/EvoX_IoT_Evaluation.docx` for findings. This remains an exploratory research prototype. E3 genuine temporal validation and E5 direct model transfer are not complete.

## Open the dashboard

Use Python 3.12. From this project folder:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
python -m streamlit run app/streamlit_app.py
```

Select the dataset in the sidebar. `EvoX_Supplied_Results.html` and `EvoX_IoT_Results.html` are saved-results viewers; they do not execute models.

## Reproduce the IoT experiment

The full 718 MB source file is not bundled. Its source URL, cleaning report, hash and all source group counts are included under `provenance/`.

```bash
python scripts/download_iot.py
python scripts/run_iot.py --data data/raw_iot/ciciot2023.parquet --out results/iot_rerun
python -m pytest -q
```

Output run folders must be new or empty. The complete seed-42 prepared subset is also included. Seeds 43 and 44 varied source assignments and development splits using the same seed-42 sampled pool. Their result summaries and comparison tables are included; these repeats are not independent replications. To reproduce those exact repeats, first create the seed-42 pool using the command above, then run:

```bash
python scripts/run_iot.py --data data/raw_iot/ciciot2023.parquet --reuse-sample --seed 43 --out results/iot_rerun43
python scripts/run_iot.py --data data/raw_iot/ciciot2023.parquet --reuse-sample --seed 44 --out results/iot_rerun44
```

Each invocation overwrites the prepared-data folder; completed run folders retain their own assignments and artifacts. Use distinct `--prepared-dir` folders with copies of `sampled.parquet` and `sampling_audit.json` to retain each prepared version.

## Inference

```bash
python -m evox_ddos.cli predict --model results/iot/model_bundle.joblib --csv data/iot/inference_sample.csv --out results/iot_new_predictions
```

Supply all features listed in the chosen model's feature schema. Never feed the CICIoT2023 schema directly into the CIC-DDoS2019 model. Load only trusted local model files.

## Monitoring availability

The primary CCRED score remains unavailable when either predicted class has fewer than five records in a window. An additional operational recommendation uses the separately calibrated uncertainty-plus-novelty monitor in that case. The output explicitly names the method and keeps the original CCRED ablation results unchanged.

## Evidence and limitations

43 automated tests passed. Both saved datasets passed all 24 dashboard page/scenario checks, plus the dataset selector. Linux CPU execution was checked; Windows/macOS installation was not executed here.

The new IoT model is fitted independently. Source files used for final testing are excluded from every development stage. The four benign source files do not support seven fully source-independent development roles; those roles share source groups but have distinct unique predictor rows. Duplicate checks apply to the sampled pool, not a global unique-row census of all 46.8 million records. All monitoring windows are shuffled simulations. See `docs/feature_compatibility.md` for why E5 remains unresolved.

This is a historical edition note. The manuscript is now consolidated in `paper/EvoX_Consolidated_Research_Manuscript.docx`; current status and validation are in `START_HERE_RELIABILITY.md`. Research validation gaps remain.
