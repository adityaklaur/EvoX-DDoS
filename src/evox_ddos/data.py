"""Synthetic fixtures and explicit, audited external CSV ingestion."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from .preprocessing import normalize_name, validate_features, Preprocessor

DEVELOPMENT = ("train", "model_val", "conformal_cal", "reference_fit", "reference_eval", "fusion_scale", "threshold_cal")
REQUIRED = DEVELOPMENT + ("test_known", "test_unseen")
FEATURES = ["flow_duration", "flow_packets_s", "flow_bytes_s", "fwd_packet_length_mean",
            "bwd_packet_length_mean", "syn_flag_count", "ack_flag_count", "packet_length_std",
            "active_mean", "idle_mean", "bwd_packets_s", "down_up_ratio"]
MEANS = {
    "benign": [650, 145, 21000, 185, 155, 7, 12, 70, 120, 220, 65, .9],
    "udp": [410, 650, 120000, 135, 65, 13, 6, 125, 75, 180, 19, .3],
    "syn": [300, 580, 70000, 65, 29, 38, 4, 85, 66, 155, 15, .2],
    "ntp": [490, 720, 160000, 165, 95, 10, 4, 160, 105, 135, 23, .5],
}
SD = np.array([190, 165, 38000, 70, 57, 14, 7, 43, 41, 65, 27, .45])


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def make_demo(config):
    """Adapted from the supplied v0.1 illustrative means, never real traffic."""
    w = config.window_size
    counts = dict(train=2400, model_val=800, conformal_cal=1200, reference_fit=1400,
                  reference_eval=1400, fusion_scale=64*w, threshold_cal=128*w,
                  test_known=64*w, test_unseen=64*w, test_shift=64*w, test_mixture=64*w)
    parts = []
    for i, (partition, n) in enumerate(counts.items()):
        rng = np.random.default_rng(config.seed + 100*i)
        families, mix = ["benign", "udp", "syn"], [.4, .3, .3]
        if partition == "test_unseen":
            families, mix = ["benign", "ntp"], [.4, .6]
        if partition == "test_mixture":
            mix = [.2, .7, .1]
        chosen = rng.choice(families, size=n, p=mix)
        x = np.array([MEANS[f] for f in chosen]) + rng.normal(size=(n, len(FEATURES))) * SD
        if partition == "test_shift":
            # Artificial sensor shift; it is not a chronological network capture.
            x[:, [1, 2, 7]] += 2.0 * SD[[1, 2, 7]]
        x = np.maximum(x, 0)
        df = pd.DataFrame(x, columns=FEATURES)
        df["attack_family"] = chosen
        df["label"] = (chosen != "benign").astype(int)
        df["partition"] = partition
        df["capture_id"] = [f"{partition}_sim_{j//(4*w):04d}" for j in range(n)]
        df["sequence"] = np.arange(n) % (4*w)
        df["row_id"] = [f"{partition}:{j}" for j in range(n)]
        df["source_file"] = "generated_fixture"
        df["provenance"] = "SYNTHETIC_NOT_NETWORK_CAPTURE"
        parts.append(df)
    return pd.concat(parts, ignore_index=True)


def validate_dataset(df, features):
    validate_features(features)
    required = {"partition", "capture_id", "label", "attack_family", "row_id", "sequence"} | set(features)
    missing = required - set(df)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    for c in ("partition", "capture_id", "attack_family", "row_id", "sequence"):
        if df[c].isna().any() or df[c].astype(str).str.strip().eq("").any():
            raise ValueError(f"Empty metadata in {c}")
    if not set(df.label.unique()).issubset({0, 1}) or df.label.isna().any():
        raise ValueError("label must contain only 0 (benign) and 1 (DDoS)")
    if ((df.attack_family.map(normalize_name).isin(["benign", "benigntraffic", "benign_traffic"])) != (df.label == 0)).any():
        raise ValueError("Benign family metadata and binary labels disagree")
    missing_parts = set(REQUIRED) - set(df.partition)
    if missing_parts:
        raise ValueError(f"Missing required partitions: {sorted(missing_parts)}")
    unknown = [p for p in df.partition.unique() if p not in DEVELOPMENT and not str(p).startswith("test_")]
    if unknown:
        raise ValueError(f"Unknown partitions: {unknown}")
    if (df.groupby("capture_id").partition.nunique() > 1).any():
        raise ValueError("LEAKAGE: capture_id crosses partitions")
    if df.row_id.duplicated().any():
        raise ValueError("Duplicate row_id values")
    seq = pd.to_numeric(df.sequence, errors="coerce")
    if not np.isfinite(seq).all() or df.duplicated(["capture_id", "sequence"]).any():
        raise ValueError("sequence must be numeric and unique within each capture")
    x = Preprocessor(features).numeric(df)
    hashes = pd.util.hash_pandas_object(pd.DataFrame(x), index=False)
    hdf = pd.DataFrame({"h": hashes.to_numpy(), "p": df.partition.to_numpy()})
    if (hdf.groupby("h").p.nunique() > 1).any():
        raise ValueError("LEAKAGE: identical predictor rows cross partitions")
    if hashes.duplicated().any():
        raise ValueError("Repeated predictor rows within a partition; deduplicate explicitly before training")
    unseen = set(df.loc[(df.partition == "test_unseen") & (df.label == 1), "attack_family"].map(normalize_name))
    dev = df[df.partition.isin(DEVELOPMENT)]
    if not unseen:
        raise ValueError("test_unseen needs a held-out attack family")
    if unseen & set(dev.attack_family.map(normalize_name)):
        raise ValueError("LEAKAGE: held-out attack family appears in development")
    known_attacks = set(df.loc[(df.partition == "train") & (df.label == 1), "attack_family"].map(normalize_name))
    tested_known = set(df.loc[(df.partition == "test_known") & (df.label == 1), "attack_family"].map(normalize_name))
    if not tested_known.issubset(known_attacks):
        raise ValueError("test_known contains attack families absent from training")
    for p in DEVELOPMENT + ("test_known",):
        if set(df.loc[df.partition == p, "label"].unique()) != {0, 1}:
            raise ValueError(f"{p} must contain both classes")
    return {"rows": len(df), "features": list(features), "held_out_families": sorted(unseen),
            "nonfinite_cells": int((~np.isfinite(x)).sum()), "duplicate_rows": 0,
            "partitions": {p: {"rows": len(g), "captures": g.capture_id.nunique(),
                "families": g.attack_family.value_counts().to_dict()} for p, g in df.groupby("partition")}}


def read_dataset(path, features):
    path = Path(path)
    df = pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path, low_memory=False)
    audit = validate_dataset(df, features)
    return df, audit


def canonical_label(label, dataset):
    token = normalize_name(label)
    if token in ("benign", "benigntraffic", "benign_traffic"):
        return 0, "benign"
    if dataset == "cicddos2019":
        token = token.removeprefix("drdos_")
        token = {"udp_lag": "udplag", "web_ddos": "webddos"}.get(token, token)
        if token in {"portmap", "dns", "ldap", "mssql", "netbios", "ntp", "snmp", "ssdp", "udp", "udplag", "syn", "tftp", "webddos"}:
            return 1, token
    elif dataset == "ciciot2023":
        allowed = {"ddos_ack_fragmentation", "ddos_udp_fragmentation", "ddos_icmp_fragmentation",
            "ddos_rstfinflood", "ddos_syn_flood", "ddos_pshack_flood", "ddos_tcp_flood",
            "ddos_udp_flood", "ddos_icmp_flood", "ddos_synonymousip_flood", "ddos_http_flood", "ddos_slowloris"}
        if token in allowed:
            return 1, token
    else:
        raise ValueError(f"Unsupported dataset: {dataset}")
    raise ValueError(f"Unknown or non-DDoS label {label!r} for {dataset}; supply a benign/DDoS-only dataset")


def audit_csv_dir(folder):
    paths = sorted(Path(folder).rglob("*.csv"))
    if not paths:
        raise ValueError(f"No CSV files found in {folder}")
    rows = []
    for path in paths:
        try:
            sample = pd.read_csv(path, nrows=500, low_memory=False)
            names = [normalize_name(c) for c in sample.columns]
            cols = [c for c in sample if normalize_name(c) in {"label", "class", "attack"}]
            rows.append({"file": str(path), "size_bytes": path.stat().st_size, "sample_rows": len(sample),
                "columns": names, "labels_in_first_500": sample[cols[0]].astype(str).value_counts().to_dict() if cols else {},
                "normalization_collision": len(names) != len(set(names))})
        except Exception as exc:
            rows.append({"file": str(path), "error": str(exc)})
    return rows


def prepare_csvs(manifest_path, features, dataset, out, max_rows_per_file=None):
    """Capture assignments are supplied, never invented from random row splits.

    A manifest's CSV files must each belong to one independent capture partition.
    Related per-family files from the same capture must share capture_id.
    """
    manifest_path, out = Path(manifest_path), Path(out)
    manifest = pd.read_csv(manifest_path, dtype=str).fillna("")
    if not {"path", "capture_id", "partition"}.issubset(manifest):
        raise ValueError("Manifest needs path,capture_id,partition columns")
    if manifest[["path", "capture_id", "partition"]].eq("").any().any():
        raise ValueError("Manifest contains empty fields")
    if (manifest.groupby("capture_id").partition.nunique() > 1).any():
        raise ValueError("Manifest capture_id crosses partitions")
    validate_features(features)
    if max_rows_per_file is not None and max_rows_per_file < 1:
        raise ValueError("max_rows_per_file must be positive")
    frames, sources, offsets, used_paths = [], [], {}, set()
    for row in manifest.itertuples(index=False):
        path = Path(row.path)
        path = path if path.is_absolute() else manifest_path.parent / path
        path = path.resolve()
        if path in used_paths:
            raise ValueError("The same input file is listed twice")
        used_paths.add(path)
        digest, count = sha256(path), 0
        for chunk in pd.read_csv(path, chunksize=100_000, low_memory=False):
            names = [normalize_name(c) for c in chunk]
            if len(set(names)) != len(names):
                raise ValueError(f"Column names collide after normalization in {path.name}")
            chunk.columns = names
            if "label" not in chunk or not set(features).issubset(chunk):
                raise ValueError(f"Missing label or required features in {path.name}")
            if max_rows_per_file is not None:
                chunk = chunk.iloc[:max_rows_per_file-count]
            if chunk.empty:
                break
            mappings = {v: canonical_label(v, dataset) for v in chunk.label.unique()}
            record = chunk[features].copy()
            record["label"] = chunk.label.map(lambda v: mappings[v][0])
            record["attack_family"] = chunk.label.map(lambda v: mappings[v][1])
            record["capture_id"], record["partition"] = row.capture_id, row.partition
            start = offsets.get(row.capture_id, 0)
            record["sequence"] = np.arange(start, start + len(record))
            record["row_id"] = [f"{digest}:{j}" for j in range(count, count+len(record))]
            record["source_file"] = path.name
            record["provenance"] = f"USER_SUPPLIED_{dataset.upper()}_NOT_AUTHENTICATED"
            if "timestamp" in chunk:
                record["timestamp"] = chunk.timestamp.astype(str)
            offsets[row.capture_id] = start + len(record)
            count += len(record)
            frames.append(record)
            if max_rows_per_file is not None and count >= max_rows_per_file:
                break
        sources.append({"path": str(path), "sha256": digest, "size_bytes": path.stat().st_size,
                        "rows_read": count, "capture_id": row.capture_id, "partition": row.partition})
    if not frames:
        raise ValueError("No rows loaded")
    frame = pd.concat(frames, ignore_index=True)
    # Conflicting labels on identical predictors must not be silently discarded.
    feature_hash = pd.util.hash_pandas_object(pd.DataFrame(Preprocessor(features).numeric(frame)), index=False)
    conflicts = pd.DataFrame({"hash": feature_hash, "label": frame.label, "family": frame.attack_family})
    if (conflicts.groupby("hash")[["label", "family"]].nunique() > 1).any().any():
        raise ValueError("Identical predictors have conflicting labels or attack families; resolve source data before deduplication")
    # Remove within-partition exact repeats; cross-partition repeats are still rejected.
    before = len(frame)
    frame = frame.drop_duplicates(subset=features + ["partition"]).reset_index(drop=True)
    audit = validate_dataset(frame, features)
    audit.update(source_files=sources, dataset_claim=dataset, removed_within_partition_duplicates=before-len(frame),
                 truncation=max_rows_per_file, sampling="file prefix" if max_rows_per_file else "all supplied rows",
                 order="manifest file order and original row order; NOT verified chronology")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix == ".parquet":
        frame.to_parquet(out, index=False)
    else:
        frame.to_csv(out, index=False)
    out.with_suffix(out.suffix + ".audit.json").write_text(json.dumps(audit, indent=2))
    return audit
