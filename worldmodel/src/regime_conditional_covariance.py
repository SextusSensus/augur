"""Exact-regime covariance dispatch with support and coverage abstention."""
from __future__ import annotations
import hashlib,json
from collections import defaultdict
from typing import Mapping
from .contracts import ContractValidationError
from .covariance_persistence_uncertainty import bound,fit,validate_model
from .sealed_evaluation import canonical
REGIMES=["non_contact","contact","low_speed","high_speed","near_boundary"];SCHEMA="worldmodel-regime-conditional-covariance/1.0";REPORT="worldmodel-regime-conditional-coverage/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def fit_conditional(records):
 groups=defaultdict(list)
 if not isinstance(records,list):raise ContractValidationError("conditional residual records invalid")
 for r in records:
  if not isinstance(r,Mapping) or set(r)!={"regime","residual"} or r["regime"] not in REGIMES:raise ContractValidationError("conditional residual record invalid")
  groups[r["regime"]].append(r["residual"])
 if set(groups)!=set(REGIMES) or any(len(groups[x])<40 for x in REGIMES):raise ContractValidationError("every regime needs at least 40 residuals")
 result={"schema_version":SCHEMA,"regimes":{r:{"records":len(groups[r]),"model":fit(groups[r])} for r in REGIMES},"dispatch":"exact-regime-or-abstain","minimum_calibration_records":40,"authority":{"analytical_regimes_only":True,"physical_coverage_validated":False,"hardware_approved":False}};result["conditional_model_id"]=_id(result,"conditional_model_id");return result
def validate(m):
 if not isinstance(m,Mapping) or m.get("schema_version")!=SCHEMA or m.get("conditional_model_id")!=_id(m,"conditional_model_id") or set(m.get("regimes",{}))!=set(REGIMES):raise ContractValidationError("conditional covariance model invalid")
 for r in REGIMES:validate_model(m["regimes"][r]["model"])
 return json.loads(json.dumps(m))
def evaluate(model,cases):
 m=validate(model);groups=defaultdict(list);abstained=[]
 if not isinstance(cases,list):raise ContractValidationError("conditional cases invalid")
 for c in cases:
  if not isinstance(c,Mapping) or set(c)!={"case_id","regime","gradient","realized_error"}:raise ContractValidationError("conditional case invalid")
  if c["regime"] not in REGIMES:abstained.append({"case_id":c["case_id"],"reason":"unknown_regime"})
  else:groups[c["regime"]].append(c)
 rows={}
 for r in REGIMES:
  cs=groups[r]
  if len(cs)<20:rows[r]={"cases":len(cs),"reportable":False,"coverage":None,"disposition":"abstain_insufficient_support"};continue
  covered=sum(abs(c["realized_error"])<=bound(m["regimes"][r]["model"],c["gradient"]) for c in cs);coverage=covered/len(cs);rows[r]={"cases":len(cs),"reportable":coverage>=.9,"coverage":coverage,"disposition":"report" if coverage>=.9 else "abstain_undercoverage"}
 report={"schema_version":REPORT,"conditional_model_id":m["conditional_model_id"],"regimes":rows,"unknown_regime_abstentions":abstained,"all_regimes_reportable":all(rows[r]["reportable"] for r in REGIMES),"authority":{"conditional_coverage_analytical_only":True,"command_executed":False,"hardware_approved":False}};report["report_id"]=_id(report,"report_id");return report
__all__=["REGIMES","evaluate","fit_conditional","validate"]
