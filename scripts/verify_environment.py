"""Report installed package compatibility without connecting to any service."""
import importlib.metadata as m
import json
import platform
import sys

packages=["numpy","pandas","scipy","scikit-learn","xgboost","shap","streamlit","pytest"]
result={"python":sys.version,"platform":platform.platform(),"packages":{}}
for package in packages:
    try:
        result["packages"][package]=m.version(package)
    except m.PackageNotFoundError:
        result["packages"][package]="NOT INSTALLED"
print(json.dumps(result,indent=2))

