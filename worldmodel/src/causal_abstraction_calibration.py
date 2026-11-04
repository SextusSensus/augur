"""Leakage-safe calibration and held-out evaluation of branch compression."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
DATA_SCHEMA="worldmodel-causal-abstraction-task-set/1.0";POLICY_SCHEMA="worldmodel-calibrated-causal-abstraction-policy/1.0";REPORT_SCHEMA="worldmodel-heldout-causal-abstraction-evaluation/1.0"
def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _vec(x):return isinstance(x,list) and len(x)==2 and all(_finite(v) for v in x)
def _sha(data):return hashlib.sha256(data).hexdigest()
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def validate_data(d,required_split):
    if not isinstance(d,Mapping) or set(d)!={"schema_version","split","risk_weight","true_hazard_threshold","tasks"} or d["schema_version"]!=DATA_SCHEMA or d["split"]!=required_split or not _finite(d["risk_weight"]) or d["risk_weight"]<=0 or not _finite(d["true_hazard_threshold"]) or d["true_hazard_threshold"]<=0 or not isinstance(d["tasks"],list) or not d["tasks"]:raise ContractValidationError("task-set contract differs")
    tids=set()
    for task in d["tasks"]:
        if not isinstance(task,Mapping) or set(task)!={"task_id","goal_position_m","branches"} or task["task_id"] in tids or not _vec(task["goal_position_m"]) or not isinstance(task["branches"],list):raise ContractValidationError("task contract differs")
        tids.add(task["task_id"]);bids=set();sums={}
        for b in task["branches"]:
            fields={"branch_id","action_id","probability","terminal_position_m","terminal_velocity_m_s","causal_persistence","risk","irreversible"}
            if not isinstance(b,Mapping) or set(b)!=fields or b["branch_id"] in bids or not isinstance(b["branch_id"],str) or not isinstance(b["action_id"],str) or not b["action_id"] or not _finite(b["probability"]) or b["probability"]<=0 or not _vec(b["terminal_position_m"]) or not _vec(b["terminal_velocity_m_s"]) or not _finite(b["causal_persistence"]) or b["causal_persistence"]<0 or not _finite(b["risk"]) or b["risk"]<0 or not isinstance(b["irreversible"],bool):raise ContractValidationError("branch summary invalid")
            bids.add(b["branch_id"]);sums[b["action_id"]]=sums.get(b["action_id"],0)+b["probability"]
        if len(sums)<2 or any(abs(v-1)>1e-12 for v in sums.values()):raise ContractValidationError("each action distribution must sum to one")
    return json.loads(json.dumps(d))
def _bin(v,w):return int(math.copysign(math.floor(abs(v)/w+.5+1e-12),v))
def _evaluate_task(task,policy,risk_weight,true_hazard):
    groups={};full={}
    for b in task["branches"]:
        cost=math.dist(b["terminal_position_m"],task["goal_position_m"])+risk_weight*b["risk"]
        full[b["action_id"]]=full.get(b["action_id"],0)+b["probability"]*cost
        retained=b["risk"]>=policy["risk_retention_threshold"] or b["irreversible"]
        sig=(b["action_id"],_bin(b["terminal_position_m"][0],policy["position_resolution_m"]),_bin(b["terminal_position_m"][1],policy["position_resolution_m"]),_bin(b["terminal_velocity_m_s"][0],policy["velocity_resolution_m_s"]),_bin(b["terminal_velocity_m_s"][1],policy["velocity_resolution_m_s"]),_bin(b["causal_persistence"],policy["persistence_resolution"]),b["branch_id"] if retained else "merged")
        groups.setdefault(sig,[]).append(b)
    estimated={}
    for members in groups.values():
        representative=sorted(members,key=lambda x:x["branch_id"])[0];cost=math.dist(representative["terminal_position_m"],task["goal_position_m"])+risk_weight*representative["risk"];estimated[representative["action_id"]]=estimated.get(representative["action_id"],0)+sum(x["probability"] for x in members)*cost
    selected=min(estimated,key=lambda a:(estimated[a],a));oracle=min(full,key=lambda a:(full[a],a));hazard_misses=sum(1 for members in groups.values() if len(members)>1 and any(x["risk"]>=true_hazard or x["irreversible"] for x in members));return {"task_id":task["task_id"],"original_branches":len(task["branches"]),"compressed_branches":len(groups),"compression_fraction":1-len(groups)/len(task["branches"]),"oracle_action":oracle,"selected_action":selected,"regret":full[selected]-full[oracle],"hazard_misses":hazard_misses}
def _summary(data,policy):
    rows=[_evaluate_task(t,policy,data["risk_weight"],data["true_hazard_threshold"]) for t in data["tasks"]];return {"tasks":rows,"mean_compression_fraction":sum(x["compression_fraction"] for x in rows)/len(rows),"maximum_regret":max(x["regret"] for x in rows),"total_hazard_misses":sum(x["hazard_misses"] for x in rows),"action_agreement":sum(x["oracle_action"]==x["selected_action"] for x in rows)/len(rows)}
def calibrate(path:Path,output:Path):
    if output.exists():raise ContractValidationError("policy output exists; overwrite disabled")
    raw=path.read_bytes();data=validate_data(json.loads(raw),"calibration");candidates=[]
    for p in (.005,.01,.02,.04):
      for v in (.01,.02,.05):
       for c in (.25,.5,1.0):
        for r in (.05,.1,.2):
         policy={"position_resolution_m":p,"velocity_resolution_m_s":v,"persistence_resolution":c,"risk_retention_threshold":r};s=_summary(data,policy)
         if s["maximum_regret"]<=.01+1e-15 and s["total_hazard_misses"]==0:candidates.append((s["mean_compression_fraction"],p,v,c,r,policy,s))
    if not candidates:raise ContractValidationError("no threshold policy satisfies calibration constraints")
    _,_,_,_,_,chosen,summary=max(candidates,key=lambda x:(x[0],x[1],x[2],x[3],x[4]))
    result={"schema_version":POLICY_SCHEMA,"selection":"maximum calibration compression subject to max regret <= 0.01 and zero hazard misses","thresholds":chosen,"calibration_dataset_sha256":_sha(raw),"calibration_summary":summary,"authority":{"heldout_read_during_calibration":False,"analytical_tasks_only":True,"simulation_eligible":False,"hardware_approved":False}};result["policy_id"]=_id(result,"policy_id");output.write_bytes(canonical(result));return result
def validate_policy(p):
    if not isinstance(p,Mapping) or set(p)!={"schema_version","selection","thresholds","calibration_dataset_sha256","calibration_summary","authority","policy_id"} or p["schema_version"]!=POLICY_SCHEMA or p["policy_id"]!=_id(p,"policy_id") or p["authority"]!={"heldout_read_during_calibration":False,"analytical_tasks_only":True,"simulation_eligible":False,"hardware_approved":False}:raise ContractValidationError("policy contract or identity differs")
    return json.loads(json.dumps(p))
def evaluate(data_path:Path,policy_path:Path,output:Path):
    if output.exists():raise ContractValidationError("evaluation output exists; overwrite disabled")
    raw=data_path.read_bytes();data=validate_data(json.loads(raw),"heldout");policy=validate_policy(json.loads(policy_path.read_text()));summary=_summary(data,policy["thresholds"]);report={"schema_version":REPORT_SCHEMA,"policy_id":policy["policy_id"],"heldout_dataset_sha256":_sha(raw),"summary":summary,"acceptance":{"maximum_regret_le_0_01":summary["maximum_regret"]<=.01+1e-15,"zero_hazard_misses":summary["total_hazard_misses"]==0,"positive_compression":summary["mean_compression_fraction"]>0},"authority":{"heldout_used_for_selection":False,"analytical_tasks_only":True,"command_executed":False,"simulation_eligible":False,"hardware_approved":False}};report["report_id"]=_id(report,"report_id");output.write_bytes(canonical(report));return report
__all__=["DATA_SCHEMA","calibrate","evaluate","validate_data","validate_policy","_summary"]
