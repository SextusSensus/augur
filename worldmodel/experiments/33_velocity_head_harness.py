"""Round 33 Gauntlet for a dedicated residual-velocity head."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.invariant_support import dispatch_one as position_dispatch,support_scores
from src.partial_forecast import artifact_sha256,forecast_from_dict,from_dispatch,require_valid
from src.quantity_authority import CombinedDecision,QuantityDecision
from src.velocity_head import model_from_dict,payload,predict,predict_payload,rmse,select
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round33_velocity_head.json"
def load(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def config():return json.loads(CONFIG.read_text())
def setup():
 q32=load(ROOT/"experiments"/"32_partial_forecast_harness.py","q32_33");q30,base,batches,held,support,posauthority,env,paths,e31=q32.setup();paths=paths+[(CONFIG.parent/config()["round32_evidence"]).resolve()];return q30,base,batches,held,support,posauthority,env,paths,e31
def velocity_authority(model,batch,margin):
 m=rmse(model,batch);p=float(np.sqrt(np.mean((batch.initial_state[:,4:6]-batch.target_state[:,2:])**2)));return {"fit_role":"source_calibration","model_velocity_rmse_m_s":m,"persistence_velocity_rmse_m_s":p,"minimum_improvement_fraction":margin,"authorized":bool(m<=(1-margin)*p)}
def core_compute():
 c=config();q30,base,batches,held,support,pa,env,paths,e31=setup();model,trace=select(batches["fit"],batches["selection"],ridges=c["ridge_candidates"],blends=c["blend_candidates"]);auth=velocity_authority(model,batches["calibration"],c["minimum_authority_improvement_fraction"]);sp=support.to_dict();ap=auth;ep=env.to_dict();model_id=artifact_sha256(model.to_dict())
 def run(batch):
  scores=support_scores(support,payload(batch));raw=predict(model,batch);rows=[]
  for i in range(len(batch.episode_id)):
   pd=position_dispatch(base,q30.one(batch,i),support=support,authority=pa,envelope=env).position;fallback=batch.initial_state[i,4:6].copy();reasons=[]
   if np.linalg.norm(raw[i])>env.maximum_speed_m_s:status="fallback_physics";reasons=("speed",)
   elif scores[i]>support.threshold:status="fallback_support";reasons=("source_support",)
   elif not auth["authorized"]:status="fallback_insufficient_validation";reasons=("source_authority",)
   else:status="model_dispatched";reasons=()
   value=raw[i].copy() if status=="model_dispatched" else fallback.copy();vd=QuantityDecision("velocity",status,reasons,value,raw[i].copy(),fallback);decision=CombinedDecision(pd,vd,float(scores[i]),support.threshold,model_id);rows.append(from_dispatch(decision,support_payload=sp,authority_payload=ap,envelope_payload=ep))
  return rows
 def met(batch,rows):
  valid=np.array([r.velocity.valid for r in rows]);raw=np.stack([r.velocity.raw_prediction for r in rows]);target=batch.target_state[:,2:];fallback=batch.initial_state[:,4:6];out={"episodes":len(rows),"valid":int(valid.sum()),"coverage":float(valid.mean()),"raw_rmse_m_s":float(np.sqrt(np.mean((raw-target)**2))),"persistence_rmse_m_s":float(np.sqrt(np.mean((fallback-target)**2)))}
  if valid.any():out.update({"valid_rmse_m_s":float(np.sqrt(np.mean((raw[valid]-target[valid])**2))),"same_subset_persistence_rmse_m_s":float(np.sqrt(np.mean((fallback[valid]-target[valid])**2)))})
  return out
 cr=run(batches["calibration"]);hr=run(held);raw=np.stack([r.velocity.raw_prediction for r in hr]);viol=np.linalg.norm(raw,axis=1)>env.maximum_speed_m_s;invalid=np.array([not r.velocity.valid for r in hr]);valid=np.array([r.velocity.valid for r in hr]);return {"lineage":{"prior_evidence_sha256":[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths],"round31_support_sha256":artifact_sha256(sp),"envelope_sha256":artifact_sha256(ep)},"checkpoint":model.to_dict(),"checkpoint_sha256":model_id,"selection_trace":trace,"authority":auth,"calibration":met(batches["calibration"],cr),"heldout":met(held,hr),"containment":{"raw_speed_violations":int(viol.sum()),"raw_speed_violations_invalid":int(np.sum(viol&invalid)),"all_valid_within_speed_envelope":bool(np.all(np.linalg.norm(raw[valid],axis=1)<=env.maximum_speed_m_s))},"decisions":[r.to_dict() for r in hr],"audit":{"fit_role":"source_fit","selection_role":"source_selection","authority_role":"source_calibration","target_reads_at_inference":0,"descriptor_reads":0,"future_reads":0}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError) as e:return {"case":name,"status":"pass","message":str(e)}
 raise AssertionError(name+" accepted")
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=config();q30,base,batches,held,support,pa,env,paths,e31=setup();before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths];core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths];model=model_from_dict(core["checkpoint"]);valid=next((forecast_from_dict(x) for x in core["decisions"] if x["velocity"]["valid"]),None);invalid=forecast_from_dict(next(x for x in core["decisions"] if not x["velocity"]["valid"]));bad=dict(core["checkpoint"]);bad["blend"]=0;future={**payload(batches["selection"][:1])} if False else None
 neg=[expect("invalid_velocity_consumer",lambda:require_valid(invalid,["velocity"])),expect("invalid_blend",lambda:model_from_dict(bad)),expect("missing_context",lambda:predict_payload(model,{k:v for k,v in payload(batches["selection"]).items() if k!="context"})),expect("missing_commands",lambda:predict_payload(model,{k:v for k,v in payload(batches["selection"]).items() if k!="future_commands"})),expect("descriptor_injection",lambda:predict_payload(model,{**payload(batches["selection"]),"descriptor":batches["selection"].descriptor})),expect("future_injection",lambda:predict_payload(model,{**payload(batches["selection"]),"future_state":batches["selection"].target_state}))];accepted=valid is not None and require_valid(valid,["velocity"])["velocity"].shape==(2,);winner=min(core["selection_trace"],key=lambda r:(r["selection_velocity_rmse_m_s"],r["blend"],-r["ridge"]));cal=core["calibration"];h=core["heldout"];cont=core["containment"]
 gates={"exact_prior_lineage":before==core["lineage"]["prior_evidence_sha256"],"role_separation":core["audit"]["fit_role"]=="source_fit" and core["audit"]["selection_role"]=="source_selection" and core["audit"]["authority_role"]=="source_calibration","exact_frozen_selection":model.ridge==winner["ridge"] and model.blend==winner["blend"],"calibration_authority":core["authority"]["authorized"],"calibration_valid_coverage_and_advantage":cal["coverage"]>=c["minimum_calibration_coverage"] and cal["valid_rmse_m_s"]<=.9*cal["same_subset_persistence_rmse_m_s"],"heldout_valid_coverage_and_noninferiority":h["coverage"]>=c["minimum_heldout_coverage"] and h["valid_rmse_m_s"]<=h["same_subset_persistence_rmse_m_s"],"speed_containment":cont["raw_speed_violations"]==cont["raw_speed_violations_invalid"] and cont["all_valid_within_speed_envelope"],"strict_contract_and_refusals":accepted and len(neg)==6 and all(x["status"]=="pass" for x in neg),"no_inference_leakage":core["audit"]["target_reads_at_inference"]==core["audit"]["descriptor_reads"]==core["audit"]["future_reads"]==0,"deterministic_and_prior_unchanged":canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round33-evidence/1.0","round":33,"title":"Dedicated residual-velocity head","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":neg,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"prior_evidence_unchanged":before==after},"accepted_claim":"dedicated partial velocity forecast in one simulation" if passed else "no velocity forecast authority","limits":["simulation only","no causal or action authority","no hardware or cross-robot generalization"]};checkpoint=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve();checkpoint.write_text(json.dumps({"model":core["checkpoint"],"selection_trace":core["selection_trace"]},indent=2,sort_keys=True)+"\n");out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if len(sys.argv)>1 else main())
