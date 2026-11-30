from dataclasses import asdict, dataclass
from pathlib import Path
import yaml


@dataclass
class Config:
    seed: int = 42
    window_size: int = 64
    min_class_count: int = 5
    alpha: float = 0.1
    warning_alpha: float = 0.05
    escalation_alpha: float = 0.01
    n_estimators: int = 100
    max_depth: int = 4
    learning_rate: float = 0.08
    knn_k: int = 5
    knn_reference_cap: int = 1500
    reference_cap_per_class: int = 512
    ridge_alpha: float = 10.0
    subsample: float = 0.9
    colsample_bytree: float = 0.9
    min_child_weight: float = 1.0
    reg_lambda: float = 1.0
    conformal_mode: str = "pooled"
    n_jobs: int = 2
    degradation_delta: float = 0.10
    degradation_sustain: int = 2
    bootstrap_repeats: int = 1000

    def __post_init__(self):
        if self.conformal_mode not in ("pooled", "class_conditional"):
            raise ValueError("Unsupported conformal_mode")
        if not 0 < self.subsample <= 1 or not 0 < self.colsample_bytree <= 1:
            raise ValueError("Sampling fractions must lie in (0,1]")
        if self.min_child_weight < 0 or self.reg_lambda < 0:
            raise ValueError("Regularization must be nonnegative")
        if not 0 < self.escalation_alpha < self.warning_alpha < 1:
            raise ValueError("Require 0 < escalation_alpha < warning_alpha < 1")
        if not 0 < self.alpha < 1:
            raise ValueError("alpha must lie in (0,1)")
        if self.window_size < 2 * self.min_class_count or self.min_class_count < 2:
            raise ValueError("window_size must support both minimum class counts")
        for name in ("n_estimators", "max_depth", "knn_k", "knn_reference_cap",
                     "reference_cap_per_class", "n_jobs", "bootstrap_repeats", "degradation_sustain"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name} must be positive")

    def asdict(self):
        return asdict(self)

    @classmethod
    def load(cls, path=None):
        return cls(**(yaml.safe_load(Path(path).read_text()) or {})) if path else cls()

