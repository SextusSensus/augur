"""Calibration-only histogram calibration for overlapping regime scores."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .contracts import ContractValidationError
from .regime_conditional_covariance import REGIMES
from .sealed_evaluation import canonical
SCHEMA="worldmodel-multilabel-regime-calibrator/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _records(records):
 if not isinstance(records,list) or not records:raise ContractValidationError("multi-label records empty")
 for r in records:
  if not isinstance(r,Mapping) or set(r)!={"record_id","scores","labels"} or set(r["scores"])!=set(REGIMES) or set(r["labels"])!=set(REGIMES) or any(not isinstance(r["scores"][x],(int,float)) or isinstance(r["scores"][x],bool) or not math.isfinite(r["scores"][x]) or not 0<=r["scores"][x]<=1 for x in REGIMES) or any(not isinstance(r["labels"][x],bool) for x in REGIMES):raise ContractValidationError("multi-label record invalid")
 return records
def _bin(p):return min(4,int(p*5))
def fit(records):
 rs=_records(records);tables={};thresholds={}
 for regime in REGIMES:
  bins=[]
  for b in range(5):
   xs=[r for r in rs if _bin(r["scores"][regime])==b];pos=sum(r["labels"][regime] for r in xs);bins.append({"bin":b,"count":len(xs),"positives":pos,"probability":(pos+1)/(len(xs)+2)})
  positives=[bins[_bin(r["scores"][regime])]["probability"] for r in rs if r["labels"][regime]]
  if not positives or any(x["count"]==0 for x in bins):raise ContractValidationError("every regime/bin needs support and positives")
  tables[regime]=bins;thresholds[regime]=min(positives)
 model={"schema_version":SCHEMA,"method":"five-bin Laplace-smoothed calibration","regimes":tables,"safety_thresholds":thresholds,"calibration_records":len(rs),"authority":{"analytical_labels_only":True,"physical_probability_calibration":False,"hardware_approved":False}};model["calibrator_id"]=_id(model,"calibrator_id");return model
def validate(model):
 if not isinstance(model,Mapping) or model.get("schema_version")!=SCHEMA or model.get("calibrator_id")!=_id(model,"calibrator_id") or set(model.get("regimes",{}))!=set(REGIMES):raise ContractValidationError("multi-label calibrator invalid")
 return json.loads(json.dumps(model))
def calibrate(model,scores):
 m=validate(model)
 if not isinstance(scores,Mapping) or set(scores)!=set(REGIMES):raise ContractValidationError("multi-label scores invalid")
 return {r:m["regimes"][r][_bin(scores[r])]["probability"] for r in REGIMES}
def evaluate(model,records):
 m=validate(model);rs=_records(records);raw=[];cal=[];joint=0;recall={r:[0,0] for r in REGIMES}
 for x in rs:
  cp=calibrate(m,x["scores"]);all_retained=True
  for r in REGIMES:
   y=1 if x["labels"][r] else 0;raw.append((x["scores"][r],y));cal.append((cp[r],y))
   if y:recall[r][1]+=1;kept=cp[r]>=m["safety_thresholds"][r];recall[r][0]+=kept;all_retained=all_retained and kept
  joint+=all_retained
 def metrics(pairs):
  brier=sum((p-y)**2 for p,y in pairs)/len(pairs);ece=0
  for b in range(5):
   z=[(p,y) for p,y in pairs if _bin(p)==b]
   if z:ece+=len(z)/len(pairs)*abs(sum(p for p,_ in z)/len(z)-sum(y for _,y in z)/len(z))
  return {"brier":brier,"ece":ece}
 return {"raw":metrics(raw),"calibrated":metrics(cal),"per_regime_recall":{r:recall[r][0]/recall[r][1] for r in REGIMES},"joint_label_retention":joint/len(rs),"records":len(rs)}
__all__=["calibrate","evaluate","fit","validate"]
