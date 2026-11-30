"""CICIoT2023 v2: source-disjoint final testing, exploratory shuffled windows."""
import argparse,json,sys,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evox_ddos.data import canonical_label,DEVELOPMENT,sha256
from evox_ddos.config import Config
from evox_ddos.experiments import run

HOLDOUT={'DDoS-HTTP_Flood','DDoS-SlowLoris'}
EXCLUDE={'label','category','binary_label','source_file','rate_was_infinite'}

def sample_sources(path,out,seed=42):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(seed);kept={};counts={};offset=0
    pf=pq.ParquetFile(path)
    features=[c for c in pf.schema.names if c not in EXCLUDE]
    for i,b in enumerate(pf.iter_batches(batch_size=250000)):
        d=b.to_pandas();d['source_row']=np.arange(offset,offset+len(d));offset+=len(d)
        valid=d.label.eq('BenignTraffic')|d.label.str.startswith('DDoS-')
        d=d.loc[valid].copy();d['sample_priority']=rng.random(len(d))
        for (src,label),g in d.groupby(['source_file','label'],sort=True):
            counts[src,label]=counts.get((src,label),0)+len(g)
            cap=60000 if label=='BenignTraffic' else 3000
            if src in kept:g=pd.concat([kept[src],g],ignore_index=True)
            kept[src]=g.nsmallest(cap,'sample_priority')
        if i%25==0:print('Scanned',offset,'records',flush=True)
    sample=pd.concat(kept.values(),ignore_index=True).drop(columns='sample_priority')
    sample.to_parquet(out/'sampled.parquet',index=False)
    audit={'total_rows_scanned':offset,'rows_selected_before_dedup':len(sample),'features':features,
      'source_counts':[dict(source_file=k[0],label=k[1],rows=int(v)) for k,v in counts.items()],
      'source_url':'https://www.kaggle.com/datasets/dhoogla/ciciotdataset2023','source_sha256':sha256(path),
      'sampling':'Uniform seeded priority reservoir per source: maximum 60000 benign or 3000 DDoS rows. Other attacks excluded.', 'seed':seed}
    (out/'sampling_audit.json').write_text(json.dumps(audit,indent=2))
    return sample,audit

def prepare(sample,audit,out,seed):
    out=Path(out);rng=np.random.default_rng(seed)
    d=sample.copy();features=audit['features']
    source_roles={}
    for label,g in d.groupby('label'):
        sources=np.array(sorted(g.source_file.unique()));sources=rng.permutation(sources)
        if label in HOLDOUT:
            source_roles.update({s:'unseen' for s in sources});continue
        ntest=2 if label=='BenignTraffic' else max(1,len(sources)//5)
        if len(sources)<=ntest:raise ValueError('Insufficient source groups for known family '+label)
        source_roles.update({s:('test' if i<ntest else 'development') for i,s in enumerate(sources)})
    d['source_role']=d.source_file.map(source_roles)
    # Feature selection uses development rows only.
    features=[c for c in features if d.loc[d.source_role=='development',c].nunique()>1]
    d[features]=d[features].replace([np.inf,-np.inf],np.nan)
    mapped=[canonical_label(v,'ciciot2023') for v in d.label]
    d['attack_family']=[m[1] for m in mapped];d['label']=[m[0] for m in mapped]
    d['predictor_hash']=pd.util.hash_pandas_object(d[features],index=False).astype(str)
    bad=d.groupby('predictor_hash').label.nunique();bad=set(bad[bad>1].index)
    conflicts=int(d.predictor_hash.isin(bad).sum());d=d.loc[~d.predictor_hash.isin(bad)]
    cross=d.groupby('predictor_hash').source_role.nunique();cross=set(cross[cross>1].index)
    cross_removed=int(d.predictor_hash.isin(cross).sum());d=d.loc[~d.predictor_hash.isin(cross)]
    before=len(d);d=d.drop_duplicates('predictor_hash');duplicate_removed=before-len(d)
    d['row_id']='iot:'+d.source_row.astype(str)
    parts=[]
    def add(g,name,n0,n1):
        a=g[g.label==0];b=g[g.label==1]
        if len(a)<n0 or len(b)<n1:raise ValueError(f'{name}: insufficient unique rows {len(a)}, {len(b)}')
        g=pd.concat([a.sample(n0,random_state=seed),b.sample(n1,random_state=seed)]).sample(frac=1,random_state=seed).copy()
        g['partition']=name;g['capture_id']='SIMULATED_POOL_'+name;g['sequence']=np.arange(len(g))
        g['provenance']='CICIOT2023_SOURCE_DISJOINT_FINAL_TEST_SIMULATED_WINDOWS'
        parts.append(g);return set(g.row_id)
    # Allocate development row pools, without allowing any final-test source in them.
    dev=d[d.source_role=='development'].sample(frac=1,random_state=seed)
    counts=[(12000,12000),(4000,4000),(4000,4000),(4000,4000),(4000,4000),(3000,3000),(5000,5000)]
    for name,(n0,n1) in zip(DEVELOPMENT,counts):
        used=add(dev,name,n0,n1);dev=dev.loc[~dev.row_id.isin(used)]
    te=d[d.source_role=='test'];unseen=d[d.source_role=='unseen']
    used=add(te,'test_known',4000,4000);te=te.loc[~te.row_id.isin(used)]
    used=add(pd.concat([te[te.label==0],unseen]),'test_unseen',2000,2000);te=te.loc[~te.row_id.isin(used)]
    add(te,'test_mixture',400,3600)
    frame=pd.concat(parts,ignore_index=True)
    assert not set(frame.loc[frame.partition.isin(DEVELOPMENT),'source_file']) & set(frame.loc[frame.partition.str.startswith('test_'),'source_file'])
    audit.update(partition_seed=seed,features=features,source_roles=source_roles,heldout_families=sorted(HOLDOUT),
      conflicting_rows_removed=conflicts,cross_role_overlap_rows_removed=cross_removed,duplicate_rows_removed=duplicate_removed,
      executed_rows=len(frame),protocol='Source-disjoint final testing. Development stages share source groups but use disjoint unique rows. Final scenarios use disjoint rows, not necessarily disjoint files. All windows shuffled; no chronology.',
      partitions=frame.groupby('partition').label.agg(['size','mean']).to_dict('index'))
    frame.to_parquet(out/'prepared.parquet',index=False)
    (out/'audit.json').write_text(json.dumps(audit,indent=2));(out/'features.json').write_text(json.dumps(features,indent=2))
    return frame,features,audit

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',default='results/iot');p.add_argument('--seed',type=int,default=42);p.add_argument('--prepared-dir',default='data/iot');p.add_argument('--reuse-sample',action='store_true');a=p.parse_args()
    prep=Path(a.prepared_dir)
    if a.reuse_sample:
        sample=pd.read_parquet(prep/'sampled.parquet');audit=json.loads((prep/'sampling_audit.json').read_text())
    else:sample,audit=sample_sources(a.data,prep,a.seed)
    frame,features,audit=prepare(sample,audit,prep,a.seed)
    print(json.dumps(audit['partitions'],indent=2),flush=True)
    run(frame,features,Config(seed=a.seed),a.out,'iot_exploratory',audit)
