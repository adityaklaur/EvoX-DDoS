"""Interactive, entirely local dashboard backed by executed run files."""
from pathlib import Path
import json
import os
import sys
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from evox_ddos.cli import predict_frame

st.set_page_config(page_title="EvoX-DDoS", page_icon="🛡️", layout="wide")
st.markdown("""<style>
.stApp {background:#f5f8fc;color:#102b46}
h1,h2,h3 {color:#102b46}
div[data-testid="stMetric"] {background:white;border:1px solid #dce5ef;border-radius:12px;padding:18px}
section[data-testid="stSidebar"] {background:#eaf1f8}
</style>""", unsafe_allow_html=True)
st.sidebar.title("EvoX-DDoS")
st.sidebar.caption("Attack detection · Model reliability")
if os.environ.get("EVOX_RUN_DIR"):
    run_dir = Path(os.environ["EVOX_RUN_DIR"])
else:
    available = {"CIC DDoS2019 original": ROOT/"results/supplied", "CIC IoT2023 original": ROOT/"results/iot",
                 "DDoS class conditional control": ROOT/"results/revised_ddos",
                 "IoT feature exclusion control": ROOT/"results/iot_exclusion_only",
                 "IoT development selected control": ROOT/"results/iot_feature_control",
                 "IoT class conditional control": ROOT/"results/revised_iot"}
    available = {k:v for k,v in available.items() if (v/"summary.json").exists()}
    if not available:
        st.error("No saved results. Run the documented data pipeline first.")
        st.stop()
    choice = st.sidebar.selectbox("Dataset results", list(available))
    run_dir = available[choice]

summary_path = run_dir/"summary.json"
if not summary_path.exists():
    st.title("EvoX-DDoS")
    st.info("No completed run found. Run `python -m evox_ddos.cli demo` from the project folder, then refresh.")
    st.stop()

@st.cache_data
def read_summary(path, modified):
    return json.loads(Path(path).read_text())

@st.cache_data
def read_predictions(path, modified):
    return pd.read_parquet(path)

summary = read_summary(str(summary_path), summary_path.stat().st_mtime_ns)
pages = ["Overview", "Classification", "Conformal uncertainty", "OOD novelty", "SHAP explanations", "CCRED drift", "Joint risk & alerts", "Experiments"]
page = st.sidebar.radio("Explore", pages)
partition = st.sidebar.selectbox("Evaluation scenario", list(summary["classification"]))
st.sidebar.caption("Rows are grouped into complete capture-local windows. A DDoS prediction and a reliability alert describe different outcomes.")
pred_path = run_dir/f"{partition}_predictions.parquet"
pred = read_predictions(str(pred_path), pred_path.stat().st_mtime_ns)
windows = pd.read_csv(run_dir/f"{partition}_windows.csv")
st.title(page)
st.caption("EvoX-DDoS · Explainable classification and residual drift monitoring")
if summary["source"] == "synthetic":
    st.warning("DEMO / SYNTHETIC — These flows are generated for software verification. They are not CIC-DDoS2019 research evidence.")
else:
    st.info("Exploratory saved-data run: shuffled simulated windows; genuine chronology is not established.")
    if summary["source"] == "iot_exploratory":
        st.caption("IoT model trained separately. Final-test source files excluded from development. This is not CIC DDoS2019-to-IoT model transfer.")
if summary["source"] == "reliability_reanalysis":
    st.warning("EXPLORATORY REANALYSIS — Historical test results were inspected before this revision. These controls are not independent confirmation or validated upgrades.")
metrics = summary["classification"][partition]
thresholds = summary["thresholds"]["evox_ccred"]


def risk_chart():
    fig = go.Figure(go.Scatter(x=np.arange(len(windows)), y=windows.risk, mode="lines+markers", name="Risk index", line_color="#087f8c"))
    for key, color in (("warning", "#e6a23c"), ("escalation", "#cc4c66")):
        if thresholds[key] is not None:
            fig.add_hline(y=thresholds[key], line_dash="dash", line_color=color, annotation_text=key)
    fig.update_layout(xaxis_title="Evaluation window (not authenticated time)", yaxis_title="Risk index", yaxis_range=[0, 1.05], height=350)
    st.plotly_chart(fig, width="stretch")


if page == "Overview":
    a, b, c, d = st.columns(4)
    a.metric("Processed flows", f"{len(pred):,}")
    b.metric("DDoS predictions", f"{int(pred.prediction.sum()):,}")
    c.metric("Escalated windows", int((windows.status == "Escalate").sum()))
    d.metric("Latest window status", str(windows.status.iloc[-1]))
    risk_chart()
    left, right = st.columns(2)
    with left:
        st.subheader("Classification")
        st.metric("F1 score", f"{metrics['f1']:.3f}")
        st.caption("Measures benign versus DDoS predictions in this selected scenario.")
    with right:
        st.subheader("Monitoring availability")
        st.metric("Eligible windows", f"{windows.risk.notna().mean():.1%}")
        st.caption("CCRED needs enough predictions from each class. Its score stays unavailable otherwise; a separately calibrated U+N recommendation can still be used.")
    st.dataframe(windows[["capture_id", "window_index", "risk", "status"]].tail(8), hide_index=True, width="stretch")
elif page == "Classification":
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Precision", "Recall", "F1", "False positive rate"], [metrics[k] for k in ("precision", "recall", "f1", "false_positive_rate")]):
        col.metric(label, f"{value:.3f}" if value is not None else "N/A")
    left, right = st.columns(2)
    with left:
        st.plotly_chart(px.imshow(np.array(metrics["confusion_matrix"]), x=["Benign", "DDoS"], y=["Benign", "DDoS"], text_auto=True,
            labels={"x": "Predicted", "y": "True"}, color_continuous_scale="Blues"), width="stretch")
    with right:
        st.plotly_chart(px.histogram(pred, x="prob_attack", color=pred.label.map({0:"Benign",1:"DDoS"}), nbins=40, barmode="overlay"), width="stretch")
    from sklearn.metrics import roc_curve, precision_recall_curve
    fpr, tpr, _ = roc_curve(pred.label, pred.prob_attack)
    precision, recall, _ = precision_recall_curve(pred.label, pred.prob_attack)
    left, right = st.columns(2)
    with left: st.plotly_chart(px.line(x=fpr,y=tpr,labels={"x":"False positive rate","y":"True positive rate"},title="Selected scenario ROC"),width="stretch")
    with right: st.plotly_chart(px.line(x=recall,y=precision,labels={"x":"Recall","y":"Precision"},title="Selected scenario precision recall"),width="stretch")
    st.subheader("Score a flow CSV")
    st.caption("Use the saved model's feature schema. New batches stay on this running machine; no external API is called.")
    if summary["source"] == "synthetic":
        st.caption("This selected model was trained on synthetic data; its outputs are a demonstration.")
    upload = st.file_uploader("Flow CSV", type=["csv"])
    if upload is not None and st.button("Classify uploaded flows"):
        try:
            uploaded = pd.read_csv(upload, nrows=50_001)
            if len(uploaded) > 50_000:
                raise ValueError("Dashboard batch limit is 50,000 rows. Use the CLI for larger inputs.")
            bundle = joblib.load(run_dir/"model_bundle.joblib")
            prediction, win, dropped = predict_frame(bundle, uploaded)
            st.success(f"Scored {len(prediction):,} flows; {len(win)} complete windows; {dropped} rows outside complete windows.")
            st.dataframe(prediction.head(100), hide_index=True)
            st.download_button("Download predictions", prediction.to_csv(index=False), "evox_predictions.csv", "text/csv")
        except Exception as exc:
            st.error(str(exc))
elif page == "Conformal uncertainty":
    a, b, c = st.columns(3)
    a.metric("Empirical coverage", f"{metrics['conformal_coverage']:.1%}")
    b.metric("Nominal marginal coverage", f"{1-summary['conformal_alpha']:.0%}")
    c.metric("Mean prediction-set size", f"{metrics['mean_set_size']:.2f}")
    st.caption("Coverage requires exchangeability. It is measured separately under shift. U = 1 − max(candidate-label conformal p-values).")
    st.write("Calibration mode:", summary.get("conformal_mode", "pooled"))
    if summary.get("conformal_class_thresholds") is not None:
        st.write("Class-specific nonconformity thresholds:", summary["conformal_class_thresholds"])
    st.plotly_chart(px.histogram(pred, x="U", nbins=40, color="attack_family"), width="stretch")
    st.dataframe(pred.nlargest(20, "U")[["row_id", "prob_attack", "U", "set_size", "conformal_p_0", "conformal_p_1"]], hide_index=True)
elif page == "OOD novelty":
    if "ood_flag" in pred:
        st.metric("Unfamiliar flows", int(pred.ood_flag.sum()))
        st.caption(f"Reference 99th percentile distance threshold: {summary.get('novelty_threshold', 'see model artifact')}")
    st.caption("N is mean kNN distance in training-standardized feature space. Distance is not an attack probability.")
    st.plotly_chart(px.histogram(pred, x="N", nbins=45, color="attack_family"), width="stretch")
    st.plotly_chart(px.line(windows, y="N", labels={"index":"Evaluation window", "N":"Mean novelty distance"}), width="stretch")
    st.dataframe(pred.nlargest(15, "N")[["row_id", "N", "prediction", "prob_attack"]], hide_index=True)
elif page == "SHAP explanations":
    st.caption("Exact TreeSHAP contributions explain raw model log-odds. Feature contributions plus bias equal the raw margin.")
    importance = pd.DataFrame({"feature": summary["features"], "mean_abs_shap": [pred[f"shap__{f}"].abs().mean() for f in summary["features"]]})
    st.plotly_chart(px.bar(importance.sort_values("mean_abs_shap"), x="mean_abs_shap", y="feature", orientation="h"), width="stretch")
    row = st.number_input("Flow row", min_value=0, max_value=len(pred)-1, value=0, step=1)
    values = pd.DataFrame({"feature": summary["features"], "contribution": [float(pred.iloc[row][f"shap__{f}"]) for f in summary["features"]]})
    st.plotly_chart(px.bar(values.sort_values("contribution"), x="contribution", y="feature", orientation="h", color="contribution", color_continuous_scale="RdBu"), width="stretch")
    st.caption(f"Row {row}: attack probability {pred.iloc[row].prob_attack:.4f}; raw margin {pred.iloc[row].raw_margin:.4f}; bias {pred.iloc[row].shap_bias:.4f}")
elif page == "CCRED drift":
    st.caption("Class-specific residuals remove the explanation expected from uncertainty and novelty. Window drift compares residual distributions with an independent reference.")
    st.plotly_chart(px.line(windows, y=["raw_shap", "class_shap", "ccred"], labels={"index":"Evaluation window", "value":"Standardized marginal Wasserstein distance"}), width="stretch")
    feature = st.selectbox("Residual feature", summary["features"])
    index = summary["features"].index(feature)
    with np.load(run_dir/"reference_distributions.npz") as refs:
        arrays = []
        for c in (0, 1):
            arrays.append(pd.DataFrame({"residual":refs[f"residual_{c}"][:, index], "distribution":f"Reference · predicted {c}"}))
            arrays.append(pd.DataFrame({"residual":pred.loc[pred.prediction==c, f"residual__{feature}"], "distribution":f"Current · predicted {c}"}))
    st.plotly_chart(px.histogram(pd.concat(arrays), x="residual", color="distribution", barmode="overlay", histnorm="probability density", nbins=50, opacity=.5), width="stretch")
    st.caption("The per-flow residual anomaly is distinct from the window-level drift statistic.")
elif page == "Joint risk & alerts":
    st.caption("Risk is the equal-weight mean of smoothed stable-window percentile ranks for U, N and CCRED. Trust index = 1 − risk; neither is a probability of correctness.")
    risk_chart()
    statuses = st.multiselect("Statuses", list(windows.status.unique()), default=list(windows.status.unique()))
    chosen = windows[windows.status.isin(statuses)]
    st.dataframe(chosen[["capture_id", "window_index", "U", "N", "ccred", "risk", "trust_index", "status"]], hide_index=True, width="stretch")
    if "operational_method" in windows:
        st.subheader("Operational recommendations")
        st.caption("U+N fallback uses its own calibrated thresholds. It is not a CCRED score and does not change the research comparisons.")
        st.dataframe(windows[["window_index", "operational_method", "operational_risk", "operational_status"]], hide_index=True)
    st.download_button("Download window log", windows.to_csv(index=False), f"{partition}_windows.csv", "text/csv")
else:
    table = pd.read_csv(run_dir/"monitor_comparison.csv")
    st.subheader("Nine baseline comparisons")
    view = table[table.partition == partition]
    st.plotly_chart(px.bar(view, x="method", y="alert_rate", color="method", labels={"alert_rate":"Escalation rate among eligible windows"}), width="stretch")
    st.dataframe(view[["method", "eligible_windows", "availability", "alert_rate", "events", "events_detected", "high_confidence_error_capture"]], hide_index=True)
    st.caption("Higher alert rates need not mean better monitoring. Compare stable false alarms, degradation detection and scoring availability together.")
    st.subheader("Execution status")
    st.dataframe(pd.DataFrame(list(summary["experiments"].items()), columns=["Experiment", "Status"]), hide_index=True)
    st.json(summary["performance"][partition])
    st.subheader("Paired capture bootstrap")
    st.json(summary["paired_comparisons"][f"{partition}__vs__u_plus_n"])
    st.download_button("Download summary JSON", summary_path.read_bytes(), "summary.json", "application/json")
