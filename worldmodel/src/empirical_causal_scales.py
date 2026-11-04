"""Calibration-only robust physical scales and same-action trajectory medoids."""
from __future__ import annotations
import hashlib,json,math,statistics
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
SCHEMA="worldmodel-repeated-structured-observations/1.0";EST="worldmodel-empirical-causal-scales/1.0"
def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _vec(x):return isinstance(x,list) and len(x)==2 and all(_finite(v) for v in x)
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def estimate(payload):
 if not isinstance(payload,Mapping) or set(payload)!={"schema_version","split","units","repeat_groups"} or payload["schema_version"]!=SCHEMA or payload["split"]!="calibration" or payload["units"]!={"position":"m","velocity":"m/s"} or not isinstance(payload["repeat_groups"],list) or not payload["repeat_groups"]:raise ContractValidationError("repeat-observation contract differs")
 pos=[];vel=[];groups=set()
 for g in payload["repeat_groups"]:
  if not isinstance(g,Mapping) or set(g)!={"group_id","observations"} or g["group_id"] in groups or not isinstance(g["observations"],list) or len(g["observations"])<3:raise ContractValidationError("repeat group invalid")
  groups.add(g["group_id"])
  if any(not isinstance(o,Mapping) or set(o)!={"position_m","velocity_m_s"} or not _vec(o["position_m"]) or not _vec(o["velocity_m_s"]) for o in g["observations"]):raise ContractValidationError("repeat observation invalid")
  mp=[statistics.median(o["position_m"][i] for o in g["observations"]) for i in range(2)];mv=[statistics.median(o["velocity_m_s"][i] for o in g["observations"]) for i in range(2)]
  pos.extend(math.dist(o["position_m"],mp) for o in g["observations"]);vel.extend(math.dist(o["velocity_m_s"],mv) for o in g["observations"])
 ps=3*1.4826*statistics.median(pos);vs=3*1.4826*statistics.median(vel)
 if not _finite(ps) or not _finite(vs) or ps<=0 or vs<=0:raise ContractValidationError("empirical scales are degenerate")
 result={"schema_version":EST,"method":"three-sigma radial MAD from calibration repeats","position_scale_m":ps,"velocity_scale_m_s":vs,"discount":.95,"repeat_groups":len(groups),"authority":{"heldout_reads":0,"analytical_repeats_only":True,"simulation_eligible":False,"hardware_approved":False}};result["estimator_id"]=_id(result,"estimator_id");return result
def validate_estimator(e):
 if not isinstance(e,Mapping) or e.get("schema_version")!=EST or e.get("estimator_id")!=_id(e,"estimator_id") or e.get("authority")!={"heldout_reads":0,"analytical_repeats_only":True,"simulation_eligible":False,"hardware_approved":False}:raise ContractValidationError("estimator identity or authority differs")
 return json.loads(json.dumps(e))
def apply(raw,estimator):
 e=validate_estimator(estimator);out=json.loads(json.dumps(raw));out["derivation"]={"position_scale_m":e["position_scale_m"],"velocity_scale_m_s":e["velocity_scale_m_s"],"discount":e["discount"]}
 for task in out["tasks"]:
  actions=sorted({b["action_id"] for b in task["branches"]});refs={}
  for action in actions:
   bs=[b for b in task["branches"] if b["action_id"]==action]
   def score(b):return sum(sum(math.dist(x["position_m"],y["position_m"])/e["position_scale_m"]+math.dist(x["velocity_m_s"],y["velocity_m_s"])/e["velocity_scale_m_s"] for x,y in zip(b["rollout"],o["rollout"])) for o in bs)
   refs[action]=min(bs,key=lambda b:(score(b),b["branch_id"]))["branch_id"]
  task["reference_branch_by_action"]=refs
 return out
__all__=["SCHEMA","apply","estimate","validate_estimator"]
