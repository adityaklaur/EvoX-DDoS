"""Independent rank scaling and matched nominal per-window alarm budgets."""
import math
import numpy as np
from .conformal import finite_sample_threshold

BASELINES = {
    "uncertainty": ("U",), "novelty": ("N",), "input_drift": ("input",),
    "raw_shap": ("raw_shap",), "class_shap": ("class_shap",),
    "u_plus_n": ("U", "N"), "u_n_raw_shap": ("U", "N", "raw_shap"),
    "ccred_only": ("ccred",), "evox_ccred": ("U", "N", "ccred")}


def smooth_percentile(x, reference):
    """Monotone empirical mid-ranks with interpolated interior and exponential tails.

    Unsmoothed bounded ECDFs can create a threshold of exactly 1, disabling
    future alerts. Tails preserve ordering beyond the scale-reference extrema.
    This is a fixed normalization, not a probability or a conformal p-value.
    """
    x = np.asarray(x, float)
    unique, first, counts = np.unique(reference, return_index=True, return_counts=True)
    ranks = (first + counts / 2) / len(reference)
    result = np.interp(x, unique, ranks)
    tail_scale = max(float(np.std(reference)), float(np.ptp(reference))*.05,
                     abs(float(np.median(reference)))*1e-6, 1e-8)
    lo, hi = x < unique[0], x > unique[-1]
    result[lo] = ranks[0] * np.exp((x[lo]-unique[0])/tail_scale)
    result[hi] = 1 - (1-ranks[-1]) * np.exp(-(x[hi]-unique[-1])/tail_scale)
    result[~np.isfinite(x)] = np.nan
    return result


class RiskFusion:
    def __init__(self, config):
        self.config = config

    def fit_scaling(self, scale_windows):
        self.references = {}
        for k in {s for keys in BASELINES.values() for s in keys}:
            values = np.asarray(scale_windows[k], float)
            values = values[np.isfinite(values)]
            if len(values) < 20:
                raise ValueError(f"Need >=20 finite fusion_scale windows for {k}")
            self.references[k] = np.sort(values)
        return self

    def risk(self, windows, keys):
        ranks = []
        for k in keys:
            x = np.asarray(windows[k], float)
            ref = self.references[k]
            r = smooth_percentile(x, ref)
            ranks.append(r)
        return np.mean(ranks, axis=0)

    def fit_thresholds(self, threshold_windows):
        self.thresholds, self.calibration_counts, self.calibration_rates = {}, {}, {}
        # Same eligible windows for every method: avoids changing null population.
        eligible = np.isfinite(threshold_windows[list(self.references)]).all(axis=1)
        common = threshold_windows.loc[eligible]
        required = math.ceil(1 / self.config.escalation_alpha) - 1
        if len(common) < required:
            raise ValueError(f"Need >= {required} common eligible threshold_cal windows for alpha={self.config.escalation_alpha}; got {len(common)}")
        for method, keys in BASELINES.items():
            risk = self.risk(common, keys)
            self.thresholds[method] = {
                "warning": finite_sample_threshold(risk, self.config.warning_alpha),
                "escalation": finite_sample_threshold(risk, self.config.escalation_alpha)}
            self.calibration_counts[method] = len(risk)
            self.calibration_rates[method] = float(np.mean(risk > self.thresholds[method]["escalation"]))
        self.excluded_calibration_windows = int((~eligible).sum())
        return self

    def evaluate(self, windows):
        result = windows.copy()
        for method, keys in BASELINES.items():
            risk = self.risk(windows, keys)
            t = self.thresholds[method]
            valid = np.isfinite(risk)
            status = np.full(len(risk), "Normal", dtype=object)
            status[risk > t["warning"]] = "Warning"
            status[risk > t["escalation"]] = "Escalate"
            status[~valid] = "Insufficient data"
            result[f"{method}_risk"] = risk
            result[f"{method}_alert"] = np.where(valid, (risk > t["escalation"]).astype(float), np.nan)
            result[f"{method}_status"] = status
        result["risk"] = result.evox_ccred_risk
        result["trust_index"] = 1 - result.risk
        result["status"] = result.evox_ccred_status
        # Operational recommendation only; do not replace CCRED ablation results.
        full_valid = np.isfinite(result.risk)
        result["operational_method"] = np.where(full_valid, "evox_ccred", "u_plus_n")
        result["operational_risk"] = np.where(full_valid, result.risk, result.u_plus_n_risk)
        result["operational_status"] = np.where(full_valid, result.status, result.u_plus_n_status)
        return result
