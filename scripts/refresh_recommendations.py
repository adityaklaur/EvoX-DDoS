"""Add explicitly labelled U+N fallback recommendations to saved window logs."""
from pathlib import Path
import json,sys
import pandas as pd
import joblib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evox_ddos.artifacts import file_manifest,write_json
root=Path(__file__).resolve().parents[1]
for name in ['supplied','iot']:
 out=root/'results'/name
 bundle=joblib.load(out/'model_bundle.joblib')
 for p in out.glob('test_*_windows.csv'):
  w=pd.read_csv(p);updated=bundle['fusion'].evaluate(w)
  pd.testing.assert_series_equal(w.risk,updated.risk,check_names=False,rtol=1e-10,atol=1e-12)
  updated.to_csv(p,index=False)
 write_json(out/'file_manifest.json',file_manifest(out))
 print('Updated recommendation logs:',name)
