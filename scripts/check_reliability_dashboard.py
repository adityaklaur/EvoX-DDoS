from pathlib import Path
import os
from streamlit.testing.v1 import AppTest
root=Path(__file__).resolve().parents[1]
for folder in ['supplied','iot','revised_ddos','iot_exclusion_only','iot_feature_control','revised_iot']:
 os.environ['EVOX_RUN_DIR']=str(root/'results'/folder)
 app=AppTest.from_file(str(root/'app/streamlit_app.py'),default_timeout=60).run()
 assert not app.exception
 for scenario in app.sidebar.selectbox[0].options:
  app.sidebar.selectbox[0].set_value(scenario).run()
  for page in app.sidebar.radio[0].options:
   app.sidebar.radio[0].set_value(page).run()
   assert not app.exception,(folder,scenario,page)
 print('PASS',folder,'24 page/scenario combinations',flush=True)
os.environ.pop('EVOX_RUN_DIR',None)
app=AppTest.from_file(str(root/'app/streamlit_app.py'),default_timeout=60).run()
for dataset in app.sidebar.selectbox[0].options:
 app.sidebar.selectbox[0].set_value(dataset).run()
 assert not app.exception,dataset
print('PASS 144 page/scenario combinations and six run selectors',flush=True)
