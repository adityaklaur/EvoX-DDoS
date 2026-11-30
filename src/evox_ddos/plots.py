from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import precision_recall_curve, roc_curve


def build_figures(out, summary):
    out = Path(out)
    figures = out / "figures"
    figures.mkdir(exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                         "font.size": 10, "figure.facecolor": "white"})
    suffix = "Synthetic demonstration" if summary["source"] == "synthetic" else "Supplied-data evaluation"
    metrics = summary["classification"]["test_known"]
    fig, ax = plt.subplots(figsize=(6, 4.6))
    cm = np.array(metrics["confusion_matrix"])
    ax.imshow(cm, cmap="Blues")
    for (i, j), value in np.ndenumerate(cm):
        ax.text(j, i, str(value), ha="center", va="center", color="white" if value > cm.max()/2 else "#102337")
    ax.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Benign", "DDoS"], yticklabels=["Benign", "DDoS"],
           xlabel="Predicted class", ylabel="True class", title=f"Known-family classification\n{suffix}")
    fig.tight_layout(); fig.savefig(figures/"confusion_matrix.png", dpi=170); plt.close(fig)
    results = pd.read_csv(out/"monitor_comparison.csv")
    pivot = results.pivot(index="method", columns="partition", values="alert_rate")
    fig, ax = plt.subplots(figsize=(11, 6))
    pivot.plot.bar(ax=ax, width=.8, colormap="viridis")
    ax.set(ylabel="Fraction of eligible windows escalated", xlabel="", ylim=(0, 1.06),
           title=f"Reliability alerts across nine baselines\n{suffix}; alert rate is not detection accuracy")
    ax.tick_params(axis="x", rotation=30)
    ax.legend(fontsize=8, loc="upper left", ncol=2)
    fig.tight_layout(); fig.savefig(figures/"monitor_comparison.png", dpi=160); plt.close(fig)
    pred = pd.read_parquet(out/"test_known_predictions.parquet")
    fig, axs = plt.subplots(1, 2, figsize=(9, 4))
    fpr, tpr, _ = roc_curve(pred.label, pred.prob_attack)
    precision, recall, _ = precision_recall_curve(pred.label, pred.prob_attack)
    axs[0].plot(fpr, tpr, color="#146b8a"); axs[0].plot([0, 1], [0, 1], "--", color="#b0b8c1")
    axs[0].set(xlabel="False positive rate", ylabel="True positive rate", title="ROC")
    axs[1].plot(recall, precision, color="#146b8a"); axs[1].set(xlabel="Recall", ylabel="Precision", title="Precision–recall")
    fig.suptitle(suffix); fig.tight_layout(); fig.savefig(figures/"classification_curves.png", dpi=160); plt.close(fig)
    importance = pd.read_csv(out/"global_importance.csv").nlargest(20, "mean_abs_shap").sort_values("mean_abs_shap")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(importance.feature, importance.mean_abs_shap, color="#167e88")
    ax.set(xlabel="Mean absolute TreeSHAP contribution (raw log-odds)", title=f"Global explanations\n{suffix}")
    fig.tight_layout(); fig.savefig(figures/"global_shap.png", dpi=160); plt.close(fig)
    timeline = pd.read_csv(out/"test_shift_windows.csv") if (out/"test_shift_windows.csv").exists() else pd.read_csv(out/"test_known_windows.csv")
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(timeline.index, timeline.risk, color="#0a758a", label="EvoX risk index")
    for key, color in (("warning", "#e3a435"), ("escalation", "#be4054")):
        value = summary["thresholds"]["evox_ccred"][key]
        if value is not None:
            ax.axhline(value, color=color, linestyle="--", label=key.capitalize())
    ax.set(xlabel="Evaluation window (manifest order, not verified chronology)", ylabel="Risk index", ylim=(0, 1.05), title=suffix)
    ax.legend(ncol=3); fig.tight_layout(); fig.savefig(figures/"risk_windows.png", dpi=160); plt.close(fig)

