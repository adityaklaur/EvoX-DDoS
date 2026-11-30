"""Download the audited Kaggle IoT artifact and verify its exact content hash."""
import argparse,hashlib,urllib.request
from pathlib import Path
EXPECTED='788b23fae99ab59cbe838add0dfc5d8b114fc6fad512855a7348ea1fbafaf1d0'
p=argparse.ArgumentParser();p.add_argument('--out-dir',default='data/raw_iot');a=p.parse_args()
out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
base='https://www.kaggle.com/api/v1/datasets/download/dhoogla/ciciotdataset2023/'
for name in ['cleaning_report.json','ciciot2023.parquet']:
 dest=out/name
 if not dest.exists():
  temp=dest.with_suffix(dest.suffix+'.part')
  with urllib.request.urlopen(base+name,timeout=120) as response,temp.open('wb') as f:
   while b:=response.read(8*1024*1024):f.write(b)
  temp.replace(dest)
 print(name,dest.stat().st_size,flush=True)
h=hashlib.sha256()
with (out/'ciciot2023.parquet').open('rb') as f:
 while b:=f.read(8*1024*1024):h.update(b)
if h.hexdigest()!=EXPECTED:
 raise ValueError('Dataset differs from audited version 2. Do not silently reuse this protocol; obtain the pinned version from Kaggle version history.')
print('Audited dataset SHA256 verified')
