"""Derive causal abstraction inputs from complete structured trajectories."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Mapping
from .causal_abstraction_calibration import DATA_SCHEMA,validate_data
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
RAW_SCHEMA="worldmodel-structured-causal-trajectories/1.0";REPORT_SCHEMA="worldmodel-trajectory-causal-derivation/1.0"
def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _vec(x):return isinstance(x,list) and len(x)==2 and all(_finite(v) for v in x)
def validate(raw,split):
 if not isinstance(raw,Mapping) or set(raw)!={"schema_version","split","units","derivation","risk_weight","true_hazard_threshold","tasks"} or raw["schema_version"]!=RAW_SCHEMA or raw["split"]!=split or raw["units"]!={"position":"m","velocity":"m/s","time":"s"}:raise ContractValidationError("raw trajectory contract differs")
 d=raw["derivation"]
 if not isinstance(d,Mapping) or set(d)!={"position_scale_m","velocity_scale_m_s","discount"} or not all(_finite(d[k]) and d[k]>0 for k in d) or d["discount"]>1:raise ContractValidationError("derivation scales invalid")
 if not _finite(raw["risk_weight"]) or raw["risk_weight"]<=0 or not _finite(raw["true_hazard_threshold"]) or raw["true_hazard_threshold"]<=0 or not isinstance(raw["tasks"],list) or not raw["tasks"]:raise ContractValidationError("raw task set invalid")
 tids=set()
 for task in raw["tasks"]:
  if not isinstance(task,Mapping) or set(task)!={"task_id","goal_position_m","reference_branch_by_action","branches"} or task["task_id"] in tids or not _vec(task["goal_position_m"]) or not isinstance(task["reference_branch_by_action"],Mapping) or not isinstance(task["branches"],list):raise ContractValidationError("raw task invalid")
  tids.add(task["task_id"]);ids=set();actions={};depth=None
  for b in task["branches"]:
   if not isinstance(b,Mapping) or set(b)!={"branch_id","action_id","probability","impact_cost","irreversible","rollout"} or b["branch_id"] in ids or not isinstance(b["branch_id"],str) or not isinstance(b["action_id"],str) or not _finite(b["probability"]) or b["probability"]<=0 or not _finite(b["impact_cost"]) or b["impact_cost"]<0 or not isinstance(b["irreversible"],bool) or not isinstance(b["rollout"],list) or not b["rollout"]:raise ContractValidationError("raw branch invalid")
   ids.add(b["branch_id"]);actions.setdefault(b["action_id"],0);actions[b["action_id"]]+=b["probability"]
   if depth is None:depth=len(b["rollout"])
   if len(b["rollout"])!=depth:raise ContractValidationError("trajectory depths differ")
   for k,s in enumerate(b["rollout"],1):
    if not isinstance(s,Mapping) or set(s)!={"depth","position_m","velocity_m_s","constraint_probability"} or s["depth"]!=k or not _vec(s["position_m"]) or not _vec(s["velocity_m_s"]) or not _finite(s["constraint_probability"]) or not 0<=s["constraint_probability"]<=1:raise ContractValidationError("trajectory step invalid")
  if any(abs(v-1)>1e-12 for v in actions.values()) or set(task["reference_branch_by_action"])!=set(actions) or any(x not in ids for x in task["reference_branch_by_action"].values()):raise ContractValidationError("action distribution or references invalid")
 return json.loads(json.dumps(raw))
def derive(raw,split):
 raw=validate(raw,split);d=raw["derivation"];tasks=[]
 for task in raw["tasks"]:
  lookup={b["branch_id"]:b for b in task["branches"]};branches=[]
  for b in task["branches"]:
   ref=lookup[task["reference_branch_by_action"][b["action_id"]]];weights=[d["discount"]**i for i in range(len(b["rollout"]))]
   terms=[math.dist(s["position_m"],r["position_m"])/d["position_scale_m"]+math.dist(s["velocity_m_s"],r["velocity_m_s"])/d["velocity_scale_m_s"] for s,r in zip(b["rollout"],ref["rollout"])]
   terminal=b["rollout"][-1];branches.append({"branch_id":b["branch_id"],"action_id":b["action_id"],"probability":b["probability"],"terminal_position_m":terminal["position_m"],"terminal_velocity_m_s":terminal["velocity_m_s"],"causal_persistence":sum(w*x for w,x in zip(weights,terms))/sum(weights),"risk":max(x["constraint_probability"]*b["impact_cost"] for x in b["rollout"]),"irreversible":b["irreversible"]})
  tasks.append({"task_id":task["task_id"],"goal_position_m":task["goal_position_m"],"branches":branches})
 result={"schema_version":DATA_SCHEMA,"split":split,"risk_weight":raw["risk_weight"],"true_hazard_threshold":raw["true_hazard_threshold"],"tasks":tasks};return validate_data(result,split)
def materialize(input_path:Path,output_path:Path,report_path:Path,split):
 if output_path.exists() or report_path.exists():raise ContractValidationError("derivation output exists; overwrite disabled")
 raw_bytes=input_path.read_bytes();result=derive(json.loads(raw_bytes),split);output_path.write_bytes(canonical(result));report={"schema_version":REPORT_SCHEMA,"split":split,"raw_sha256":hashlib.sha256(raw_bytes).hexdigest(),"derived_sha256":hashlib.sha256(output_path.read_bytes()).hexdigest(),"tasks":len(result["tasks"]),"branches":sum(len(t["branches"]) for t in result["tasks"]),"authority":{"derived_without_training":True,"other_split_read":False,"simulation_eligible":False,"hardware_approved":False}};report["report_id"]=hashlib.sha256(canonical(report)).hexdigest()[:16];report_path.write_bytes(canonical(report));return report
__all__=["RAW_SCHEMA","derive","materialize","validate"]
