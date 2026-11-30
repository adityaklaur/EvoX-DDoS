from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from evox_ddos.data import DEVELOPMENT, canonical_label
from evox_ddos.cli import predict_frame

def test_only_ddos_labels_are_accepted():
    assert canonical_label('DDoS-HTTP_Flood','ciciot2023') == (1,'ddos_http_flood')
    for label in ['DoS-HTTP_Flood','Mirai-greeth_flood','Recon-PortScan']:
        with pytest.raises(ValueError): canonical_label(label,'ciciot2023')

def test_iot_final_sources_and_rows_are_disjoint():
    p=Path('data/iot/prepared.parquet')
    if not p.exists():pytest.skip('IoT prepared data unavailable')
    d=pd.read_parquet(p)
    development=d.partition.isin(DEVELOPMENT)
    assert not set(d.loc[development,'source_file']) & set(d.loc[~development,'source_file'])
    assert not d.row_id.duplicated().any()
    assert not d.predictor_hash.duplicated().any()
    held=set(d.loc[(d.partition=='test_unseen')&(d.label==1),'attack_family'])
    assert held == {'ddos_http_flood','ddos_slowloris'}
    assert not held & set(d.loc[development,'attack_family'])

def test_fallback_preserves_missing_ccred(completed_run, demo):
    _,_,bundle=completed_run
    frame=demo
    test=frame[frame.partition=='test_known'].reset_index(drop=True)
    scores=bundle['monitor'].score(test)
    windows,_=bundle['monitor'].windows(test,scores)
    windows['ccred']=np.nan
    result=bundle['fusion'].evaluate(windows)
    assert result.risk.isna().all()
    assert result.status.eq('Insufficient data').all()
    assert result.operational_method.eq('u_plus_n').all()
    np.testing.assert_allclose(result.operational_risk,result.u_plus_n_risk)
    assert result.operational_status.equals(result.u_plus_n_status)
