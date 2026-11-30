import json
import numpy as np
import pandas as pd
import pytest
from evox_ddos.data import (FEATURES, DEVELOPMENT, canonical_label, prepare_csvs,
                            read_dataset, validate_dataset, audit_csv_dir)
from evox_ddos.preprocessing import validate_features, Preprocessor


@pytest.mark.parametrize("label,expected", [("BENIGN", (0,"benign")), ("DrDoS_NTP",(1,"ntp")),
                                            ("UDP-lag",(1,"udplag")), ("Syn",(1,"syn"))])
def test_label_mapping(label, expected):
    assert canonical_label(label,"cicddos2019") == expected


@pytest.mark.parametrize("label", ["DoS-UDP_Flood", "Mirai-greeth_flood", "unrecognized"])
def test_iot_other_attack_never_mapped_as_ddos(label):
    with pytest.raises(ValueError, match="Unknown or non-DDoS"):
        canonical_label(label,"ciciot2023")


def test_iot_ddos_mapping():
    assert canonical_label("DDoS-UDP_Flood", "ciciot2023") == (1,"ddos_udp_flood")


def test_partition_contract(demo):
    audit=validate_dataset(demo,FEATURES)
    assert audit["held_out_families"] == ["ntp"]
    assert len(audit["partitions"]) == 11


def test_capture_leakage_rejected(demo):
    bad=demo.copy()
    bad.loc[bad.partition=="test_known","capture_id"]="train_sim_0000"
    with pytest.raises(ValueError,match="LEAKAGE"):
        validate_dataset(bad,FEATURES)


def test_duplicate_predictors_rejected(demo):
    bad=demo.copy()
    i=bad.index[bad.partition=="test_known"][0]
    bad.loc[i,FEATURES]=bad.loc[0,FEATURES].to_numpy()
    with pytest.raises(ValueError,match="identical predictor"):
        validate_dataset(bad,FEATURES)


def test_holdout_leakage_rejected(demo):
    bad=demo.copy()
    bad.loc[(bad.partition=="reference_fit") & (bad.label==1),"attack_family"]="ntp"
    with pytest.raises(ValueError,match="held-out attack"):
        validate_dataset(bad,FEATURES)


@pytest.mark.parametrize("column", ["Source IP", "Flow ID", "Destination Port", "label", "attack_type", "timestamp", "Unnamed: 0", "Inbound"])
def test_predictor_leakage_exclusions(column):
    with pytest.raises(ValueError, match="Unsafe"):
        validate_features(["idle_mean",column])


def test_idle_and_packet_length_are_safe():
    validate_features(["idle_mean","fwd_packet_length_mean"])


def test_preprocessing_train_only():
    training=pd.DataFrame({"a":[1.,3.,np.nan],"b":[2.,4.,6.]})
    p=Preprocessor(["a","b"]).fit(training)
    before=p.imputer.statistics_.copy()
    prediction=p.transform(pd.DataFrame({"a":[np.nan,10000],"b":[8.,np.inf]}))
    assert prediction[0,0]==2.
    assert prediction[1,1]==4.
    np.testing.assert_array_equal(before,p.imputer.statistics_)


def test_schema_and_invalid_numeric():
    p=Preprocessor(["a","b"])
    with pytest.raises(ValueError,match="Nonnumeric"):
        p.fit(pd.DataFrame({"a":["broken"],"b":[2]}))
    with pytest.raises(ValueError,match="entirely missing"):
        p.fit(pd.DataFrame({"a":[np.nan,np.inf],"b":[2,3]}))


def test_raw_csv_manifest_ingestion(demo,tmp_path):
    manifest=[]
    for partition,g in demo.groupby("partition"):
        subset=pd.concat([g[g.label==0].head(4),g[g.label==1].head(4)]).copy()
        raw=subset[FEATURES].copy()
        raw[" Label "]=subset.attack_family.map({"benign":"BENIGN","udp":"UDP","syn":"Syn","ntp":"DrDoS_NTP"})
        path=tmp_path/f"{partition}.csv"
        raw.to_csv(path,index=False)
        manifest.append({"path":path.name,"capture_id":partition+"_capture","partition":partition})
    pd.DataFrame(manifest).to_csv(tmp_path/"manifest.csv",index=False)
    out=tmp_path/"prepared.parquet"
    audit=prepare_csvs(tmp_path/"manifest.csv",FEATURES,"cicddos2019",out)
    frame,validated=read_dataset(out,FEATURES)
    assert len(frame)==88
    assert validated["held_out_families"]==["ntp"]
    assert len(audit["source_files"])==11
    assert all(len(f["sha256"])==64 for f in audit["source_files"])
    assert len(audit_csv_dir(tmp_path))==12

