# EvoX-DDoS reliability study edition

Start with [START_HERE_RELIABILITY.md](START_HERE_RELIABILITY.md) for installation, results and reproduction commands. The current research narrative is [the consolidated manuscript](paper/EvoX_Consolidated_Research_Manuscript.md), also available as a DOCX in `paper/`.

This working offline research prototype includes real CIC-DDoS2019 and CICIoT2023 evaluations, XGBoost, conformal prediction, novelty scoring, TreeSHAP, residual explanation drift, nine monitoring comparisons and an eight-view Streamlit dashboard. Version 0.5.0 adds grouped development selection, aggregation-feature controls and optional class-conditional conformal calibration.

The reliability investigation is complete for these available exports; it does not establish a reliable detector or finish the original research validation. Controls exposed sensitivity and did not consistently improve reliability. Pooled calibration remains the default. Genuine temporal validation, direct cross-dataset model transfer and independent confirmation remain outstanding; see [completion status](docs/reliability_completion.md).

All retained original and revised outputs are labelled separately. Historical reports describe the evidence available when written. `docs/README_historical_synthetic.md` and the original offline demo describe only the early synthetic prototype and are superseded by this edition. The two dataset supplements remain useful provenance records, while the consolidated manuscript is the current paper draft.

## Web console

A React dashboard backed by a local FastAPI server is in `frontend/` and `api/`. See [frontend/README.md](frontend/README.md) to run it; it requires `requirements-api.txt` in addition to `requirements.txt`.
