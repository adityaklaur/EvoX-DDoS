import numpy as np
import pytest
from evox_ddos.data import canonical_label
from evox_ddos.cli import predict_frame

def test_portmap():
    assert canonical_label('Portmap','cicddos2019') == (1,'portmap')

def test_inference_rejects_normalization_collision():
    import pandas as pd
    with pytest.raises(ValueError,match='collision'):
        predict_frame({},pd.DataFrame({'A B':[1],'a_b':[2]}))

def test_supplied_partition_integrity():
    import pandas as pd
    from pathlib import Path
    p=Path('data/supplied_42/prepared.parquet')
    if not p.exists(): pytest.skip('Supplied export not prepared')
    d=pd.read_parquet(p)
    assert not d.predictor_hash.duplicated().any()
    assert not d.row_id.duplicated().any()
    assert d.loc[d.partition.str.startswith('test_'),'original_role'].eq('test').all()
    assert d.loc[~d.partition.str.startswith('test_'),'original_role'].eq('train').all()
    unknown=set(d.loc[(d.partition=='test_unseen')&(d.label==1),'attack_family'])
    assert not unknown & set(d.loc[~d.partition.str.startswith('test_'),'attack_family'])
