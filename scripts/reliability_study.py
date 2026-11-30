"""Development-only model selection; inspected historical tests are reanalysis."""
from pathlib import Path
import json,sys,argparse
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, recall_score
from sklearn.model_selection import GroupKFold
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evox_ddos.preprocessing import Preprocessor
from evox_ddos.classifier import Classifier
from evox_ddos.config import Config
from evox_ddos.experiments import run
from evox_ddos.artifacts import write_json

CANDIDATES=[dict(name='original',n_estimators=100,max_depth=4,subsample=.9,colsample_bytree=.9,min_child_weight=1,reg_lambda=1),
 dict(name='deterministic',n_estimators=250,max_depth=4,subsample=1.,colsample_bytree=1.,min_child_weight=1,reg_lambda=1),
 dict(name='regularized',n_estimators=250,max_depth=3,subsample=1.,colsample_bytree=1.,min_child_weight=10,reg_lambda=10)]

def select_config(frame,features,dataset,out):
    # Labels from every final test and calibration/reference role are excluded.
    dev=frame[frame.partition.isin(['train','model_val'])].reset_index(drop=True)
    folds=[]
    if dataset=='iot':
        groups=dev.groupby('source_file').label.agg(['min','max'])
        for label in [0,1]:
            sources=sorted(groups[(groups['min']==label)&(groups['max']==label)].index)
            if label==0: assignments={s:i%2 for i,s in enumerate(sources)}
            else: assignments.update({s:i%2 for i,s in enumerate(sources)})
        indices=dev.source_file.map(assignments)
        if indices.isna().any():raise ValueError('Unexpected mixed or missing source')
        folds=[(np.flatnonzero(indices!=i),np.flatnonzero(indices==i)) for i in range(2)]
    else:
        folds=list(GroupKFold(n_splits=3).split(dev,dev.label,dev.source_file))
    results=[]
    for candidate in CANDIDATES:
        for fold,(tr,va) in enumerate(folds):
            train,val=dev.iloc[tr],dev.iloc[va]
            assert not set(train.source_file)&set(val.source_file)
            if train.label.nunique()!=2 or val.label.nunique()!=2:raise ValueError('Fold missing a class')
            # Split training rows for a classification threshold, leaving outer validation untouched.
            idx=np.random.default_rng(42).permutation(len(train));cut=int(.8*len(idx))
            inner,threshold=train.iloc[idx[:cut]],train.iloc[idx[cut:]]
            prep=Preprocessor(features).fit(inner)
            cfg=Config(**{k:v for k,v in candidate.items() if k!='name'})
            model=Classifier(cfg).fit(prep.transform(inner),inner.label.to_numpy(),prep.transform(threshold),threshold.label.to_numpy())
            pred=model.probability(prep.transform(val))>=model.threshold
            results.append(dict(candidate=candidate['name'],fold=fold,balanced_accuracy=balanced_accuracy_score(val.label,pred),recall=recall_score(val.label,pred),threshold=model.threshold,train_sources=sorted(train.source_file.unique()),validation_sources=sorted(val.source_file.unique())))
    scores=pd.DataFrame(results).groupby('candidate').balanced_accuracy.mean()
    # Resolve ties by prespecified candidate order, not evaluation outcomes.
    name=max(CANDIDATES,key=lambda c:scores[c['name']])['name']
    selected=next(c for c in CANDIDATES if c['name']==name)
    write_json(out,dict(selection='Mean grouped development balanced accuracy; train/model_val only; fixed candidate order tie break',results=results,means=scores.to_dict(),selected=selected))
    return {k:v for k,v in selected.items() if k!='name'}

def feature_control(frame,features):
    d=frame.copy()
    hashes=pd.util.hash_pandas_object(d[features].astype(float).replace([np.inf,-np.inf],np.nan),index=False)
    d['_h']=hashes.to_numpy()
    cross=d.groupby('_h').partition.nunique();bad=set(cross[cross>1].index)
    removed_cross=int(d._h.isin(bad).sum());d=d[~d._h.isin(bad)]
    conflict=d.groupby('_h').label.nunique();bad=set(conflict[conflict>1].index)
    removed_conflict=int(d._h.isin(bad).sum());d=d[~d._h.isin(bad)]
    before=len(d);d=d.drop_duplicates('_h')
    return d.drop(columns='_h').reset_index(drop=True),dict(cross_partition_rows_removed=removed_cross,conflicting_rows_removed=removed_conflict,within_partition_duplicates_removed=before-len(d))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dataset',choices=['ddos','iot'],required=True);p.add_argument('--seed',type=int,default=42);p.add_argument('--selected-config');p.add_argument('--mode',choices=['pooled','class_conditional'],default='class_conditional');p.add_argument('--out',required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];base=root/'data'/('supplied_'+str(a.seed) if a.dataset=='ddos' else ('iot' if a.seed==42 else 'iot_'+str(a.seed)))
    frame=pd.read_parquet(base/'prepared.parquet');features=json.loads((base/'features.json').read_text())
    excluded=['packet_count','total_sum'] if a.dataset=='iot' else []
    features=[c for c in features if c not in excluded]
    frame,cleaning=feature_control(frame,features)
    if a.selected_config:cfg=json.loads(Path(a.selected_config).read_text())['selected'];cfg={k:v for k,v in cfg.items() if k!='name'}
    else:
        cfg=select_config(frame,features,a.dataset,root/'results'/f'{a.dataset}_development_selection.json')
    config=Config(seed=a.seed,conformal_mode=a.mode,**cfg)
    provenance=dict(base_prepared=str(base.relative_to(root)),excluded_features=excluded,reason='IoT aggregation-window sensitivity control; not proof that all collection artifacts are removed',cleaning=cleaning,selection_scope='train and model_val only',evaluation_status='EXPLORATORY REANALYSIS: historical test results were inspected before this revision; no independent confirmation claimed')
    out=Path(a.out);out.parent.mkdir(exist_ok=True,parents=True)
    run(frame,features,config,out,'reliability_reanalysis',provenance)
