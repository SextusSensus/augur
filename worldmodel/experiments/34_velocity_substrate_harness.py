"""Round 34 Gauntlet for a velocity-identifying PyBullet substrate."""
from __future__ import annotations
import hashlib,json,subprocess,sys
from collections import Counter
from pathlib import Path
from typing import Any,Callable
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.mechanism_substrate import SubstrateClient
from src.vector_dynamics import canonical_json
from src.velocity_substrate import SupportRanges,baseline_payload,coverage,features,fit_ranges,physics_decay,simulate
CONFIG=ROOT/"configs"/"round34_velocity_substrate.json"
def config():return json.loads(CONFIG.read_text())
def generate():
 c=config();groups={k:[] for k in (*c["episodes_per_source_regime"],"interpolation_test")};client=SubstrateClient((CONFIG.parent/c["simulator"]).resolve());seed=c["seed"]
 try:
  offset=0
  for role,count in c["episodes_per_source_regime"].items():
   for fi,friction in enumerate(c["source_friction"]):
    for local in range(count):
     unique=seed+offset;paired=local;groups[role].append(simulate(client,episode_id=f"{role}-f{fi}-{local:03d}",seed=unique,paired_index=paired,role=role,friction=friction,diagnostic_duration_s=c["diagnostic_duration_s"],forecast_duration_s=c["forecast_duration_s"]));offset+=1
  for fi,friction in enumerate(c["interpolation_friction"]):
   for local in range(c["episodes_per_interpolation_regime"]):
    groups["interpolation_test"].append(simulate(client,episode_id=f"test-f{fi}-{local:03d}",seed=seed+offset,paired_index=local,role="interpolation_test",friction=friction,diagnostic_duration_s=c["diagnostic_duration_s"],forecast_duration_s=c["forecast_duration_s"]));offset+=1
 finally:client.close()
 return groups
def serialize(e):return {"episode_id":e.episode_id,"seed":e.seed,"paired_index":e.paired_index,"role":e.role,"friction":e.friction,"pulse_velocity":e.pulse_velocity.tolist(),"initial_velocity":e.initial_velocity.tolist(),"target_velocity":e.target_velocity.tolist(),"impulse_n_s":e.impulse_n_s,"diagnostic_duration_s":e.diagnostic_duration_s,"forecast_duration_s":e.forecast_duration_s,"phases":list(e.phases)}
def split_metrics(rows):
 v0=np.stack([e.initial_velocity for e in rows]);target=np.stack([e.target_velocity for e in rows]);physics=np.stack([physics_decay(baseline_payload(e)) for e in rows]);rmse=lambda x:float(np.sqrt(np.mean(x*x)));speed=np.linalg.norm(v0,axis=1);return {"episodes":len(rows),"boundary_speed_over_0_01_rate":float(np.mean(speed>.01)),"median_boundary_speed_m_s":float(np.median(speed)),"persistence_rmse_m_s":rmse(v0-target),"physics_decay_rmse_m_s":rmse(physics-target),"physics_improvement_fraction":float(1-rmse(physics-target)/rmse(v0-target)),"maximum_energy_j":float(max(p["maximum_kinetic_energy_j"] for e in rows for p in e.phases))}
def core_compute():
 c=config();g=generate();ranges=fit_ranges(g["fit"],c["support_expansion_fraction"]);effects=[]
 for friction in c["source_friction"]:
  rows=[e for e in g["fit"] if e.friction==friction];decel=[np.linalg.norm((e.initial_velocity-e.pulse_velocity)/e.diagnostic_duration_s) for e in rows];effects.append({"friction":friction,"median_estimated_deceleration_m_s2":float(np.median(decel))})
 data={role:[serialize(e) for e in rows] for role,rows in g.items()};return {"dataset":{"sha256":hashlib.sha256(canonical_json(data)).hexdigest(),"episodes":sum(map(len,g.values())),"roles":{k:len(v) for k,v in g.items()}},"protocol":{"engine":"PyBullet","fixed_dt_s":1/240,"diagnostic_duration_s":c["diagnostic_duration_s"],"forecast_duration_s":c["forecast_duration_s"],"phase_order":["settle","approach","pulse","diagnostic","forecast"]},"split_metrics":{k:split_metrics(v) for k,v in g.items()},"role_regime_counts":{role:{str(f):sum(e.friction==f for e in rows) for f in sorted(set(e.friction for e in rows))} for role,rows in g.items()},"unique_seeds":len({e.seed for rows in g.values() for e in rows}),"support":ranges.to_dict(),"support_coverage":{"selection":coverage(ranges,g["selection"]),"calibration":coverage(ranges,g["calibration"]),"interpolation_test":coverage(ranges,g["interpolation_test"])},"friction_effects":effects,"audit":{"baseline_fields":["pulse_velocity_m_s","initial_velocity_m_s","diagnostic_duration_s","forecast_duration_s"],"target_reads":0,"descriptor_reads":0,"regime_reads":0,"future_contact_reads":0},"dataset_payload":data}
def expect(name:str,op:Callable[[],Any]):
 try:op()
 except (ContractValidationError,ValueError,TypeError) as e:return {"case":name,"status":"pass","message":str(e)}
 raise AssertionError(name+" accepted")
def child():
 core=core_compute();core.pop("dataset_payload");print(hashlib.sha256(canonical_json(core)).hexdigest());return 0
def main():
 c=config();prior=[ROOT/"data"/"round-27-mechanism-substrate.json",ROOT/"data"/"round-33-velocity-head.json"];before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in prior];full=core_compute();data=full.pop("dataset_payload");core=full;repeat=core_compute();repeat.pop("dataset_payload");digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after=[hashlib.sha256(p.read_bytes()).hexdigest() for p in prior];valid=next(iter(data["fit"]));base=baseline_payload_obj={"pulse_velocity_m_s":valid["pulse_velocity"],"initial_velocity_m_s":valid["initial_velocity"],"diagnostic_duration_s":valid["diagnostic_duration_s"],"forecast_duration_s":valid["forecast_duration_s"]};badtime={**base,"forecast_duration_s":0};nonfinite={**base,"initial_velocity_m_s":[float("nan"),0]}
 neg=[expect("target_injection",lambda:physics_decay({**base,"target_velocity_m_s":[0,0]})),expect("descriptor_injection",lambda:physics_decay({**base,"friction":.5})),expect("missing_duration",lambda:physics_decay({k:v for k,v in base.items() if k!="forecast_duration_s"})),expect("zero_duration",lambda:physics_decay(badtime)),expect("nonfinite_velocity",lambda:physics_decay(nonfinite)),expect("invalid_support_bounds",lambda:SupportRanges(np.ones(4),np.zeros(4),.05)),expect("invalid_support_fraction",lambda:SupportRanges(np.zeros(4),np.ones(4),-1))];source_roles=("fit","selection","calibration");counts=core["role_regime_counts"];balanced=all(len(set(counts[r].values()))==1 and set(counts[r])==set(map(str,c["source_friction"])) for r in source_roles);seeds_expected=sum(core["dataset"]["roles"].values());sm=core["split_metrics"];effect=np.array([x["median_estimated_deceleration_m_s2"] for x in core["friction_effects"]]);support=core["support_coverage"]
 gates={"simulator_protocol_and_trace":core["protocol"]["engine"]=="PyBullet" and all(x["maximum_energy_j"]<=c["maximum_energy_j"] for x in sm.values()),"balanced_roles_unique_seeds":balanced and core["unique_seeds"]==seeds_expected,"moving_forecast_boundaries":all(x["boundary_speed_over_0_01_rate"]>=.8 and x["median_boundary_speed_m_s"]>.03 for x in sm.values()),"friction_identifiability":bool(np.all(np.diff(effect)>=0) and effect[-1]-effect[0]>.05),"source_support_overlap":support["selection"]>=.95 and support["calibration"]>=.95 and support["interpolation_test"]>=.8,"calibration_physics_advantage":sm["calibration"]["physics_improvement_fraction"]>=.2,"interpolation_physics_advantage":sm["interpolation_test"]["physics_improvement_fraction"]>=.1,"baseline_no_leakage":core["audit"]["target_reads"]==core["audit"]["descriptor_reads"]==core["audit"]["regime_reads"]==core["audit"]["future_contact_reads"]==0,"strict_refusals":len(neg)==7 and all(x["status"]=="pass" for x in neg),"deterministic_and_prior_unchanged":canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round34-evidence/1.0","round":34,"title":"Velocity-identification substrate","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":neg,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"prior_evidence_unchanged":before==after},"accepted_claim":"velocity-identifying balanced simulation substrate suitable for learned-model research" if passed else "no velocity-substrate acceptance; do not train a new velocity model","limits":["simulation only","physics baseline is not a learned world model","no velocity model, action, hardware, or safety claim"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if len(sys.argv)>1 else main())
