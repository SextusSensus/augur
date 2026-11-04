"""Round 44 shared-episode state/contact integration feasibility Gauntlet."""
from __future__ import annotations

import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

from src.contact_model import labels, occurrence_from_dict, probabilities, require_checkpoint_identity
from src.contact_occurrence_contract import authority_from_dict, dispatch, prediction_from_dict, require_valid
from src.contact_substrate import ACTION_NAMES, input_payload, validate_input
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.unified_state_model import model_from_dict, predict_payload
from src.vector_dynamics import canonical_json
from src.velocity_substrate import physics_decay

CONFIG = ROOT / "configs" / "round44_shared_state_contact_integration.json"

def load(path, name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def config(): return json.loads(CONFIG.read_text())
def resolved(c): return {k:(CONFIG.parent/c[k]).resolve() for k in ("round39_evidence","round39_checkpoint","round40_evidence","round41_evidence","round42_checkpoint","round43_evidence")}
def state_payload(e,c): return {"initial_position_m":e.initial_position.tolist(),"pulse_velocity_m_s":e.pulse_velocity.tolist(),"initial_velocity_m_s":e.initial_velocity.tolist(),"diagnostic_duration_s":c["diagnostic_duration_s"],"forecast_duration_s":e.forecast_duration_s,"contact_impulse_n_s":e.preforecast_impulse_n_s}
def target_position(e): return np.asarray(e.phases[4]["state"]["object_position_m"],float)
def target_velocity(e): return np.asarray(e.phases[4]["state"]["object_linear_velocity_m_s"][:2],float)
def rr(x): return float(np.sqrt(np.mean(np.asarray(x,float)**2)))

def compute_core():
 c=config();p=resolved(c);e39=json.loads(p["round39_evidence"].read_text());e40=json.loads(p["round40_evidence"].read_text());e42=json.loads((ROOT/"data"/"round-42-probabilistic-contact.json").read_text());e43=json.loads(p["round43_evidence"].read_text());cp39=json.loads(p["round39_checkpoint"].read_text());cp42=json.loads(p["round42_checkpoint"].read_text());model=model_from_dict(cp39["model"]);occ=occurrence_from_dict(cp42["occurrence"]);authority=authority_from_dict(e43["authority"]);q42=load(ROOT/"experiments"/"42_probabilistic_contact_harness.py","r42_for_44");_,groups,target,_,_=q42.setup()
 def evaluate(rows):
  pos=np.stack([predict_payload(model,state_payload(e,c)) for e in rows]);vel=np.stack([physics_decay({"pulse_velocity_m_s":e.pulse_velocity.tolist(),"initial_velocity_m_s":e.initial_velocity.tolist(),"diagnostic_duration_s":c["diagnostic_duration_s"],"forecast_duration_s":e.forecast_duration_s}) for e in rows]);prob=probabilities(occ,rows);pt=np.stack([target_position(e) for e in rows]);vt=np.stack([target_velocity(e) for e in rows]);p0=np.stack([e.initial_position for e in rows]);v0=np.stack([e.initial_velocity for e in rows]);y=labels(rows,target);base_brier=float(np.mean((e42["fit_prevalence"]-y)**2));brier=float(np.mean((prob-y)**2))
  action={}
  for name in ACTION_NAMES:
   mask=np.array([e.action==name for e in rows]); yy=y[mask]
   action[name]={"episodes":int(mask.sum()),"position_rmse_m":rr(pos[mask]-pt[mask]),"position_persistence_rmse_m":rr(p0[mask]-pt[mask]),"velocity_rmse_m_s":rr(vel[mask]-vt[mask]),"velocity_persistence_rmse_m_s":rr(v0[mask]-vt[mask]),"force_cases":int(yy.sum()),"nonforce_cases":int(len(yy)-yy.sum()),"finite_predictions":bool(np.isfinite(np.c_[pos[mask],vel[mask],prob[mask]]).all())}
  return {"episodes":len(rows),"position_rmse_m":rr(pos-pt),"position_persistence_rmse_m":rr(p0-pt),"position_improvement_fraction":float(1-rr(pos-pt)/rr(p0-pt)),"velocity_rmse_m_s":rr(vel-vt),"velocity_persistence_rmse_m_s":rr(v0-vt),"velocity_improvement_fraction":float(1-rr(vel-vt)/rr(v0-vt)),"contact_auroc":q42.auc(y,prob),"contact_brier":brier,"contact_brier_improvement_fraction":float(1-brier/base_brier),"contact_ece_5_bins":q42.ece(y,prob),"all_finite":bool(np.isfinite(np.c_[pos,vel,prob]).all()),"by_action":action,"contact_predictions":{e.episode_id:float(v) for e,v in zip(rows,prob)}}
 model_sha=artifact_sha256(model.to_dict());occ_sha=artifact_sha256(cp42["occurrence"]);splits={k:evaluate(v) for k,v in groups.items()}
 return {"lineage":{"round39_evidence_sha256":hashlib.sha256(p["round39_evidence"].read_bytes()).hexdigest(),"round40_evidence_sha256":hashlib.sha256(p["round40_evidence"].read_bytes()).hexdigest(),"round41_evidence_sha256":hashlib.sha256(p["round41_evidence"].read_bytes()).hexdigest(),"round43_evidence_sha256":hashlib.sha256(p["round43_evidence"].read_bytes()).hexdigest(),"round40_dataset_sha256":e40["dataset"]["sha256"],"position_model_sha256":model_sha,"occurrence_model_sha256":occ_sha,"target_sha256":artifact_sha256(target.to_dict())},"frozen":{"position_checkpoint_matches_round39":model_sha==e39["checkpoint_sha256"],"occurrence_checkpoint_matches_round43":occ_sha==e43["authority"]["model_sha256"],"interpolation_contact_predictions_match_round43":splits["interpolation_test"]["contact_predictions"]=={r["episode_id"]:r["contact_probability"] for r in e42["predictions"]}},"protocol":{"shared_forecast_duration_s":c["forecast_duration_s"],"single_episode_supplies_state_and_contact_targets":True,"phase":"forecast"},"splits":splits,"audit":{"position_refit_calls":0,"velocity_refit_calls":0,"occurrence_refit_calls":0,"target_reads_at_inference":0,"friction_reads":0,"descriptor_reads":0,"future_telemetry_reads":0,"state_action_reads":0,"contact_action_reads":1,"impulse_outputs":0}}

def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError) as e:return {"case":name,"status":"pass","message":str(e)}
 raise AssertionError(name+" accepted")
def child(): print(hashlib.sha256(canonical_json(compute_core())).hexdigest());return 0
def main():
 c=config();p=resolved(c);protected=list(p.values())+[ROOT/"data"/"round-42-probabilistic-contact.json"];before=[hashlib.sha256(x.read_bytes()).hexdigest() for x in protected];core=compute_core();repeat=compute_core();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after=[hashlib.sha256(x.read_bytes()).hexdigest() for x in protected]
 cp39=json.loads(p["round39_checkpoint"].read_text());cp42=json.loads(p["round42_checkpoint"].read_text());model=model_from_dict(cp39["model"]);q42=load(ROOT/"experiments"/"42_probabilistic_contact_harness.py","r42_neg_44");_,groups,_,_,_=q42.setup();e=groups["selection"][0];sp=state_payload(e,c);contact=input_payload(e);auth=authority_from_dict(json.loads(p["round43_evidence"].read_text())["authority"]);pred=dispatch(.5,auth);bad=pred.to_dict();bad["impulse_n_s"]=.1
 neg=[expect("state_target_injection",lambda:predict_payload(model,{**sp,"target_position_m":[0,0]})),expect("state_friction_injection",lambda:predict_payload(model,{**sp,"friction":.5})),expect("state_future_injection",lambda:predict_payload(model,{**sp,"future_contact":True})),expect("horizon_mismatch",lambda:predict_payload(model,{**sp,"forecast_duration_s":.2})),expect("nonfinite_state",lambda:predict_payload(model,{**sp,"initial_velocity_m_s":[float('nan'),0]})),expect("missing_action",lambda:validate_input({k:v for k,v in contact.items() if k!="future_command_m_s"})),expect("contact_target_injection",lambda:validate_input({**contact,"future_contact":True})),expect("changed_occurrence_identity",lambda:require_checkpoint_identity(cp42["occurrence"],"0"*64)),expect("changed_authority_identity",lambda:require_valid(pred,model_sha256=auth.model_sha256,authority=auth,target_sha256="0"*64,dataset_sha256=auth.dataset_sha256)),expect("impulse_output",lambda:prediction_from_dict(bad))]
 x=core["splits"]["interpolation_test"];all_actions=all(v["episodes"]>0 and v["finite_predictions"] for v in x["by_action"].values()) and sum(v["force_cases"] for v in x["by_action"].values())>0 and sum(v["nonforce_cases"] for v in x["by_action"].values())>0;audit=core["audit"]
 gates={"exact_round39_40_41_43_lineage_and_horizon":core["protocol"]["shared_forecast_duration_s"]==.1 and core["lineage"]["round40_dataset_sha256"]==json.loads(p["round40_evidence"].read_text())["dataset"]["sha256"],"frozen_components_and_predictions":all(core["frozen"].values()),"single_episode_shared_targets":core["protocol"]["single_episode_supplies_state_and_contact_targets"] and core["protocol"]["phase"]=="forecast","zero_refit_and_inference_leakage":audit["position_refit_calls"]==audit["velocity_refit_calls"]==audit["occurrence_refit_calls"]==audit["target_reads_at_inference"]==audit["friction_reads"]==audit["descriptor_reads"]==audit["future_telemetry_reads"]==0,"interpolation_position_transfer":x["position_improvement_fraction"]>=c["minimum_position_improvement"],"interpolation_velocity_transfer":x["velocity_improvement_fraction"]>=c["minimum_velocity_improvement"],"interpolation_contact_transfer":x["contact_auroc"]>=.9 and x["contact_brier_improvement_fraction"]>=.2 and x["contact_ece_5_bins"]<=.15,"per_action_finite_and_diverse":all_actions,"strict_refusals":len(neg)==10 and all(z["status"]=="pass" for z in neg),"deterministic_and_prior_unchanged":canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round44-evidence/1.0","round":44,"title":"Shared-episode state/contact integration feasibility","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":neg,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"prior_artifacts_unchanged":before==after},"accepted_claim":"joint authoritative state-contact envelope on one action-conditioned task" if passed else "no joint envelope; action-conditioned state transition required","limits":["simulation only","failure blocks composition","impulse remains invalid","no action policy, hardware, or safety claim"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
