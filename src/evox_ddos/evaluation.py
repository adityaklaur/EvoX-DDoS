"""Retrospective evaluation, called only after label-free scores are frozen."""
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
    confusion_matrix, f1_score, log_loss, precision_score, recall_score, roc_auc_score)


def classifier_metrics(frame, scores):
    y, pred, p = frame.label.to_numpy(int), scores["prediction"], scores["prob_attack"]
    cm = confusion_matrix(y, pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    ece = 0.0
    for lo in np.linspace(0, .9, 10):
        sel = (p >= lo) & (p < lo+.1 if lo < .89 else p <= 1)
        if sel.any():
            ece += sel.mean() * abs(y[sel].mean()-p[sel].mean())
    return {"n": len(y), "accuracy": float(accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else None,
        "average_precision": float(average_precision_score(y, p)) if y.any() else None,
        "false_positive_rate": float(fp/(tn+fp)) if tn+fp else None,
        "brier_score": float(brier_score_loss(y, p)), "ece_10": float(ece),
        "log_loss": float(log_loss(y, p, labels=[0, 1])), "confusion_matrix": cm.tolist(),
        "conformal_coverage": float(scores["sets"][np.arange(len(y)), y].mean()),
        "mean_set_size": float(scores["set_size"].mean()),
        "empty_set_rate": float((scores["set_size"] == 0).mean()),
        "family_recall": {str(f): float((pred[g.index] == g.label.to_numpy()).mean())
                          for f, g in frame.reset_index(drop=True).groupby("attack_family")}}


def annotate_windows(windows, frame, scores, config, baseline_error):
    """Label-dependent diagnostics, never inputs to live monitoring."""
    result = windows.copy()
    y, pred = frame.label.to_numpy(int), scores["prediction"]
    result["error_rate"] = [float((y[ix] != pred[ix]).mean()) for ix in result.row_indices]
    result["degraded_candidate"] = result.error_rate > baseline_error + config.degradation_delta
    result["degraded"] = False
    result["event_id"] = ""
    events = []
    for capture, g in result.groupby("capture_id", sort=False):
        indices = g.sort_values("window_index").index.to_numpy()
        run = []
        sequences = []
        for i in indices:
            if bool(result.at[i, "degraded_candidate"]):
                run.append(i)
            else:
                if len(run) >= config.degradation_sustain:
                    sequences.append(run)
                run = []
        if len(run) >= config.degradation_sustain:
            sequences.append(run)
        for j, run in enumerate(sequences):
            name = f"{capture}:event{j}"
            result.loc[run, "degraded"] = True
            result.loc[run, "event_id"] = name
            events.append({"event_id": name, "indices": run})
    return result, events


def monitoring_metrics(windows, events, frame, scores, method):
    alert = windows[f"{method}_alert"].to_numpy(float)
    valid = np.isfinite(alert)
    warned = alert == 1
    degraded = windows.degraded.to_numpy(bool)
    event_delays = []
    for event in events:
        ids = np.asarray(event["indices"], int)
        detected = np.flatnonzero(warned[ids])
        if len(detected):
            event_delays.append(int(detected[0]))
    flow_alerts = np.full(len(frame), np.nan)
    for i, ix in enumerate(windows.row_indices):
        flow_alerts[ix] = alert[i]
    hc_error = ((scores["prediction"] != frame.label.to_numpy(int)) &
                (np.maximum(scores["prob_attack"], 1-scores["prob_attack"]) >= .9))
    hc_eligible = hc_error & np.isfinite(flow_alerts)
    return {"windows": len(windows), "eligible_windows": int(valid.sum()),
        "availability": float(valid.mean()), "alert_rate": float(warned[valid].mean()) if valid.any() else None,
        "degradation_window_recall": float(warned[degraded & valid].mean()) if (degraded & valid).any() else None,
        "degradation_window_precision": float(degraded[warned].mean()) if warned.any() else None,
        "nondegraded_alert_rate": float(warned[(~degraded) & valid].mean()) if ((~degraded) & valid).any() else None,
        "events": len(events), "events_detected": len(event_delays),
        "event_detection_rate": len(event_delays)/len(events) if events else None,
        "median_detection_delay_windows": float(np.median(event_delays)) if event_delays else None,
        "high_confidence_errors": int(hc_error.sum()),
        "high_confidence_errors_eligible": int(hc_eligible.sum()),
        "high_confidence_error_capture": float((flow_alerts[hc_eligible] == 1).mean()) if hc_eligible.any() else None}


def paired_capture_bootstrap(windows, a="evox_ccred", b="u_plus_n", repeats=1000, seed=42):
    cols = [f"{a}_alert", f"{b}_alert"]
    common = windows.dropna(subset=cols).copy()
    if common.empty:
        return {"status": "insufficient_common_windows", "captures": 0}
    common["delta"] = common[cols[0]] - common[cols[1]]
    differences = common.groupby("capture_id").delta.mean().to_numpy()
    if len(differences) < 5:
        return {"status": "insufficient_captures", "captures": len(differences)}
    rng = np.random.default_rng(seed)
    samples = rng.choice(differences, size=(repeats, len(differences)), replace=True).mean(axis=1)
    return {"status": "computed", "estimand": f"capture-weighted alert rate: {a} minus {b}",
            "captures": len(differences), "paired_difference": float(differences.mean()),
            "ci95": np.quantile(samples, [.025, .975]).tolist(), "resamples": repeats,
            "note": "An alert-rate difference is not evidence of better degradation detection."}

