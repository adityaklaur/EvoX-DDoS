import time
import numpy as np
import pandas as pd
from .preprocessing import Preprocessor
from .classifier import Classifier
from .conformal import SplitConformal
from .novelty import KNNNovelty
from .ccred import CCRED


class EvoXMonitor:
    def __init__(self, features, config):
        self.features, self.config = list(features), config
        self.preprocessor = Preprocessor(features)
        self.classifier = Classifier(config)
        self.conformal = SplitConformal(config.alpha, config.conformal_mode)
        self.novelty = KNNNovelty(config.knn_k, config.knn_reference_cap, config.seed, config.n_jobs)
        self.ccred = CCRED(config)

    def fit(self, partitions):
        train, val = partitions["train"], partitions["model_val"]
        self.preprocessor.fit(train)
        x, xv = self.preprocessor.transform(train), self.preprocessor.transform(val)
        self.classifier.fit(x, train.label.to_numpy(int), xv, val.label.to_numpy(int))
        self.novelty.fit(self.preprocessor.scaler.transform(x))
        cal = partitions["conformal_cal"]
        self.conformal.fit(self.classifier.probability(self.preprocessor.transform(cal)), cal.label.to_numpy(int))
        fit = self.base_scores(partitions["reference_fit"])
        self.ccred.fit_expectation(fit["shap"], fit["U"], fit["N"], fit["prediction"])
        ref = self.base_scores(partitions["reference_eval"])
        residuals = self.ccred.residuals(ref["shap"], ref["U"], ref["N"], ref["prediction"])
        self.novelty_reference = np.sort(ref["N"])
        self.novelty_threshold = float(np.quantile(self.novelty_reference, .99, method="higher"))
        self.ccred.fit_reference(ref["scaled"], ref["shap"], residuals, ref["prediction"])
        self.fit_row_ids = {p: tuple(partitions[p].row_id) for p in
                            ("train", "model_val", "conformal_cal", "reference_fit", "reference_eval")}
        return self

    def base_scores(self, frame):
        start = time.perf_counter()
        x = self.preprocessor.transform(frame)
        scaled = self.preprocessor.scaler.transform(x)
        p = self.classifier.probability(x)
        pred = (p >= self.classifier.threshold).astype(int)
        cp = self.conformal.predict(p)
        n = self.novelty.score(scaled)
        shap_start = time.perf_counter()
        shap, bias, margin = self.classifier.explain(x)
        shap_seconds = time.perf_counter() - shap_start
        return {"prob_attack": p, "prediction": pred, "U": cp["U"], "N": n,
                "set_size": cp["set_size"], "sets": cp["sets"], "pvalues": cp["pvalues"],
                "shap": shap, "bias": bias, "margin": margin, "scaled": scaled,
                "shap_seconds": shap_seconds, "base_seconds": time.perf_counter()-start}

    def score(self, frame):
        out = self.base_scores(frame)
        start = time.perf_counter()
        out["residuals"] = self.ccred.residuals(out["shap"], out["U"], out["N"], out["prediction"])
        out["residual_anomaly"] = self.ccred.anomalies(out["residuals"], out["prediction"])
        if hasattr(self, "novelty_reference"):
            out["novelty_percentile"] = np.searchsorted(self.novelty_reference, out["N"], side="right") / len(self.novelty_reference)
            out["ood_flag"] = out["N"] > self.novelty_threshold
        out["residual_seconds"] = time.perf_counter()-start
        return out

    def windows(self, frame, scores):
        """Full non-overlapping windows, never straddling a capture boundary.

        Preserve explicit sequence order. Trailing partial windows are excluded
        with their row count returned to the caller. Ground-truth labels unused.
        """
        frame = frame.reset_index(drop=True)
        rows, dropped = [], 0
        w = self.config.window_size
        for capture, group in frame.groupby("capture_id", sort=False):
            indices = group.sort_values("sequence", kind="stable").index.to_numpy()
            dropped += len(indices) % w
            for start in range(0, len(indices)-w+1, w):
                ix = indices[start:start+w]
                pred = scores["prediction"][ix]
                row = {"capture_id": str(capture), "window_index": start//w,
                       "n": w, "class_0_count": int((pred == 0).sum()), "class_1_count": int((pred == 1).sum()),
                       "U": float(scores["U"][ix].mean()), "N": float(scores["N"][ix].mean()),
                       "sequence_start": float(frame.loc[ix[0], "sequence"]),
                       "sequence_end": float(frame.loc[ix[-1], "sequence"]),
                       "row_indices": ix}
                row.update(self.ccred.window(scores["scaled"][ix], scores["shap"][ix],
                                             scores["residuals"][ix], pred))
                rows.append(row)
        if not rows:
            raise ValueError(f"No complete {w}-row windows within captures; increase capture data or reduce window_size")
        return pd.DataFrame(rows), dropped

    def prediction_frame(self, frame, scores):
        meta = [c for c in ("row_id", "capture_id", "sequence", "label", "attack_family", "provenance") if c in frame]
        result = frame[meta].reset_index(drop=True).copy()
        for name in ("prob_attack", "prediction", "U", "N", "set_size", "residual_anomaly"):
            result[name] = scores[name]
        for name in ("novelty_percentile", "ood_flag"):
            if name in scores: result[name] = scores[name]
        for c in (0, 1):
            result[f"conformal_p_{c}"] = scores["pvalues"][:, c]
            result[f"set_contains_{c}"] = scores["sets"][:, c]
        result["shap_bias"] = scores["bias"]
        result["raw_margin"] = scores["margin"]
        extra = {}
        for j, feature in enumerate(self.features):
            extra[f"shap__{feature}"] = scores["shap"][:, j]
            extra[f"residual__{feature}"] = scores["residuals"][:, j]
        return pd.concat([result, pd.DataFrame(extra)], axis=1)
