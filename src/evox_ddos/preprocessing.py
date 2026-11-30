"""Explicit schema checks and transformations learned on training rows only."""
import re
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler


def normalize_name(name):
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


METADATA = {"label", "attack_family", "capture_id", "partition", "source_file", "row_id",
            "timestamp", "provenance", "sequence", "scenario", "dataset", "row_number"}
FORBIDDEN = METADATA | {"flow_id", "source_ip", "destination_ip", "src_ip", "dst_ip",
    "source_port", "destination_port", "src_port", "dst_port", "sport", "dport", "id",
    "attack", "class", "target", "category", "flowid", "sourceip", "destinationip",
    "sourceport", "destinationport", "simillarhttp", "similarhttp", "inbound"}


def validate_features(features):
    if len(features) < 2 or len(set(features)) != len(features):
        raise ValueError("Supply at least two distinct numeric feature names")
    unsafe = [f for f in features if normalize_name(f) in FORBIDDEN or
              normalize_name(f).startswith("unnamed") or
              re.search(r"(^|_)(label|attack|target|identifier|timestamp|ip|port|id)($|_)", normalize_name(f))]
    if unsafe:
        raise ValueError(f"Unsafe predictor columns (metadata/leakage): {unsafe}")


class Preprocessor:
    def __init__(self, features):
        validate_features(features)
        self.features = list(features)
        self.imputer = SimpleImputer(strategy="median")
        self.scaler = StandardScaler()

    def numeric(self, frame):
        missing = set(self.features) - set(frame.columns)
        if missing:
            raise ValueError(f"Missing required features: {sorted(missing)}")
        raw = frame[self.features]
        x = raw.apply(pd.to_numeric, errors="coerce")
        invalid = raw.notna() & x.isna()
        if invalid.any().any():
            cols = list(invalid.columns[invalid.any()])
            raise ValueError(f"Nonnumeric values in numeric feature columns: {cols}")
        return x.replace([np.inf, -np.inf], np.nan).to_numpy(float)

    def fit(self, frame):
        x = self.numeric(frame)
        if np.isnan(x).all(axis=0).any():
            raise ValueError("Training contains an entirely missing feature")
        x = self.imputer.fit_transform(x)
        self.scaler.fit(x)
        return self

    def transform(self, frame):
        return self.imputer.transform(self.numeric(frame))

    def scaled(self, frame):
        return self.scaler.transform(self.transform(frame))

