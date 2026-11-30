# EvoX-DDoS completion report

Version 0.2.0 was built and executed in this workspace without linking a local computer, GitHub repository or external account. It extends the supplied v0.1 synthetic prototype into a modular, tested implementation. The delivered project is a working research prototype; authentic-dataset effectiveness and publication readiness remain unvalidated.

## Acceptance evidence

| Gate | Result | Evidence |
|---|---|---|
| G1 Dependency installation and imports | PASS on Linux CPU and Python 3.12.14 | `requirements.txt`, `validation/installed_packages.json`; XGBoost 3.4.1, SHAP 0.54.1, Streamlit 1.67.0 |
| G2 Automated tests | PASS — 37 tests | `validation/pytest.log`, `validation/pytest.xml`; one unrelated AnyIO pytest deprecation warning |
| G3 Complete synthetic pipeline | PASS | `validation/demo_execution.log`, `results/demo/summary.json`; 35,872 generated rows across eleven partitions |
| G4 Streamlit starts and loads outputs | PASS | HTTP health 200 with body `ok`; `validation/streamlit_health.json`; AppTest exercises all eight views and scenario selection |
| G5 Authentic data ingestion and experiments | NOT RUN | No authentic CIC-DDoS2019 or CICIoT2023 CSVs were available; raw CSV adapters were tested with generated fixtures only |
| G6 Manuscript numbers and charts | PASS for synthetic verification | `validation/manuscript_check.json`; all four classification rows and nine baseline rows match the saved summary; seven DOCX pages rendered and visually checked |
| Unlabeled batch inference | PASS | `validation/inference.log`; 256 flows and four complete windows from the final saved bundle |
| Portable HTML viewer controls | PASS in DOM harness | All JavaScript parses; four scenarios × eight views, local explanation changes and 61 chart calls verified in `validation/offline_viewer_check.json` |
| Portable HTML full browser rendering | NOT RUN | Chromium could not launch under workspace socket restrictions; the DOM harness checks application controls and trace structure, not Plotly rendering |
| macOS installation | NOT RUN | A Python 3.12 setup script is included; execution here used Linux |

## Implemented behavior

The package includes strict CSV label mapping and capture/duplicate leakage guards, train-only imputation and scaling, a validated-threshold XGBoost classifier, split-conformal sets and p-values, bounded kNN novelty, exact raw-margin TreeSHAP, separate class-specific polynomial ridge regressors, held-out residual references, capture-local monitoring windows, nine baseline comparisons and independent normalization/threshold calibration. It saves every tested flow and window along with a reusable model bundle and native XGBoost JSON.

CCRED's reference residuals are out of sample relative to the expectation regressions. The implementation uses a distinct `reference_fit`/`reference_eval` design, not same-sample residual fitting. A meaningful calibration test checks that signals beyond the normalization reference range can still escalate. Final normalization uses interpolated empirical mid-ranks and exponential tails; the intermediate saturated-rank implementation is not the shipped model.

The Streamlit application includes all eight requested views, interactive filters, local/global explanations, reference residual comparisons, experiment tables, CSV downloads and compatible flow CSV inference. The separate HTML file is an offline results explorer, not a model execution engine. It embeds its data and chart library.

## Observed limitations

All reported efficacy numbers are synthetic. The held-out generated family had accurate classification but caused many alerts, despite zero prespecified degradation events. The full monitor also escalated some pure mixture-change windows. Standalone class-conditioned SHAP and CCRED were especially sensitive to that mixture scenario at this finite window size. These are negative findings, not evidence of superiority.

The code supports fixed held-out partitions; a grouped cross-fitting redesign is still needed if authentic capture independence cannot support all roles. File order is not verified chronology. Genuine temporal/capture-shift E3, cross-dataset E5, published external baseline reproductions, repeated authentic scenarios/seeds, real-time packet extraction, stateful long-running streaming and production deployment have not been completed.

Alert budgets are nominal per eligible window, not guarantees of future or sequential false-alarm behavior. Empirical ranks, finite stable windows and correlated captures limit precision. Marginal Wasserstein distances can miss changes in feature dependence. Risk and trust values are indices, not calibrated probabilities of model correctness.

## Deliverables and entry points

Open `EvoX_DDoS_Offline_Demo.html` for the saved-results explorer. Read `README.md` for installation, fresh-run commands and local dashboard startup. The full interactive application is `app/streamlit_app.py`; the fitted model and results are under `results/demo/`. The seven-page document is `paper/EvoX_DDoS_Methods_and_Verification_Draft.docx`, with Markdown and verified source records alongside it.

For the next research phase, supply authentic flow CSVs and defensible capture metadata. No account connection is required to provide files directly. Run the documented audit, preparation and experiment commands, then replace the pending research results with authentic evidence.
