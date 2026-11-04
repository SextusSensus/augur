"""Finite-sample label-free regime-score shift monitoring."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .contracts import ContractValidationError
from .regime_conditional_covariance import REGIMES
from .sealed_evaluation import canonical
SCHEMA="worldmodel-label-free-shift-reference/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _scores(records):
 if not isinstance(records,list) or len(records)<200:raise ContractValidationError("score window needs at least 200 records")
 out={r:[] for r in REGIMES}
 for x in records:
  s=x.get("scores") if isinstance(x,Mapping) else None
  if not isinstance(s,Mapping) or set(s)!=set(REGIMES) or any(not isinstance(s[r],(int,float)) or isinstance(s[r],bool) or not math.isfinite(s[r]) or not 0<=s[r]<=1 for r in REGIMES):raise ContractValidationError("label-free score record invalid")
  for r in REGIMES:out[r].append(float(s[r]))
 return out
def fit_reference(records):
 scores=_scores(records);profile={"schema_version":SCHEMA,"regimes":{r:sorted(scores[r]) for r in REGIMES},"familywise_alpha":.05,"per_regime_alpha":.01,"minimum_window":200,"authority":{"label_free_only":True,"concept_shift_detectable":False,"hardware_approved":False}};profile["reference_id"]=_id(profile,"reference_id");return profile
def validate(p):
 if not isinstance(p,Mapping) or p.get("schema_version")!=SCHEMA or p.get("reference_id")!=_id(p,"reference_id") or set(p.get("regimes",{}))!=set(REGIMES) or p.get("per_regime_alpha")!=.01:raise ContractValidationError("shift reference invalid")
 return json.loads(json.dumps(p))
def _ks(a,b):
 values=sorted(set(a+b));i=j=0;d=0
 for v in values:
  while i<len(a) and a[i]<=v:i+=1
  while j<len(b) and b[j]<=v:j+=1
  d=max(d,abs(i/len(a)-j/len(b)))
 return d
def monitor(profile,records):
 p=validate(profile);scores=_scores(records);rows={};shifted=[]
 for r in REGIMES:
  a=p["regimes"][r];b=sorted(scores[r]);d=_ks(a,b);threshold=math.sqrt(-.5*math.log(p["per_regime_alpha"]/2))*math.sqrt((len(a)+len(b))/(len(a)*len(b)));flag=d>threshold;rows[r]={"ks_statistic":d,"threshold":threshold,"shift_detected":flag};shifted.extend([r] if flag else [])
 return {"reference_id":p["reference_id"],"regimes":rows,"shifted_regimes":shifted,"disposition":"abstain_label_free_shift" if shifted else "report_no_detected_score_shift","limitation":"unchanged score distributions can conceal concept shift"}
__all__=["fit_reference","monitor","validate"]
