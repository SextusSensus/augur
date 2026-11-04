"""Dimensioned multi-horizon branch abstraction with explicit physics checks."""
from __future__ import annotations
import hashlib,json,math
from collections import defaultdict
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical

INPUT_SCHEMA="worldmodel-multi-horizon-branch-set/1.0"
REPORT_SCHEMA="worldmodel-multi-horizon-causal-abstraction/1.0"
def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _vec(v):return isinstance(v,list) and len(v)==2 and all(_finite(x) for x in v)
def _exact(v,keys,label):
    if not isinstance(v,Mapping) or set(v)!=set(keys):raise ContractValidationError(f"{label} fields differ")
def _identity(value,key):return hashlib.sha256(canonical({k:v for k,v in value.items() if k!=key})).hexdigest()[:16]
def _bin(value,width):return int(math.copysign(math.floor(abs(value)/width+.5+1e-12),value))
def validate(payload):
    _exact(payload,{"schema_version","units","initial_state","goal","temporal","thresholds","branches","branch_set_id"},"branch set")
    if payload["schema_version"]!=INPUT_SCHEMA or payload["branch_set_id"]!=_identity(payload,"branch_set_id"):raise ContractValidationError("branch-set identity differs")
    if payload["units"]!={"mass":"kg","position":"m","velocity":"m/s","time":"s","impulse":"N*s"}:raise ContractValidationError("dimensional contract differs")
    initial=payload["initial_state"];_exact(initial,{"mass_kg","position_m","velocity_m_s"},"initial state")
    if not _finite(initial["mass_kg"]) or initial["mass_kg"]<=0 or not _vec(initial["position_m"]) or not _vec(initial["velocity_m_s"]):raise ContractValidationError("initial state invalid")
    goal=payload["goal"];_exact(goal,{"target_position_m"},"goal")
    temporal=payload["temporal"];_exact(temporal,{"dt_s","depth","horizons"},"temporal contract")
    if not _vec(goal["target_position_m"]) or not _finite(temporal["dt_s"]) or temporal["dt_s"]<=0 or not isinstance(temporal["depth"],int) or temporal["depth"]<2 or not isinstance(temporal["horizons"],list) or not temporal["horizons"] or sorted(set(temporal["horizons"]))!=temporal["horizons"] or temporal["horizons"][-1]>temporal["depth"]:raise ContractValidationError("goal or temporal contract invalid")
    thresholds=payload["thresholds"];names={"position_resolution_m","velocity_resolution_m_s","goal_resolution_m","persistence_resolution","risk_retention_threshold","physics_momentum_tolerance_n_s","physics_position_tolerance_m","discount"};_exact(thresholds,names,"thresholds")
    if not all(_finite(thresholds[k]) and thresholds[k]>0 for k in names-{"discount"}) or not _finite(thresholds["discount"]) or not 0<thresholds["discount"]<=1:raise ContractValidationError("thresholds invalid")
    branches=payload["branches"]
    if not isinstance(branches,list) or len(branches)<2:raise ContractValidationError("at least two branches required")
    ids=set();mass=initial["mass_kg"];dt=temporal["dt_s"]
    for branch in branches:
        _exact(branch,{"branch_id","probability","impact_cost","irreversible","rollout"},"branch")
        if not isinstance(branch["branch_id"],str) or not branch["branch_id"] or branch["branch_id"] in ids or not _finite(branch["probability"]) or not 0<=branch["probability"]<=1 or not _finite(branch["impact_cost"]) or branch["impact_cost"]<0 or not isinstance(branch["irreversible"],bool) or not isinstance(branch["rollout"],list) or len(branch["rollout"])!=temporal["depth"]:raise ContractValidationError("branch contract invalid")
        ids.add(branch["branch_id"]);position=list(initial["position_m"]);velocity=list(initial["velocity_m_s"])
        for depth,step in enumerate(branch["rollout"],1):
            _exact(step,{"depth","position_m","velocity_m_s","net_impulse_n_s","constraint_probability"},"branch step")
            if step["depth"]!=depth or not _vec(step["position_m"]) or not _vec(step["velocity_m_s"]) or not _vec(step["net_impulse_n_s"]) or not _finite(step["constraint_probability"]) or not 0<=step["constraint_probability"]<=1:raise ContractValidationError("branch step invalid")
            momentum=math.dist([mass*(step["velocity_m_s"][i]-velocity[i]) for i in range(2)],step["net_impulse_n_s"])
            expected=[position[i]+.5*(velocity[i]+step["velocity_m_s"][i])*dt for i in range(2)];position_error=math.dist(expected,step["position_m"])
            if momentum>thresholds["physics_momentum_tolerance_n_s"]+1e-15 or position_error>thresholds["physics_position_tolerance_m"]+1e-15:raise ContractValidationError("branch violates momentum or position integration")
            position=list(step["position_m"]);velocity=list(step["velocity_m_s"])
    if abs(sum(x["probability"] for x in branches)-1)>1e-12:raise ContractValidationError("branch probabilities must sum to one")
    return json.loads(json.dumps(payload))
def _features(payload,branch):
    initial=payload["initial_state"];goal=payload["goal"]["target_position_m"];t=payload["thresholds"];horizons=payload["temporal"]["horizons"];dt=payload["temporal"]["dt_s"];gamma=t["discount"]
    states=[]
    for h in horizons:
        s=branch["rollout"][h-1];free=[initial["position_m"][i]+initial["velocity_m_s"][i]*dt*h for i in range(2)]
        effect=[s["position_m"][i]-free[i] for i in range(2)]
        states.append((_bin(effect[0],t["position_resolution_m"]),_bin(effect[1],t["position_resolution_m"]),_bin(s["velocity_m_s"][0]-initial["velocity_m_s"][0],t["velocity_resolution_m_s"]),_bin(s["velocity_m_s"][1]-initial["velocity_m_s"][1],t["velocity_resolution_m_s"])))
    weights=[gamma**i for i in range(len(branch["rollout"]))];terms=[]
    for i,s in enumerate(branch["rollout"],1):
        free=[initial["position_m"][j]+initial["velocity_m_s"][j]*dt*i for j in range(2)]
        terms.append(math.dist(s["position_m"],free)/t["position_resolution_m"]+math.dist(s["velocity_m_s"],initial["velocity_m_s"])/t["velocity_resolution_m_s"])
    persistence=sum(w*x for w,x in zip(weights,terms))/sum(weights);terminal=branch["rollout"][-1];goal_cost=math.dist(terminal["position_m"],goal);risk=max(s["constraint_probability"]*branch["impact_cost"] for s in branch["rollout"])
    signature={"horizon_state_bins":[list(x) for x in states],"goal_cost_bin":_bin(goal_cost,t["goal_resolution_m"]),"persistence_bin":_bin(persistence,t["persistence_resolution"]),"risk_retained":risk>=t["risk_retention_threshold"],"irreversible":branch["irreversible"]}
    return signature,{"causal_persistence":persistence,"terminal_goal_cost_m":goal_cost,"maximum_expected_constraint_cost":risk}
def analyze(payload):
    payload=validate(payload);groups=defaultdict(list);summaries={}
    for branch in payload["branches"]:
        signature,metrics=_features(payload,branch);key=json.dumps(signature,sort_keys=True,separators=(",",":"));groups[key].append(branch["branch_id"]);summaries[branch["branch_id"]]={"signature":signature,"metrics":metrics}
    classes=[]
    for key,members in sorted(groups.items(),key=lambda x:sorted(x[1])):
        classes.append({"class_id":hashlib.sha256(key.encode()).hexdigest()[:12],"members":sorted(members),"signature":json.loads(key)})
    lookup={member:c["class_id"] for c in classes for member in c["members"]};relation=[[a,b,lookup[a]==lookup[b]] for a in sorted(lookup) for b in sorted(lookup)]
    report={"schema_version":REPORT_SCHEMA,"branch_set_id":payload["branch_set_id"],"abstraction":{"method":"equality-under-fixed-task-horizon-resolution-map","equivalence_classes":classes,"branch_summaries":summaries,"relation":relation},"proof_obligations":{"reflexive":all(lookup[x]==lookup[x] for x in lookup),"symmetric":all((lookup[a]==lookup[b])==(lookup[b]==lookup[a]) for a in lookup for b in lookup),"transitive":all(not(lookup[a]==lookup[b] and lookup[b]==lookup[c]) or lookup[a]==lookup[c] for a in lookup for b in lookup for c in lookup)},"authority":{"analytical_fixture_only":True,"thresholds_empirically_validated":False,"training_started":False,"command_executed":False,"simulation_eligible":False,"hardware_approved":False}};report["report_id"]=_identity(report,"report_id");return report
def run(input_path:Path,output_path:Path):
    if output_path.exists():raise ContractValidationError("report output exists; overwrite disabled")
    report=analyze(json.loads(input_path.read_text(encoding="utf-8")));output_path.write_bytes(canonical(report));return report
__all__=["INPUT_SCHEMA","REPORT_SCHEMA","analyze","run","validate"]
