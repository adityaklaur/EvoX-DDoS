"""Held-out residual explanation reference and marginal Wasserstein drift.

reference_fit learns m_c; independent reference_eval defines all drift references.
No estimator is refitted on reference_eval or test records.
"""
import numpy as np
from scipy.stats import wasserstein_distance
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler


def marginal_distance(current, reference, scale):
    if len(current) == 0:
        return float("nan")
    return float(np.mean([wasserstein_distance(current[:, j], reference[:, j]) / scale[j]
                          for j in range(current.shape[1])]))


def stable_scale(x):
    # Prevent exploding scores for effectively constant SHAP coordinates.
    return np.maximum(np.std(x, axis=0), 0.05)


class CCRED:
    def __init__(self, config):
        self.config = config

    def fit_expectation(self, shap, uncertainty, novelty, pred):
        self.models = {}
        context = np.column_stack([uncertainty, novelty])
        self.fit_counts = {}
        for c in (0, 1):
            mask = pred == c
            self.fit_counts[c] = int(mask.sum())
            if mask.sum() < 20:
                raise ValueError(f"Need >=20 reference_fit predictions for class {c}")
            self.models[c] = make_pipeline(PolynomialFeatures(2, include_bias=False),
                StandardScaler(), Ridge(alpha=self.config.ridge_alpha))
            self.models[c].fit(context[mask], shap[mask])
        return self

    def residuals(self, shap, uncertainty, novelty, pred):
        expected = np.zeros_like(shap, dtype=float)
        context = np.column_stack([uncertainty, novelty])
        for c in (0, 1):
            mask = pred == c
            if mask.any():
                expected[mask] = self.models[c].predict(context[mask])
        return shap - expected

    def fit_reference(self, x, shap, residuals, pred):
        rng = np.random.default_rng(self.config.seed)
        self.references, self.scales = {}, {}
        self.ref_counts = {}
        for c in (0, 1):
            ix = np.flatnonzero(pred == c)
            if len(ix) < 20:
                raise ValueError(f"Need >=20 independent reference_eval predictions for class {c}")
            ix = rng.choice(ix, min(len(ix), self.config.reference_cap_per_class), replace=False)
            self.ref_counts[c] = len(ix)
            for name, values in (("shap", shap), ("residual", residuals)):
                self.references[name, c] = values[ix].copy()
                self.scales[name, c] = stable_scale(values[ix])
        ix = rng.choice(len(x), min(len(x), 2*self.config.reference_cap_per_class), replace=False)
        for name, values in (("input", x), ("raw_shap", shap)):
            self.references[name] = values[ix].copy()
            self.scales[name] = stable_scale(values[ix])
        return self

    def anomalies(self, residuals, pred):
        scores = np.zeros(len(pred))
        for c in (0, 1):
            mask = pred == c
            if mask.any():
                ref = self.references["residual", c]
                scores[mask] = np.sqrt(np.mean(((residuals[mask] - ref.mean(axis=0)) /
                                                self.scales["residual", c])**2, axis=1))
        return scores

    def window(self, x, shap, residuals, pred):
        result = {"input": marginal_distance(x, self.references["input"], self.scales["input"]),
                  "raw_shap": marginal_distance(shap, self.references["raw_shap"], self.scales["raw_shap"])}
        enough = all(np.sum(pred == c) >= self.config.min_class_count for c in (0, 1))
        for field, name in (("class_shap", "shap"), ("ccred", "residual")):
            vals = []
            for c in (0, 1):
                mask = pred == c
                current = (shap if name == "shap" else residuals)[mask]
                value = marginal_distance(current, self.references[name, c], self.scales[name, c]) if len(current) >= self.config.min_class_count else float("nan")
                result[f"{field}_{c}"] = value
                vals.append(value)
            # Fixed class weights, independent of current class mixture.
            result[field] = float(np.mean(vals)) if enough else float("nan")
        result["eligible"] = enough
        return result

