"""FastAPI backend: serves saved EvoX-DDoS run files as JSON for the React frontend.

Entirely local and read-only over results/, except POST /predict which scores an
uploaded CSV with a trusted, self-created model bundle (same as the CLI).
"""
from __future__ import annotations

import io
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RUNS = {
    "ddos_original": ("CIC-DDoS2019 · original", "results/supplied", "original"),
    "iot_original": ("CICIoT2023 · original", "results/iot", "original"),
    "ddos_conditional": ("DDoS · class-conditional control", "results/revised_ddos", "control"),
    "ddos_pooled": ("DDoS · development-selected control", "results/ddos_pooled_control", "control"),
    "iot_exclusion": ("IoT · feature-exclusion control", "results/iot_exclusion_only", "control"),
    "iot_selected": ("IoT · development-selected control", "results/iot_feature_control", "control"),
    "iot_conditional": ("IoT · class-conditional control", "results/revised_iot", "control"),
    "demo": ("Synthetic demo", "results/demo", "synthetic"),
}
MAX_UPLOAD_ROWS = 50_000

app = FastAPI(title="EvoX-DDoS API", version="0.5.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"])


def clean(o):
    """Make numpy / NaN values JSON safe."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def frame_records(df: pd.DataFrame):
    return clean(json.loads(df.to_json(orient="records")))


def run_dir(run_id: str) -> Path:
    if run_id not in RUNS:
        raise HTTPException(404, "Unknown run")
    d = ROOT / RUNS[run_id][1]
    if not (d / "summary.json").exists():
        raise HTTPException(404, "Run has no saved results")
    return d


@lru_cache(maxsize=16)
def summary_of(run_id: str):
    return json.loads((run_dir(run_id) / "summary.json").read_text())


@lru_cache(maxsize=24)
def preds_of(run_id: str, scenario: str) -> pd.DataFrame:
    path = run_dir(run_id) / f"{scenario}_predictions.parquet"
    if not path.exists():
        raise HTTPException(404, "Unknown scenario")
    return pd.read_parquet(path)


@lru_cache(maxsize=24)
def windows_of(run_id: str, scenario: str) -> pd.DataFrame:
    path = run_dir(run_id) / f"{scenario}_windows.csv"
    if not path.exists():
        raise HTTPException(404, "Unknown scenario")
    return pd.read_csv(path)


def check_scenario(run_id, scenario):
    if scenario not in summary_of(run_id)["classification"]:
        raise HTTPException(404, "Unknown scenario")


def hist(values, bins=40, rng=None):
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"edges": [], "counts": []}
    counts, edges = np.histogram(v, bins=bins, range=rng)
    return {"edges": clean(edges.tolist()), "counts": counts.tolist()}


def curve_points(x, y, n=200):
    if len(x) > n:
        idx = np.unique(np.linspace(0, len(x) - 1, n).astype(int))
        x, y = np.asarray(x)[idx], np.asarray(y)[idx]
    return [{"x": float(a), "y": float(b)} for a, b in zip(x, y)]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/runs")
def list_runs():
    out = []
    for rid, (label, rel, kind) in RUNS.items():
        d = ROOT / rel
        if not (d / "summary.json").exists():
            continue
        s = summary_of(rid)
        out.append({"id": rid, "label": label, "kind": kind, "source": s["source"],
                    "dataset": "iot" if "iot" in rid else ("synthetic" if rid == "demo" else "ddos"),
                    "research_status": s.get("research_status"), "n_features": len(s["features"]),
                    "scenarios": list(s["classification"]), "conformal_mode": s.get("conformal_mode", "pooled"),
                    "has_model": (d / "model_bundle.joblib").exists(), "created": s.get("created_at_utc")})
    return out


@app.get("/api/runs/{run_id}/summary")
def run_summary(run_id: str):
    s = summary_of(run_id)
    keep = ["project_version", "created_at_utc", "source", "research_status", "features", "thresholds",
            "novelty_threshold", "classification_threshold", "conformal_quantile", "conformal_alpha",
            "conformal_mode", "conformal_class_thresholds", "classification", "monitoring", "paired_comparisons",
            "performance", "software", "environment", "experiments", "limitations", "fit_seconds",
            "process_peak_rss_mib", "config"]
    audit = s.get("data_audit", {})
    return clean({**{k: s.get(k) for k in keep},
                  "data_audit": {k: audit.get(k) for k in ("rows", "held_out_families", "duplicate_rows",
                                                           "nonfinite_cells", "partitions")}})


@app.get("/api/runs/{run_id}/scenarios/{scenario}/overview")
def overview(run_id: str, scenario: str):
    check_scenario(run_id, scenario)
    s, p, w = summary_of(run_id), preds_of(run_id, scenario), windows_of(run_id, scenario)
    cols = ["capture_id", "window_index", "U", "N", "ccred", "risk", "trust_index", "status", "n",
            "class_0_count", "class_1_count"]
    ccols = [c for c in cols if c in w]
    return clean({
        "flows": len(p), "predicted_attacks": int(p.prediction.sum()),
        "escalated": int((w.status == "Escalate").sum()), "warnings": int((w.status == "Warning").sum()),
        "windows_total": len(w), "eligible_share": float(w.risk.notna().mean()),
        "latest_status": str(w.status.iloc[-1]),
        "status_counts": w.status.value_counts().to_dict(),
        "thresholds": s["thresholds"]["evox_ccred"],
        "windows": frame_records(w[ccols].assign(i=np.arange(len(w)))),
        "metrics": s["classification"][scenario],
        "family_counts": p.attack_family.value_counts().to_dict() if "attack_family" in p else {},
    })


@app.get("/api/runs/{run_id}/scenarios/{scenario}/classification")
def classification(run_id: str, scenario: str):
    from sklearn.metrics import precision_recall_curve, roc_curve
    check_scenario(run_id, scenario)
    p = preds_of(run_id, scenario)
    m = summary_of(run_id)["classification"][scenario]
    y, s = p.label.to_numpy(int), p.prob_attack.to_numpy(float)
    out = {"metrics": m, "threshold": summary_of(run_id).get("classification_threshold"),
           "hist": {"benign": hist(s[y == 0], 40, (0, 1)), "ddos": hist(s[y == 1], 40, (0, 1))},
           "family_recall": m.get("family_recall", {})}
    out["roc"] = curve_points(*roc_curve(y, s)[:2]) if len(set(y)) > 1 else []
    if len(set(y)) > 1:
        pr, rc, _ = precision_recall_curve(y, s)
        out["pr"] = curve_points(rc, pr)
    else:
        out["pr"] = []
    if "attack_family" in p:
        fam = p.assign(ok=(p.prediction == p.label)).groupby("attack_family").ok.agg(["size", "mean"])
        out["families"] = [{"family": k, "n": int(r["size"]), "accuracy": float(r["mean"])} for k, r in fam.iterrows()]
    return clean(out)


@app.get("/api/runs/{run_id}/scenarios/{scenario}/uncertainty")
def uncertainty(run_id: str, scenario: str):
    check_scenario(run_id, scenario)
    s, p = summary_of(run_id), preds_of(run_id, scenario)
    m = s["classification"][scenario]
    fam = p.attack_family.astype(str) if "attack_family" in p else pd.Series(["all"] * len(p))
    top = p.nlargest(20, "U")[["row_id", "prob_attack", "U", "set_size", "conformal_p_0", "conformal_p_1"]]
    return clean({
        "coverage": m["conformal_coverage"], "nominal": 1 - s["conformal_alpha"],
        "mean_set_size": m["mean_set_size"], "empty_set_rate": m.get("empty_set_rate"),
        "mode": s.get("conformal_mode", "pooled"), "class_thresholds": s.get("conformal_class_thresholds"),
        "u_hist": {f: hist(p.U[fam == f], 30, (float(p.U.min()), float(p.U.max()) or 1)) for f in sorted(fam.unique())},
        "set_sizes": p.set_size.round().astype(int).value_counts().sort_index().to_dict(),
        "top": frame_records(top),
    })


@app.get("/api/runs/{run_id}/scenarios/{scenario}/novelty")
def novelty(run_id: str, scenario: str):
    check_scenario(run_id, scenario)
    s, p, w = summary_of(run_id), preds_of(run_id, scenario), windows_of(run_id, scenario)
    fam = p.attack_family.astype(str) if "attack_family" in p else pd.Series(["all"] * len(p))
    hi = float(np.quantile(p.N, .995))
    top = p.nlargest(15, "N")[["row_id", "N", "prediction", "prob_attack"]]
    return clean({
        "threshold": s.get("novelty_threshold"), "ood_count": int(p.ood_flag.sum()) if "ood_flag" in p else None,
        "ood_share": float(p.ood_flag.mean()) if "ood_flag" in p else None,
        "hist": {f: hist(p.N[fam == f], 40, (float(p.N.min()), hi)) for f in sorted(fam.unique())},
        "windows": [{"i": i, "N": v} for i, v in enumerate(w.N)], "top": frame_records(top),
    })


@app.get("/api/runs/{run_id}/shap/importance")
def shap_importance(run_id: str):
    path = run_dir(run_id) / "global_importance.csv"
    return frame_records(pd.read_csv(path).sort_values("mean_abs_shap", ascending=False)) if path.exists() else []


@app.get("/api/runs/{run_id}/scenarios/{scenario}/shap")
def shap_view(run_id: str, scenario: str, row: int = 0):
    check_scenario(run_id, scenario)
    s, p = summary_of(run_id), preds_of(run_id, scenario)
    feats = s["features"]
    if not 0 <= row < len(p):
        raise HTTPException(400, "Row out of range")
    r = p.iloc[row]
    imp = sorted(((f, float(p[f"shap__{f}"].abs().mean())) for f in feats), key=lambda t: -t[1])
    contrib = sorted(((f, float(r[f"shap__{f}"])) for f in feats), key=lambda t: -abs(t[1]))
    return clean({"rows": len(p), "importance": [{"feature": f, "value": v} for f, v in imp],
                  "contributions": [{"feature": f, "value": v} for f, v in contrib],
                  "row": {"row_id": r.row_id, "prob_attack": r.prob_attack, "raw_margin": r.raw_margin,
                          "bias": r.shap_bias, "prediction": int(r.prediction),
                          "label": int(r.label) if "label" in r else None,
                          "family": str(r.attack_family) if "attack_family" in r else None}})


@app.get("/api/runs/{run_id}/scenarios/{scenario}/ccred")
def ccred(run_id: str, scenario: str, feature: str | None = None):
    check_scenario(run_id, scenario)
    s, p, w = summary_of(run_id), preds_of(run_id, scenario), windows_of(run_id, scenario)
    feats = s["features"]
    feature = feature or feats[0]
    if feature not in feats:
        raise HTTPException(400, "Unknown feature")
    j = feats.index(feature)
    out = {"features": feats, "feature": feature,
           "series": [{"i": i, "raw_shap": a, "class_shap": b, "ccred": c}
                      for i, (a, b, c) in enumerate(zip(w.raw_shap, w.class_shap, w.ccred))],
           "dist": {}}
    with np.load(run_dir(run_id) / "reference_distributions.npz") as refs:
        allv = []
        pieces = {}
        for c in (0, 1):
            pieces[f"Reference · predicted {c}"] = refs[f"residual_{c}"][:, j]
            pieces[f"Current · predicted {c}"] = p.loc[p.prediction == c, f"residual__{feature}"].to_numpy()
            allv += [pieces[f"Reference · predicted {c}"], pieces[f"Current · predicted {c}"]]
        cat = np.concatenate([a for a in allv if len(a)])
        rng = (float(np.quantile(cat, .005)), float(np.quantile(cat, .995)))
        if rng[0] == rng[1]:
            rng = (rng[0] - 1, rng[1] + 1)
        for k, v in pieces.items():
            h = np.histogram(v, bins=40, range=rng, density=True) if len(v) else (np.zeros(40), np.linspace(*rng, 41))
            out["dist"][k] = {"edges": h[1].tolist(), "density": h[0].tolist()}
    return clean(out)


@app.get("/api/runs/{run_id}/scenarios/{scenario}/windows")
def windows(run_id: str, scenario: str):
    check_scenario(run_id, scenario)
    w = windows_of(run_id, scenario)
    cols = [c for c in ("capture_id", "window_index", "U", "N", "ccred", "risk", "trust_index", "status",
                        "operational_method", "operational_risk", "operational_status", "class_0_count",
                        "class_1_count") if c in w]
    return frame_records(w[cols].assign(i=np.arange(len(w))))


@app.get("/api/runs/{run_id}/scenarios/{scenario}/experiments")
def experiments(run_id: str, scenario: str):
    check_scenario(run_id, scenario)
    s = summary_of(run_id)
    t = pd.read_csv(run_dir(run_id) / "monitor_comparison.csv")
    t = t[t.partition == scenario]
    return clean({"methods": frame_records(t), "experiments": s["experiments"],
                  "performance": s["performance"].get(scenario),
                  "paired": s["paired_comparisons"].get(f"{scenario}__vs__u_plus_n")})


@app.get("/api/compare")
def compare():
    path = ROOT / "results/reliability_comparison.csv"
    return frame_records(pd.read_csv(path)) if path.exists() else []


@app.get("/api/runs/{run_id}/figures")
def figures(run_id: str):
    d = run_dir(run_id) / "figures"
    return sorted(f.name for f in d.glob("*.png")) if d.exists() else []


@app.get("/api/runs/{run_id}/figures/{name}")
def figure(run_id: str, name: str):
    path = (run_dir(run_id) / "figures" / Path(name).name)
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path)


@app.get("/api/runs/{run_id}/sample-csv")
def sample_csv(run_id: str):
    rel = {"iot": "data/iot/inference_sample.csv", "ddos": "data/supplied_42/raw_inference_sample.csv",
           "synthetic": "data/demo/inference_sample.csv"}
    kind = "iot" if "iot" in run_id else ("synthetic" if run_id == "demo" else "ddos")
    path = ROOT / rel[kind]
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path, media_type="text/csv", filename=path.name)


@app.post("/api/runs/{run_id}/predict")
async def predict(run_id: str, file: UploadFile = File(...)):
    import joblib
    from evox_ddos.cli import predict_frame
    d = run_dir(run_id)
    bundle_path = d / "model_bundle.joblib"
    if not bundle_path.exists():
        raise HTTPException(404, "This run has no saved model")
    raw = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw), nrows=MAX_UPLOAD_ROWS + 1, low_memory=False)
        if len(df) > MAX_UPLOAD_ROWS:
            raise ValueError(f"Batch limit is {MAX_UPLOAD_ROWS:,} rows. Use the CLI for larger inputs.")
        bundle = joblib.load(bundle_path)  # trusted, self-created artifact
        pred, win, dropped = predict_frame(bundle, df)
    except Exception as exc:
        raise HTTPException(400, str(exc))
    keep = ["row_id", "prob_attack", "prediction", "U", "N", "set_size", "residual_anomaly"]
    keep = [c for c in keep if c in pred]
    wcols = [c for c in ("capture_id", "window_index", "U", "N", "ccred", "risk", "trust_index", "status",
                         "operational_method", "operational_risk", "operational_status") if c in win]
    return clean({"rows": len(pred), "attacks": int(pred.prediction.sum()), "windows": len(win),
                  "unwindowed_rows": dropped, "model_source": bundle["source"],
                  "predictions": frame_records(pred[keep].head(500)),
                  "window_rows": frame_records(win[wcols]) if len(win) else []})


DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def spa(path: str):
        f = (DIST / path).resolve()
        # Only serve files inside dist/; anything else (incl. ../ traversal) falls back to the SPA shell.
        inside = f.is_relative_to(DIST.resolve())
        return FileResponse(f if inside and f.is_file() else DIST / "index.html")
