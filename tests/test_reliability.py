import numpy as np
import pytest
from evox_ddos.conformal import SplitConformal
from evox_ddos.config import Config

def test_class_conditional_uses_separate_calibration_distributions():
    p=np.array([.1,.2,.9,.6]);y=np.array([0,0,1,1])
    model=SplitConformal(.5,mode='class_conditional').fit(p,y)
    np.testing.assert_allclose(model.class_thresholds,[.2,.4])
    result=model.predict(np.array([.7]))
    assert result['sets'].tolist()==[[False,True]]
    np.testing.assert_allclose(result['pvalues'],[[1/3,2/3]])
    pooled=SplitConformal(.5).fit(p,y).predict(np.array([.7]))
    assert pooled['sets'].tolist()==[[False,False]]

def test_class_conditional_small_calibration_is_conservative():
    m=SplitConformal(.1,'class_conditional').fit([.1,.9],[0,1])
    assert np.isinf(m.class_thresholds).all()
    assert m.predict(np.array([0.,.5,1.]))['sets'].all()

def test_class_conditional_requires_both_labels():
    with pytest.raises(ValueError,match='both classes'):
        SplitConformal(.1,'class_conditional').fit([.1,.2],[0,0])

def test_old_pooled_artifact_remains_compatible():
    m=SplitConformal().fit([.1,.9],[0,1]);before=m.predict(np.array([.3,.7]))
    del m.mode
    after=m.predict(np.array([.3,.7]))
    np.testing.assert_array_equal(before['sets'],after['sets'])
    np.testing.assert_allclose(before['pvalues'],after['pvalues'])

def test_invalid_regularization_and_sampling_rejected():
    for kwargs in [dict(subsample=0),dict(colsample_bytree=1.1),dict(reg_lambda=-1),dict(conformal_mode='wrong')]:
        with pytest.raises(ValueError):Config(**kwargs)
