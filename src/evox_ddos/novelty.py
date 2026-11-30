import numpy as np
from sklearn.neighbors import NearestNeighbors


class KNNNovelty:
    """Mean kNN distance in training-imputed and training-standardized coordinates."""
    def __init__(self, k=5, reference_cap=1500, seed=42, n_jobs=2):
        self.k, self.cap, self.seed, self.n_jobs = k, reference_cap, seed, n_jobs

    def fit(self, x):
        if len(x) < self.k or self.cap < self.k:
            raise ValueError("Insufficient kNN reference rows")
        indices = np.random.default_rng(self.seed).choice(len(x), min(len(x), self.cap), replace=False)
        self.reference = np.asarray(x)[indices].copy()
        self.model = NearestNeighbors(n_neighbors=self.k, n_jobs=self.n_jobs).fit(self.reference)
        return self

    def score(self, x):
        return self.model.kneighbors(x, return_distance=True)[0].mean(axis=1)

