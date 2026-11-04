"""Continuous isotonic multi-label calibration with fail-closed shift audit."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .contracts import ContractValidationError
from .multilabel_regime_calibration import _records
from .regime_conditional_covariance import REGIMES
from .sealed_evaluation import canonical
SCHEMA="worldmodel-continuous-multilabel-calibrator/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def fit(records):
 rs=_records(records);models={};thresholds={}
 for r in REGIMES:
  grouped={}
  for x in rs:
   p=x["scores"][r];a=grouped.setdefault(p,[0,0]);a[0]+=x["labels"][r];a[1]+=1
  blocks=[{"lo":p,"hi":p,"positives":v[0],"count":v[1],"probability":v[0]/v[1]} for p,v in sorted(grouped.items())]
  i=0
  while i<len(blocks)-1:
   if blocks[i]["probability"]<=blocks[i+1]["probability"]+1e-15:i+=1;continue
   a,b=blocks[i],blocks[i+1];merged={"lo":a["lo"],"hi":b["hi"],"positives":a["positives"]+b["positives"],"count":a["count"]+b["count"]};merged["probability"]=merged["positives"]/merged["count"];blocks[i:i+2]=[merged];i=max(0,i-1)
  pos=[_predict_blocks(blocks,x["scores"][r]) for x in rs if x["labels"][r]]
  if not pos:raise ContractValidationError("continuous calibrator needs positives")
  models[r]=blocks;thresholds[r]=min(pos)
 model={"schema_version":SCHEMA,"method":"per-regime pooled-adjacent-violators isotonic calibration","regimes":models,"safety_thresholds":thresholds,"calibration_records":len(rs),"maximum_reportable_ece":.05,"authority":{"analytical_labels_only":True,"physical_probability_calibration":False,"hardware_approved":False}};model["calibrator_id"]=_id(model,"calibrator_id");return model
def _predict_blocks(blocks,p):
 for b in blocks:
  if b["lo"]<=p<=b["hi"]:return b["probability"]
 return min(blocks,key=lambda b:abs(p-(b["lo"]+b["hi"])/2))["probability"]
def validate(m):
 if not isinstance(m,Mapping) or m.get("schema_version")!=SCHEMA or m.get("calibrator_id")!=_id(m,"calibrator_id") or set(m.get("regimes",{}))!=set(REGIMES):raise ContractValidationError("continuous calibrator invalid")
 if any(any(b["probability"]>blocks[i+1]["probability"]+1e-15 for i,b in enumerate(blocks[:-1])) for blocks in m["regimes"].values()):raise ContractValidationError("isotonic order violated")
 return json.loads(json.dumps(m))
def predict(model,scores):
 m=validate(model)
 if not isinstance(scores,Mapping) or set(scores)!=set(REGIMES) or any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in scores.values()):raise ContractValidationError("continuous scores invalid")
 return {r:_predict_blocks(m["regimes"][r],scores[r]) for r in REGIMES}
def audit(model,records):
 m=validate(model);rs=_records(records);per={};joint=0
 for r in REGIMES:
  pairs=[(_predict_blocks(m["regimes"][r],x["scores"][r]),1 if x["labels"][r] else 0) for x in rs];brier=sum((p-y)**2 for p,y in pairs)/len(pairs);ece=0
  for b in range(10):
   z=[(p,y) for p,y in pairs if min(9,int(p*10))==b]
   if z:ece+=len(z)/len(pairs)*abs(sum(p for p,_ in z)/len(z)-sum(y for _,y in z)/len(z))
  per[r]={"brier":brier,"ece":ece,"reportable":ece<=m["maximum_reportable_ece"]}
 for x in rs:
  cp={r:_predict_blocks(m["regimes"][r],x["scores"][r]) for r in REGIMES};joint+=all(not x["labels"][r] or cp[r]>=m["safety_thresholds"][r] for r in REGIMES)
 ok=all(x["reportable"] for x in per.values());return {"regimes":per,"maximum_ece":max(x["ece"] for x in per.values()),"joint_label_retention":joint/len(rs),"disposition":"report" if ok else "abstain_calibration_shift","records":len(rs)}
__all__=["audit","fit","predict","validate"]
