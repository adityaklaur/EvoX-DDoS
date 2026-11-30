import numpy as np
from sklearn.metrics import f1_score
from xgboost import XGBClassifier, DMatrix


class Classifier:
    def __init__(self, config):
        self.model = XGBClassifier(n_estimators=config.n_estimators,
            max_depth=config.max_depth, learning_rate=config.learning_rate,
            subsample=config.subsample, colsample_bytree=config.colsample_bytree,
            min_child_weight=config.min_child_weight, reg_lambda=config.reg_lambda, random_state=config.seed,
            n_jobs=config.n_jobs, eval_metric="logloss", tree_method="hist", device="cpu")

    def fit(self, x, y, xv, yv):
        if set(np.unique(y)) != {0, 1} or set(np.unique(yv)) != {0, 1}:
            raise ValueError("Training and model_val must each contain benign and DDoS rows")
        self.model.fit(x, y, eval_set=[(xv, yv)], verbose=False)
        p = self.probability(xv)
        candidates = np.linspace(0.05, 0.95, 91)
        f1 = np.array([f1_score(yv, p >= t) for t in candidates])
        ties = candidates[np.isclose(f1, f1.max(), atol=1e-12, rtol=0)]
        self.threshold = float(ties[np.argmin(abs(ties - 0.5))])
        self.validation_error = float(np.mean((p >= self.threshold) != yv))
        return self

    def probability(self, x):
        return np.asarray(self.model.predict_proba(x)[:, 1], float)

    def explain(self, x):
        # Exact native TreeSHAP, raw log-odds, path-dependent reference.
        dm = DMatrix(x)
        a = self.model.get_booster().predict(dm, pred_contribs=True, approx_contribs=False)
        margin = self.model.get_booster().predict(dm, output_margin=True)
        if not np.allclose(a.sum(axis=1), margin, rtol=1e-4, atol=1e-4):
            raise RuntimeError("TreeSHAP additivity check failed")
        return a[:, :-1].astype(float), a[:, -1].astype(float), margin.astype(float)
