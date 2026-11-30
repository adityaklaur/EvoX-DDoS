from pathlib import Path
from datetime import datetime, timezone
import importlib.metadata
import os
import platform
try:
    import resource
except ImportError:
    resource = None
import sys
import time
import joblib
import numpy as np
import pandas as pd
from .artifacts import write_json, file_manifest
from .data import validate_dataset
from .monitor import EvoXMonitor
from .fusion import RiskFusion, BASELINES
from .evaluation import classifier_metrics, annotate_windows, monitoring_metrics, paired_capture_bootstrap
from .plots import build_figures


def run(frame, features, config, out, source, input_provenance=None):
    start = time.perf_counter()
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Output directory is not empty: {out}. Choose a new --out to preserve run evidence.")
    audit = validate_dataset(frame, features)
    parts = {p: g.reset_index(drop=True) for p, g in frame.groupby("partition", sort=False)}
    out.mkdir(parents=True, exist_ok=True)
    print(f"Validated {len(frame):,} rows; fitting training and reference stages", flush=True)
    model = EvoXMonitor(features, config).fit(parts)
    fit_seconds = time.perf_counter()-start
    scale_scores = model.score(parts["fusion_scale"])
    scaling, _ = model.windows(parts["fusion_scale"], scale_scores)
    threshold_scores = model.score(parts["threshold_cal"])
    thresholds, threshold_tail = model.windows(parts["threshold_cal"], threshold_scores)
    fusion = RiskFusion(config).fit_scaling(scaling).fit_thresholds(thresholds)
    summary = {"project_version": "0.3.0", "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": source, "research_status": "SYNTHETIC SOFTWARE VERIFICATION ONLY" if source == "synthetic" else "SUPPLIED DATA; PROVENANCE AND CAPTURE INDEPENDENCE REQUIRE REVIEW",
        "config": config.asdict(), "features": features, "data_audit": audit,
        "input_provenance": input_provenance, "thresholds": fusion.thresholds,
        "calibration_window_counts": fusion.calibration_counts, "calibration_escalation_rates": fusion.calibration_rates,
        "excluded_calibration_windows": fusion.excluded_calibration_windows, "threshold_tail_rows": threshold_tail,
        "novelty_threshold": getattr(model,"novelty_threshold",None),
        "classification_threshold": model.classifier.threshold, "conformal_quantile": model.conformal.threshold,
        "conformal_mode": config.conformal_mode,
        "conformal_class_thresholds": getattr(model.conformal,"class_thresholds",None),
        "conformal_alpha": config.alpha, "validation_error": model.classifier.validation_error,
        "reference_fit_counts": model.ccred.fit_counts, "reference_eval_counts": model.ccred.ref_counts,
        "classification": {}, "monitoring": {}, "paired_comparisons": {}, "performance": {},
        "software": {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "scipy", "scikit-learn", "xgboost", "shap", "streamlit", "pytest")},
        "environment": {"python": sys.version, "platform": platform.platform(), "cpu_count": os.cpu_count(), "device": "CPU"},
        "experiments": {"E1": "synthetic only" if source == "synthetic" else "executed on supplied data; exploratory row partitions",
            "E2": "synthetic family holdout" if source == "synthetic" else "executed family holdout; held-out families excluded from development",
            "E3": "NOT RUN: no authenticated temporal protocol", "E4": "synthetic mixture control" if source == "synthetic" else "executed disjoint 90% attack simulated mixture",
            "E5": "NOT RUN: cross-dataset harmonization not validated", "E6": "nine internal baselines executed",
            "E7": "CPU batch timing and process peak memory recorded"},
        "limitations": ["Risk/trust indices are not calibrated probabilities of model correctness.",
            "Nominal 1% per-window calibration does not guarantee a deployment or sequential false-alarm rate.",
            "Marginal Wasserstein distances do not detect every joint-distribution shift.",
            "Published external drift detectors are not reproduced by these internal baselines.",
            "No real-dataset efficacy or novelty claim is supported by the synthetic demonstration."]}
    comparison_rows, metric_rows = [], []
    for partition, test in parts.items():
        if not partition.startswith("test_"):
            continue
        print(f"Evaluating {partition}: {len(test):,} rows", flush=True)
        tick = time.perf_counter()
        scores = model.score(test)
        windows, dropped = model.windows(test, scores)
        windows = fusion.evaluate(windows)
        inference_seconds = time.perf_counter()-tick
        windows, events = annotate_windows(windows, test, scores, config, model.classifier.validation_error)
        summary["classification"][partition] = classifier_metrics(test, scores)
        summary["monitoring"][partition] = {}
        for method in BASELINES:
            m = monitoring_metrics(windows, events, test, scores, method)
            summary["monitoring"][partition][method] = m
            comparison_rows.append(dict(partition=partition, method=method, **m))
        for baseline in ("u_plus_n", "u_n_raw_shap", "class_shap"):
            summary["paired_comparisons"][f"{partition}__vs__{baseline}"] = paired_capture_bootstrap(
                windows, b=baseline, repeats=config.bootstrap_repeats, seed=config.seed)
        if source in ("supplied_exploratory", "iot_exploratory", "reliability_reanalysis"):
            for baseline in ("u_plus_n", "u_n_raw_shap", "class_shap"):
                summary["paired_comparisons"][f"{partition}__vs__{baseline}"] = {"status": "not_identifiable", "reason": "No independent capture metadata; simulated windows are not research replicates."}
        summary["performance"][partition] = {"rows": len(test), "scoring_and_window_seconds": inference_seconds,
            "flows_per_second": len(test)/inference_seconds, "shap_seconds": scores["shap_seconds"],
            "base_seconds": scores["base_seconds"], "residual_seconds": scores["residual_seconds"], "dropped_tail_rows": dropped}
        predictions = model.prediction_frame(test, scores)
        predictions.to_parquet(out/f"{partition}_predictions.parquet", index=False)
        windows.drop(columns="row_indices").to_csv(out/f"{partition}_windows.csv", index=False)
        np.savez_compressed(out/f"{partition}_explanations.npz", shap=scores["shap"], residuals=scores["residuals"], bias=scores["bias"])
        metric_rows.append({"partition": partition, **{k: v for k, v in summary["classification"][partition].items() if not isinstance(v, (list, dict))}})
        if partition == "test_known":
            pd.DataFrame({"feature": features, "mean_abs_shap": np.abs(scores["shap"]).mean(axis=0)}).to_csv(out/"global_importance.csv", index=False)
    pd.DataFrame(comparison_rows).to_csv(out/"monitor_comparison.csv", index=False)
    pd.DataFrame(metric_rows).to_csv(out/"classification_metrics.csv", index=False)
    pd.DataFrame([{ "comparison": name, **row} for name, row in summary["paired_comparisons"].items()]).to_csv(out/"paired_comparisons.csv", index=False)
    joblib.dump({"monitor": model, "fusion": fusion, "source": source}, out/"model_bundle.joblib", compress=3)
    model.classifier.model.save_model(out/"xgboost_model.json")
    write_json(out/"feature_schema.json", {"features": features, "output_scale": "raw log-odds"})
    write_json(out/"config.json", config.asdict())
    frame[[c for c in ("row_id", "partition", "capture_id", "sequence", "attack_family", "label") if c in frame]].to_parquet(out/"partition_assignments.parquet", index=False)
    ref_arrays = {f"{k[0]}_{k[1]}" if isinstance(k, tuple) else k: v for k, v in model.ccred.references.items()}
    np.savez_compressed(out/"reference_distributions.npz", **ref_arrays)
    summary["fit_seconds"] = fit_seconds
    summary["total_seconds_before_plots"] = time.perf_counter()-start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None
    summary["process_peak_rss_mib"] = peak/(1024*1024 if sys.platform == "darwin" else 1024) if peak is not None else None
    write_json(out/"summary.json", summary)
    build_figures(out, summary)
    write_json(out/"file_manifest.json", file_manifest(out))
    print(f"RUN COMPLETE: {out.resolve()}\nSource: {source}; evidence: {summary['research_status']}", flush=True)
    return summary
