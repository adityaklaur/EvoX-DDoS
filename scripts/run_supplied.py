"""Reproducible supplied-Parquet experiment. Windows are simulated, not captures."""
import argparse, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evox_ddos.data import canonical_label, sha256, DEVELOPMENT
from evox_ddos.preprocessing import normalize_name, validate_features
from evox_ddos.config import Config
from evox_ddos.experiments import run


def prepare(folder, out, seed=42):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    frames=[];manifest=[]
    for path in sorted(Path(folder).glob('*.parquet')):
        d=pd.read_parquet(path);d.columns=[normalize_name(c) for c in d]
        if len(set(d.columns))!=len(d.columns): raise ValueError('Column collision')
        original=d.label.value_counts().to_dict()
        mapped=[canonical_label(x,'cicddos2019') for x in d.label]
        d['label']=[x[0] for x in mapped];d['attack_family']=[x[1] for x in mapped]
        d['source_file']=path.name;d['row_id']=[path.name+':'+str(i) for i in range(len(d))]
        d['original_role']='train' if '-training' in path.name else 'test'
        frames.append(d);manifest.append(dict(file=path.name,sha256=sha256(path),rows=len(d),labels=original))
    if not frames: raise ValueError('No Parquet inputs')
    d=pd.concat(frames,ignore_index=True)
    features=[c for c in frames[0] if c not in ['label','attack_family','source_file','row_id','original_role']]
    validate_features(features)
    d[features]=d[features].replace([np.inf,-np.inf],np.nan)
    # Remove constant columns using development data only; retain original hashes for audit.
    features=[c for c in features if d.loc[d.original_role=='train',c].nunique()>1]
    h=pd.util.hash_pandas_object(d[features],index=False)
    conflicts=pd.DataFrame({'h':h,'label':d.label}).groupby('h').label.nunique()
    bad=set(conflicts[conflicts>1].index)
    conflict_rows=int(h.isin(bad).sum());d=d.loc[~h.isin(bad)].copy();d['predictor_hash']=h.loc[d.index].astype(str)
    before=len(d)
    # Exclude ALL predictor groups that overlap official train/test roles; no evaluation contamination.
    overlap=d.groupby('predictor_hash').original_role.nunique();cross=set(overlap[overlap>1].index)
    cross_rows=int(d.predictor_hash.isin(cross).sum());d=d.loc[~d.predictor_hash.isin(cross)]
    d=d.drop_duplicates('predictor_hash').reset_index(drop=True)
    rng=np.random.default_rng(seed)
    tr=d[d.original_role=='train'];te=d[d.original_role=='test']
    known=set(tr.loc[tr.label==1,'attack_family'])
    # Stratified row allocation is exploratory: no session metadata exists in this export.
    allocations={k:[] for k in DEVELOPMENT}
    fractions=[.36,.10,.10,.08,.08,.10,.18]
    for _,g in tr.groupby('attack_family'):
        indices=rng.permutation(g.index)
        for name,ix in zip(DEVELOPMENT,np.split(indices,np.cumsum(np.floor(np.array(fractions[:-1])*len(g)).astype(int)))):
            allocations[name].extend(ix)
    parts=[]
    def add(g,name,limit=None):
        if limit and len(g)>limit: g=g.sample(limit,random_state=seed)
        g=g.sample(frac=1,random_state=seed).copy();g['partition']=name
        g['capture_id']='SIMULATED_POOL_'+name;g['sequence']=np.arange(len(g))
        g['provenance']='SUPPLIED_PARQUET_EXPLORATORY_ROW_SPLIT_NO_CAPTURE_METADATA'
        parts.append(g)
    for name,ix in allocations.items(): add(d.loc[ix],name,20000 if name=='train' else None)
    # Disjoint benign pools and attack rows for three evaluation conditions.
    benign=te[te.label==0].sample(frac=1,random_state=seed)
    b1,b2,b3=np.array_split(benign.index,3)
    known_attack=te[(te.label==1)&te.attack_family.isin(known)].sample(frac=1,random_state=seed)
    ka1,ka2=np.array_split(known_attack.index,2)
    unseen=te[(te.label==1)&~te.attack_family.isin(known)]
    # Bounded, declared sampling; balanced main scenarios permit class-conditional windows.
    def sample(g,n): return g.sample(min(n,len(g)),random_state=seed)
    add(pd.concat([sample(te.loc[b1],5000),sample(te.loc[ka1],5000)]),'test_known')
    add(pd.concat([sample(te.loc[b2],5000),sample(unseen,5000)]),'test_unseen')
    add(pd.concat([sample(te.loc[b3],600),sample(te.loc[ka2],5400)]),'test_mixture')
    frame=pd.concat(parts,ignore_index=True)
    audit=dict(files=manifest,input_rows=sum(x['rows'] for x in manifest),conflicting_binary_label_rows_removed=conflict_rows,
      cross_role_overlap_rows_removed=cross_rows,other_duplicate_rows_removed=before-cross_rows-len(d),
      retained_unique_rows=len(d),executed_rows=len(frame),seed=seed,features=features,
      known_families=sorted(known),unseen_families=sorted(set(unseen.attack_family)),
      protocol='Original filename roles preserved. Stratified random development rows, disjoint sampled test rows. Simulated shuffled windows. No independent captures or verified chronology.',
      partitions=frame.groupby('partition').label.agg(['size','mean']).to_dict('index'))
    frame.to_parquet(out/'prepared.parquet',index=False)
    (out/'audit.json').write_text(json.dumps(audit,indent=2));(out/'features.json').write_text(json.dumps(features,indent=2))
    return frame,features,audit

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data-dir',required=True);ap.add_argument('--out',default='results/supplied');ap.add_argument('--seed',type=int,default=42)
    a=ap.parse_args();prep=Path('data')/('supplied_'+str(a.seed))
    frame,features,audit=prepare(a.data_dir,prep,a.seed)
    print(json.dumps(audit['partitions'],indent=2),flush=True)
    run(frame,features,Config(seed=a.seed),a.out,'supplied_exploratory',audit)
