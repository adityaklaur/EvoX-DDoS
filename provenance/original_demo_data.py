"""Deterministic, explicitly synthetic flow-like data for software verification only."""
import numpy as np
import pandas as pd

FEATURES = [
    'Flow Duration', 'Flow Packets/s', 'Flow Bytes/s', 'Fwd Packet Length Mean',
    'Bwd Packet Length Mean', 'SYN Flag Count', 'ACK Flag Count',
    'Packet Length Std', 'Active Mean', 'Idle Mean', 'Bwd Packets/s', 'Down/Up Ratio'
]
KNOWN = ['Benign', 'UDP_Flood', 'SYN_Flood']
UNSEEN = 'NTP_Amplification'

# These feature distributions are illustrative, not estimates of the CIC dataset.
MEANS = {
    'Benign': [650, 145, 21000, 185, 155, 7, 12, 70, 120, 220, 65, .9],
    'UDP_Flood': [410, 650, 120000, 135, 65, 13, 6, 125, 75, 180, 19, .3],
    'SYN_Flood': [300, 580, 70000, 65, 29, 38, 4, 85, 66, 155, 15, .2],
    'NTP_Amplification': [490, 720, 160000, 165, 95, 10, 4, 160, 105, 135, 23, .5],
}
SD = np.array([190, 165, 38000, 70, 57, 14, 7, 43, 41, 65, 27, .45], dtype=float)

def make_synthetic(n, seed, families=None, mix=None, shift=0., capture_prefix='demo'):
    """Return a fabricated verification dataset with explicit provenance tags."""
    rng = np.random.default_rng(seed)
    families = families or KNOWN
    probabilities = np.array(mix if mix is not None else [1/len(families)]*len(families))
    probabilities /= probabilities.sum()
    chosen = rng.choice(families, size=n, p=probabilities)
    centers = np.array([MEANS[f] for f in chosen], float)
    x = centers + rng.normal(size=(n, len(FEATURES))) * SD
    # Shift is a deliberately artificial sensor/capture change used only for smoke testing.
    x[:, [1, 2, 7]] += shift * SD[[1,2,7]]
    x[:, 0:11] = np.maximum(x[:, 0:11], 0)
    x[:, 11] = np.maximum(x[:, 11], 0.01)
    df = pd.DataFrame(x, columns=FEATURES)
    df['attack_family'] = chosen
    df['label'] = (chosen != 'Benign').astype(int)
    df['capture_id'] = [f'{capture_prefix}_capture_{i//100:04d}' for i in range(n)]
    df['provenance'] = 'SYNTHETIC_NOT_NETWORK_CAPTURE'
    return df


def demonstration_partitions():
    """Disjoint simulated captures; no data is copied between partitions."""
    return {
        'train': make_synthetic(1100, 110, capture_prefix='train'),
        'model_val': make_synthetic(320, 120, capture_prefix='modelval'),
        'conformal_cal': make_synthetic(350, 130, capture_prefix='conformal'),
        'reference': make_synthetic(450, 140, capture_prefix='reference'),
        'threshold_val': make_synthetic(450, 150, capture_prefix='threshold'),
        'test_known': make_synthetic(550, 160, capture_prefix='testknown'),
        'test_unseen': make_synthetic(550, 170, families=['Benign',UNSEEN], mix=[.45,.55], capture_prefix='testunseen'),
        'test_shift': make_synthetic(550, 180, shift=2.0, capture_prefix='testshift'),
        'test_mixture': make_synthetic(550, 190, mix=[.07,.86,.07], capture_prefix='testmixture'),
    }


def read_partitioned_csv(path):
    """Load user-prepared real data; must include independently assigned split labels.

    Required columns: partition, label, attack_family, capture_id and >=2 numeric predictors.
    No automatic random split is applied to supplied dataset data.
    """
    df = pd.read_csv(path, low_memory=False)
    required = {'partition', 'label', 'attack_family', 'capture_id'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f'Missing required columns: {sorted(missing)}. See README for preparation instructions.')
    partitions = ['train','model_val','conformal_cal','reference','threshold_val',
                  'test_known','test_unseen']
    found = set(df['partition'].astype(str).unique())
    if not set(partitions).issubset(found):
        raise ValueError(f'Missing required partitions: {sorted(set(partitions)-found)}')
    if df['label'].isnull().any() or not set(df['label'].unique()).issubset({0,1}):
        raise ValueError('label must contain only integers 0 (benign) and 1 (DDoS).')
    groups = df.groupby('capture_id')['partition'].nunique()
    if (groups > 1).any():
        raise ValueError('LEAKAGE: capture_id appears in more than one partition.')
    unseen_fam = set(df.loc[df['partition']=='test_unseen','attack_family']) - {'Benign'}
    dev = df[df['partition'].isin(['train','model_val','conformal_cal','reference','threshold_val'])]
    overlap = unseen_fam & set(dev['attack_family'])
    if overlap:
        raise ValueError(f'LEAKAGE: held-out families in development data: {sorted(overlap)}')
    cols = [c for c in df.columns if c not in required | {'provenance'} and pd.api.types.is_numeric_dtype(df[c])]
    banned = ('ip','timestamp','flow id','src port','dst port','source port','destination port','id')
    cols = [c for c in cols if not any(token in c.lower() for token in banned)]
    if len(cols)<2:
        raise ValueError('Need at least two safe numeric predictor columns.')
    return {p: df[df.partition==p].copy() for p in found}, cols


def audit_csv_dir(folder):
    """Small bounded audit; does NOT silently merge or train on official CIC files."""
    from pathlib import Path
    paths=sorted(Path(folder).rglob('*.csv'))
    if not paths: raise ValueError(f'No CSV files found in {folder}')
    report=[]
    for p in paths:
        try:
            part=pd.read_csv(p,nrows=250,low_memory=False)
            candidates=[c for c in part if c.strip().lower() in ('label','attack','class')]
            labelcounts=part[candidates[0]].astype(str).value_counts().head(8).to_dict() if candidates else {}
            report.append({'file':str(p),'size_bytes':p.stat().st_size,'columns':len(part.columns),
                           'sample_rows':len(part),'label_column':candidates[0] if candidates else None,
                           'sample_labels':labelcounts})
        except Exception as exc:
            report.append({'file':str(p),'error':str(exc)})
    return report
