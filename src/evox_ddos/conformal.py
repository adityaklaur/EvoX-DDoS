"""Label-conditional candidate p-values using a pooled split-conformal reference.

These are candidate-label p-values, NOT Mondrian/class-conditional coverage.
The coverage statement is marginal and requires exchangeability.
"""
import math
import numpy as np


def finite_sample_threshold(scores, alpha):
    scores = np.sort(np.asarray(scores, dtype=float))
    if not 0 < alpha < 1 or not len(scores) or not np.isfinite(scores).all():
        raise ValueError("Finite nonempty calibration scores and alpha in (0,1) required")
    k = math.ceil((len(scores) + 1) * (1 - alpha))
    return float(scores[k - 1]) if k <= len(scores) else float("inf")


class SplitConformal:
    def __init__(self, alpha=0.1, mode="pooled"):
        if mode not in ("pooled", "class_conditional"):
            raise ValueError("Unsupported conformal mode")
        self.alpha, self.mode = alpha, mode

    def fit(self, probability_attack, y):
        p, y = np.asarray(probability_attack), np.asarray(y, int)
        if p.shape != y.shape or not set(np.unique(y)).issubset({0, 1}):
            raise ValueError("Conformal calibration requires matching binary labels")
        if np.any((p < 0) | (p > 1)) or not np.isfinite(p).all():
            raise ValueError("Invalid probabilities")
        self.scores = np.sort(np.where(y == 1, 1 - p, p))
        self.threshold = finite_sample_threshold(self.scores, self.alpha)
        if getattr(self, "mode", "pooled") == "class_conditional":
            if set(np.unique(y)) != {0, 1}:
                raise ValueError("Class-conditional calibration needs both classes")
            raw = np.where(y == 1, 1-p, p)
            self.class_scores = [np.sort(raw[y == c]) for c in (0, 1)]
            self.class_thresholds = np.array([finite_sample_threshold(v,self.alpha) for v in self.class_scores])
        return self

    def predict(self, probability_attack):
        p = np.asarray(probability_attack, float)
        candidates = np.column_stack([p, 1 - p])
        # Conservative ties: count calibration scores >= candidate score.
        pv = (1 + len(self.scores) - np.searchsorted(self.scores, candidates, side="left")) / (len(self.scores) + 1)
        if getattr(self, "mode", "pooled") == "class_conditional":
            pv = np.column_stack([(1+len(ref)-np.searchsorted(ref,candidates[:,c],side="left"))/(len(ref)+1)
                                  for c,ref in enumerate(self.class_scores)])
            sets = candidates <= self.class_thresholds
        else:
            sets = candidates <= self.threshold
        return {"pvalues": pv, "sets": sets, "set_size": sets.sum(axis=1),
                "U": 1 - pv.max(axis=1)}

