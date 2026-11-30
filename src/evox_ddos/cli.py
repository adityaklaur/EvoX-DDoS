"""Offline CLI. No accounts, API keys, live traffic or services required."""
import argparse
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from .config import Config
from .preprocessing import normalize_name
from .data import FEATURES, make_demo, read_dataset, prepare_csvs, audit_csv_dir, sha256
from .experiments import run
from .artifacts import write_json


def feature_list(path):
    features = json.loads(Path(path).read_text())
    return features["features"] if isinstance(features, dict) else features


def predict_frame(bundle, frame):
    """Apply trusted local model to new flows without reading labels."""
    frame = frame.copy().reset_index(drop=True)
    frame.columns = [normalize_name(c) for c in frame]
    if len(set(frame.columns)) != len(frame.columns):
        raise ValueError("Column normalization collision")
    for col, default in (("capture_id", "uploaded_batch"), ("sequence", np.arange(len(frame))),
                         ("row_id", [f"upload:{i}" for i in range(len(frame))])):
        if col not in frame:
            frame[col] = default
    if frame.empty:
        raise ValueError("Input contains no rows")
    if frame[["capture_id", "sequence", "row_id"]].isna().any().any():
        raise ValueError("Inference metadata contains missing values")
    frame.sequence = pd.to_numeric(frame.sequence, errors="raise")
    if frame.duplicated(["capture_id", "sequence"]).any() or frame.row_id.duplicated().any():
        raise ValueError("Inference row_id and capture/sequence pairs must be unique")
    model = bundle["monitor"]
    scores = model.score(frame)
    predictions = model.prediction_frame(frame, scores)
    try:
        windows, dropped = model.windows(frame, scores)
        windows = bundle["fusion"].evaluate(windows).drop(columns="row_indices")
    except ValueError as exc:
        if not str(exc).startswith("No complete"):
            raise
        windows, dropped = pd.DataFrame(), len(frame)
    return predictions, windows, dropped


def main(argv=None):
    parser = argparse.ArgumentParser(description="EvoX-DDoS offline research prototype")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Generate and execute a SYNTHETIC verification run")
    demo.add_argument("--out", default="results/demo")
    demo.add_argument("--config")
    demo.add_argument("--save-data", default="data/demo/flows.parquet")
    audit = commands.add_parser("audit", help="Bounded read of raw CSV headers and labels")
    audit.add_argument("--csv-dir", required=True)
    audit.add_argument("--out", default="dataset_audit.json")
    prepare = commands.add_parser("prepare", help="Import CSV files with explicit capture partitions")
    prepare.add_argument("--manifest", required=True)
    prepare.add_argument("--features", required=True)
    prepare.add_argument("--dataset", choices=["cicddos2019", "ciciot2023"], required=True)
    prepare.add_argument("--out", required=True)
    prepare.add_argument("--max-rows-per-file", type=int)
    train = commands.add_parser("run", help="Train, calibrate, compare and export supplied data")
    train.add_argument("--data", required=True)
    train.add_argument("--features", required=True)
    train.add_argument("--out", required=True)
    train.add_argument("--config")
    infer = commands.add_parser("predict", help="Score new CSV flows with a trusted saved model")
    infer.add_argument("--model", required=True)
    infer.add_argument("--csv", required=True)
    infer.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "demo":
        config = Config.load(args.config)
        frame = make_demo(config)
        destination = Path(args.save_data)
        destination.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(destination, index=False)
        provenance = {"file": str(destination), "sha256": sha256(destination), "generator": "evox_ddos.data.make_demo"}
        run(frame, FEATURES, config, args.out, "synthetic", provenance)
    elif args.command == "audit":
        write_json(args.out, audit_csv_dir(args.csv_dir))
        print(f"Wrote {args.out}")
    elif args.command == "prepare":
        result = prepare_csvs(args.manifest, feature_list(args.features), args.dataset, args.out, args.max_rows_per_file)
        print(f"Prepared {result['rows']:,} rows: {args.out}")
    elif args.command == "run":
        features = feature_list(args.features)
        frame, _ = read_dataset(args.data, features)
        synthetic = "provenance" in frame and frame.provenance.astype(str).str.contains("SYNTHETIC", case=False).any()
        provenance = {"file": str(args.data), "sha256": sha256(args.data)}
        audit_path = Path(args.data + ".audit.json")
        if audit_path.exists():
            provenance["preparation_audit"] = json.loads(audit_path.read_text())
        run(frame, features, Config.load(args.config), args.out,
            "synthetic" if synthetic else "external_unverified", provenance)
    elif args.command == "predict":
        out = Path(args.out)
        if out.exists() and any(out.iterdir()):
            raise ValueError("Prediction output directory must be empty")
        # Joblib can execute code; load only self-created, trusted artifacts.
        bundle = joblib.load(args.model)
        predictions, windows, dropped = predict_frame(bundle, pd.read_csv(args.csv, low_memory=False))
        out.mkdir(parents=True, exist_ok=True)
        predictions.to_csv(out/"predictions.csv", index=False)
        if not windows.empty:
            windows.to_csv(out/"windows.csv", index=False)
        write_json(out/"status.json", {"rows": len(predictions), "windows": len(windows),
                   "unwindowed_rows": dropped, "model_source": bundle["source"]})
        print(f"Scored {len(predictions)} flows and {len(windows)} complete windows: {out}")


if __name__ == "__main__":
    main()

