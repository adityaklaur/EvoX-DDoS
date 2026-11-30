import joblib
import numpy as np
import pandas as pd
import pytest
import shap
from evox_ddos.conformal import SplitConformal,finite_sample_threshold
from evox_ddos.novelty import KNNNovelty
from evox_ddos.fusion import BASELINES, RiskFusion, smooth_percentile
from evox_ddos.cli import predict_frame
from evox_ddos.artifacts import file_manifest


def test_finite_sample_quantile_and_ties():
    assert finite_sample_threshold([.1,.2,.3,.4],.4)==.3
    assert np.isinf(finite_sample_threshold([.1,.2],.01))
    cp=SplitConformal(.4).fit(np.array([.1,.8,.3,.6]),np.array([0,1,0,1]))
    result=cp.predict(np.array([.5,.1]))
    assert result["sets"].shape==(2,2)
    assert result["pvalues"][1,0]==1.
    assert result["sets"][0].sum()==0


def test_conformal_exchangeable_coverage():
    rng=np.random.default_rng(74)
    p=rng.uniform(.01,.99,22000)
    y=rng.binomial(1,p)
    cp=SplitConformal(.1).fit(p[:2000],y[:2000])
    sets=cp.predict(p[2000:])["sets"]
    coverage=sets[np.arange(20000),y[2000:]].mean()
    assert .87 < coverage < .94


def test_novelty_far_point():
    x=np.random.default_rng(1).normal(size=(300,3))
    n=KNNNovelty().fit(x)
    assert n.score(np.array([[50.,50.,50.]]))[0] > 20*n.score(np.zeros((1,3)))[0]


def test_percentile_tail_preserves_escalation(config):
    signals={key for keys in BASELINES.values() for key in keys}
    scale=pd.DataFrame({key:np.linspace(0,1,100) for key in signals})
    threshold=pd.DataFrame({key:np.linspace(0,1.1,128) for key in signals})
    fusion=RiskFusion(config).fit_scaling(scale).fit_thresholds(threshold)
    far=pd.DataFrame({key:[10.] for key in signals})
    result=fusion.evaluate(far)
    assert all(result[f'{method}_alert'].iloc[0]==1 for method in BASELINES)
    ranks=smooth_percentile(np.array([1.01,1.1,2.]),np.linspace(0,1,100))
    assert np.all(np.diff(ranks)>0) and np.all(ranks<1)


def test_native_tree_shap_matches_library(completed_run,demo):
    _,_,bundle=completed_run
    model=bundle["monitor"]
    x=model.preprocessor.transform(demo[demo.partition=="test_known"].head(12))
    native,bias,margin=model.classifier.explain(x)
    library=shap.TreeExplainer(model.classifier.model,model_output="raw",feature_perturbation="tree_path_dependent")
    explained=library(x)
    np.testing.assert_allclose(native,explained.values,atol=1e-4,rtol=1e-4)
    np.testing.assert_allclose(native.sum(axis=1)+bias,margin,atol=1e-4)


def test_save_reload_predictions(completed_run,demo,tmp_path):
    _,_,bundle=completed_run
    frame=demo[demo.partition=="test_known"].head(64)
    before=bundle["monitor"].score(frame)
    joblib.dump(bundle,tmp_path/"reload.joblib")
    after=joblib.load(tmp_path/"reload.joblib")["monitor"].score(frame)
    for key in ("prob_attack","U","N","residual_anomaly"):
        np.testing.assert_allclose(before[key],after[key],rtol=0,atol=0)


def test_monitor_does_not_consult_labels(completed_run,demo):
    _,_,bundle=completed_run
    model=bundle["monitor"]
    frame=demo[demo.partition=="test_known"].head(128).copy()
    changed=frame.drop(columns=["label","attack_family"])
    a=model.score(frame); b=model.score(changed)
    for key in ("prediction","U","N","residuals"):
        np.testing.assert_array_equal(a[key],b[key])
    wa,_=model.windows(frame,a); wb,_=model.windows(changed,b)
    np.testing.assert_array_equal(wa.ccred,wb.ccred)


def test_held_out_reference_is_separate(completed_run):
    _,_,bundle=completed_run
    ids=bundle["monitor"].fit_row_ids
    assert not set(ids["reference_fit"]) & set(ids["reference_eval"])
    assert all(not any(str(x).startswith("test_") for x in values) for values in ids.values())


def test_missing_class_and_short_windows(completed_run,demo):
    _,_,bundle=completed_run
    model=bundle["monitor"]
    frame=demo[demo.partition=="test_known"].head(64)
    scores=model.score(frame)
    scores["prediction"][:]=1
    windows,_=model.windows(frame,scores)
    result=bundle["fusion"].evaluate(windows)
    assert result.risk.isna().all()
    assert result.status.eq("Insufficient data").all()
    with pytest.raises(ValueError,match="No complete"):
        model.windows(frame.head(2),model.score(frame.head(2)))


def test_thresholds_have_independent_scaling(completed_run,demo):
    _,summary,bundle=completed_run
    model,fusion=bundle["monitor"],bundle["fusion"]
    before={k:dict(v) for k,v in fusion.thresholds.items()}
    frame=demo[demo.partition=="test_shift"].head(256)
    scores=model.score(frame); windows,_=model.windows(frame,scores)
    evaluated=fusion.evaluate(windows)
    assert before==fusion.thresholds
    assert all(0<=v<=summary["config"]["escalation_alpha"] for v in fusion.calibration_rates.values())
    assert evaluated.risk.dropna().between(0,1).all()
    with pytest.raises(ValueError,match="Need >="):
        RiskFusion(model.config).fit_scaling(pd.concat([windows]*5)).fit_thresholds(windows.head(2))


def test_end_to_end_outputs(completed_run):
    out,summary,_=completed_run
    assert len(summary["classification"])==4
    assert len(summary["monitoring"]["test_known"])==len(BASELINES)==9
    for name in ("summary.json","model_bundle.joblib","file_manifest.json","classification_metrics.csv",
                 "monitor_comparison.csv","test_known_predictions.parquet","test_unseen_windows.csv",
                 "figures/global_shap.png","figures/monitor_comparison.png"):
        assert (out/name).stat().st_size>0
    assert summary["experiments"]["E5"].startswith("NOT RUN")


def test_inference_accepts_unlabelled_and_small_batch(completed_run,demo):
    _,_,bundle=completed_run
    features=bundle["monitor"].features
    pred,windows,dropped=predict_frame(bundle,demo[features].head(5))
    assert len(pred)==5 and windows.empty and dropped==5
    pred,windows,dropped=predict_frame(bundle,demo[features].head(128))
    assert len(pred)==128 and len(windows)==4 and dropped==0

