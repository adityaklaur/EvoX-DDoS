from pathlib import Path
import joblib
import pytest
from evox_ddos.config import Config
from evox_ddos.data import FEATURES, make_demo
from evox_ddos.experiments import run


@pytest.fixture(scope="session")
def config():
    return Config(window_size=32, min_class_count=3, n_estimators=35,
                  escalation_alpha=.05, warning_alpha=.10, bootstrap_repeats=100)


@pytest.fixture(scope="session")
def demo(config):
    return make_demo(config)


@pytest.fixture(scope="session")
def completed_run(demo, config, tmp_path_factory):
    out = tmp_path_factory.mktemp("evox")/"run"
    summary = run(demo, FEATURES, config, out, "synthetic")
    bundle = joblib.load(out/"model_bundle.joblib")
    return out, summary, bundle

