"""Calibration-only threshold inference for observable physical regimes."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .contracts import ContractValidationError
from .regime_conditional_covariance import REGIMES
from .sealed_evaluation import canonical
SCHEMA="worldmodel-observable-regime-classifier/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _features(x):
 if not isinstance(x,Mapping) or set(x)!={"contact_probability","object_speed_m_s","workspace_margin_m","uncertainty"} or not all(_finite(x[k]) for k in ("contact_probability","object_speed_m_s","workspace_margin_m")) or not 0<=x["contact_probability"]<=1 or x["object_speed_m_s"]<0 or x["workspace_margin_m"]<0 or not isinstance(x["uncertainty"],Mapping) or set(x["uncertainty"])!={"contact_probability","speed_m_s","margin_m"} or not all(_finite(v) and v>=0 for v in x["uncertainty"].values()):raise ContractValidationError("observable regime features invalid")
 return x
def _raw(f,t):
 if f["workspace_margin_m"]<=t["boundary_margin_m"]:return "near_boundary"
 if f["contact_probability"]>=t["contact_probability"]:return "contact"
 if f["object_speed_m_s"]>=t["high_speed_m_s"]:return "high_speed"
 if f["object_speed_m_s"]<=t["low_speed_m_s"]:return "low_speed"
 return "non_contact"
def fit(records):
 if not isinstance(records,list) or len(records)<50:raise ContractValidationError("regime calibration records insufficient")
 parsed=[]
 for r in records:
  if not isinstance(r,Mapping) or set(r)!={"features","regime"} or r["regime"] not in REGIMES:raise ContractValidationError("regime calibration record invalid")
  parsed.append((_features(r["features"]),r["regime"]))
 candidates=[]
 for c in (.4,.5,.6):
  for lo in (.1,.2,.3):
   for hi in (.6,.8,1.0):
    if lo>=hi:continue
    for b in (.05,.1,.15):
     t={"contact_probability":c,"low_speed_m_s":lo,"high_speed_m_s":hi,"boundary_margin_m":b};acc=sum(_raw(f,t)==y for f,y in parsed)/len(parsed);candidates.append((acc,-b,-c,-lo,-hi,t))
 _,_,_,_,_,thresholds=max(candidates);model={"schema_version":SCHEMA,"features":["contact_probability","object_speed_m_s","workspace_margin_m"],"thresholds":thresholds,"precedence":["near_boundary","contact","high_speed","low_speed","non_contact"],"calibration_records":len(records),"calibration_accuracy":sum(_raw(f,thresholds)==y for f,y in parsed)/len(parsed),"forbidden_inference_inputs":["prediction_residual","future_state","outcome_error","heldout_regime_label"],"authority":{"analytical_observables_only":True,"physical_regime_validated":False,"hardware_approved":False}};model["classifier_id"]=_id(model,"classifier_id");return model
def validate(m):
 if not isinstance(m,Mapping) or m.get("schema_version")!=SCHEMA or m.get("classifier_id")!=_id(m,"classifier_id"):raise ContractValidationError("observable classifier identity differs")
 return json.loads(json.dumps(m))
def infer(model,features):
 m=validate(model);f=_features(features);t=m["thresholds"];u=f["uncertainty"]
 crossings=(abs(f["contact_probability"]-t["contact_probability"])<=u["contact_probability"] or abs(f["object_speed_m_s"]-t["low_speed_m_s"])<=u["speed_m_s"] or abs(f["object_speed_m_s"]-t["high_speed_m_s"])<=u["speed_m_s"] or abs(f["workspace_margin_m"]-t["boundary_margin_m"])<=u["margin_m"])
 return {"disposition":"abstain_ambiguous_regime","regime":None} if crossings else {"disposition":"dispatch","regime":_raw(f,t)}
__all__=["fit","infer","validate"]
