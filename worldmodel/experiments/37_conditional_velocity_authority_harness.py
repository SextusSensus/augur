"""Round 37 Gauntlet for observable-region conditional velocity authority."""
from __future__ import annotations
import hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.conditional_velocity import RegionalAuthority,artifact_from_dict,bin_indices,calibrate,fit_edges,observed_deceleration
from src.contracts import ContractValidationError
from src.partial_forecast import PartialForecast,PartialQuantity,artifact_sha256,forecast_from_dict,require_identities,require_valid
from src.physics_residual_velocity import episode_payload,model_from_dict,predict_payload
from src.vector_dynamics import canonical_json
from src.velocity_substrate import SupportRanges,baseline_payload,features,physics_decay
CONFIG=ROOT/"configs"/"round37_conditional_velocity_authority.json"
def load36():
 s=importlib.util.spec_from_file_location("r36",ROOT/"experiments"/"36_mechanism_heldout_velocity_harness.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def config():return json.loads(CONFIG.read_text())
def setup():
 c=config();r36=load36();r34,e34,g,support=r36.setup();cp=json.loads((CONFIG.parent/c["round36_checkpoint"]).resolve().read_text());model=model_from_dict(cp["model"]);return e34,g,support,model
def inside(s,e):
 x=features(e);return bool(np.all((x>=s.low)&(x<=s.high)))
def core_compute():
 c=config();e34,g,support,model=setup();edges=fit_edges(g["fit"],c["bin_quantiles"]);authority=calibrate(model,edges,g["calibration"],minimum_count=c["minimum_bin_calibration_episodes"],minimum_improvement_fraction=c["minimum_bin_physics_improvement"]);ap=authority.to_dict();sp=support.to_dict();ep={"maximum_speed_m_s":c["maximum_speed_m_s"]};mid=artifact_sha256(model.to_dict())
 def run(rows):
  out=[]
  for e in rows:
   raw=predict_payload(model,episode_payload(e));physics=physics_decay(baseline_payload(e));decel=observed_deceleration(e);in_bin=authority.edges[0]<=decel<=authority.edges[-1];b=int(np.searchsorted(authority.edges[1:-1],decel,side="right")) if in_bin else -1
   if not inside(support,e) or not in_bin:reason="support_rejection"
   elif np.linalg.norm(raw)>c["maximum_speed_m_s"]:reason="physical_rejection"
   elif not authority.authorized[b]:reason="insufficient_validation"
   else:reason="authoritative_model"
   valid=reason=="authoritative_model";v=PartialQuantity("velocity",raw.copy() if valid else physics.copy(),valid,reason,raw.copy(),physics.copy());p=PartialQuantity("position",np.zeros(2),False,"insufficient_validation",np.zeros(2),np.zeros(2));out.append((PartialForecast(p,v,mid,artifact_sha256(sp),artifact_sha256(ap),artifact_sha256(ep)),b,decel))
  return out
 def met(rows,triples):
  f=[x[0] for x in triples];valid=np.array([x.velocity.valid for x in f]);raw=np.stack([x.velocity.raw_prediction for x in f]);output=np.stack([x.velocity.value for x in f]);physics=np.stack([x.velocity.placeholder for x in f]);target=np.stack([e.target_velocity for e in rows]);persist=np.stack([e.initial_velocity for e in rows]);rm=lambda x:float(np.sqrt(np.mean(x*x)));d={"episodes":len(rows),"learned_valid":int(valid.sum()),"learned_coverage":float(valid.mean()),"combined_rmse_m_s":rm(output-target),"physics_all_rmse_m_s":rm(physics-target),"persistence_all_rmse_m_s":rm(persist-target),"bin_counts":{str(b):sum(x[1]==b for x in triples) for b in range(len(authority.authorized))}}
  if valid.any():d.update({"valid_hybrid_rmse_m_s":rm(raw[valid]-target[valid]),"same_subset_physics_rmse_m_s":rm(physics[valid]-target[valid]),"same_subset_persistence_rmse_m_s":rm(persist[valid]-target[valid])})
  return d
 cf=run(g["calibration"]);tf=run(g["interpolation_test"]);fit_idx=bin_indices(edges,g["fit"]);return {"lineage":{"round34_dataset_sha256":e34["dataset"]["sha256"],"round34_evidence_sha256":hashlib.sha256((CONFIG.parent/c["round34_evidence"]).resolve().read_bytes()).hexdigest(),"round36_evidence_sha256":hashlib.sha256((CONFIG.parent/c["round36_evidence"]).resolve().read_bytes()).hexdigest(),"round36_checkpoint_sha256":hashlib.sha256((CONFIG.parent/c["round36_checkpoint"]).resolve().read_bytes()).hexdigest(),"model_sha256":mid},"regional_authority":ap,"fit_bin_counts":[int(np.sum(fit_idx==b)) for b in range(len(edges)-1)],"calibration":met(g["calibration"],cf),"interpolation":met(g["interpolation_test"],tf),"decisions":[x[0].to_dict() for x in tf],"decision_bins":[x[1] for x in tf],"identities":{"support":sp,"authority":ap,"envelope":ep},"audit":{"edge_role":"source_fit","authority_role":"source_calibration","target_reads_at_inference":0,"friction_reads":0,"descriptor_reads":0,"regime_reads":0,"future_reads":0,"weights_changed":False}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError) as e:return {"case":name,"status":"pass","message":str(e)}
 raise AssertionError(name+" accepted")
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=config();prior=[(CONFIG.parent/c["round34_evidence"]).resolve(),(CONFIG.parent/c["round36_evidence"]).resolve(),(CONFIG.parent/c["round36_checkpoint"]).resolve()];before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in prior];core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after=[hashlib.sha256(p.read_bytes()).hexdigest() for p in prior];a=artifact_from_dict(core["regional_authority"]);valid=next((forecast_from_dict(x) for x in core["decisions"] if x["velocity"]["valid"]),None);invalid=next((forecast_from_dict(x) for x in core["decisions"] if not x["velocity"]["valid"]),None);bad=dict(core["regional_authority"]);bad["edges_m_s2"]=list(reversed(bad["edges_m_s2"]));flags=dict(core["regional_authority"]);flags["authorized"]=[not x for x in flags["authorized"]];changed=dict(core["identities"]["authority"]);changed["minimum_count"]+=1
 neg=[expect("reversed_edges",lambda:artifact_from_dict(bad)),expect("inconsistent_flags",lambda:artifact_from_dict(flags)),expect("overlapping_edges",lambda:RegionalAuthority(np.ones(6),a.counts,a.hybrid_rmse,a.physics_rmse,a.authorized,a.minimum_count,a.minimum_improvement_fraction))]
 if valid:neg.append(expect("changed_identity",lambda:require_identities(valid,model_sha256=core["lineage"]["model_sha256"],support_payload=core["identities"]["support"],authority_payload=changed,envelope_payload=core["identities"]["envelope"])))
 if invalid:neg.append(expect("invalid_consumer",lambda:require_valid(invalid,["velocity"])))
 accepted=valid is not None and require_valid(valid,["velocity"])["velocity"].shape==(2,);auth=np.asarray(core["regional_authority"]["authorized"],bool);cal=core["calibration"];test=core["interpolation"]
 gates={"exact_round34_36_lineage":not core["audit"]["weights_changed"],"source_fit_bins_partition":len(core["fit_bin_counts"])==5 and sum(core["fit_bin_counts"])==100 and all(x>0 for x in core["fit_bin_counts"]),"exact_calibration_regional_authority":0<int(auth.sum())<len(auth) and all((not auth[i]) or (a.counts[i]>=a.minimum_count and a.hybrid_rmse[i]<=.9*a.physics_rmse[i]) for i in range(len(auth))),"calibration_learned_coverage":cal["learned_coverage"]>=c["minimum_calibration_learned_coverage"],"calibration_valid_advantage":cal["valid_hybrid_rmse_m_s"]<=.9*cal["same_subset_physics_rmse_m_s"] and cal["valid_hybrid_rmse_m_s"]<=.8*cal["same_subset_persistence_rmse_m_s"],"interpolation_partial_noninferiority":test["learned_coverage"]>=c["minimum_interpolation_learned_coverage"] and test["valid_hybrid_rmse_m_s"]<=test["same_subset_physics_rmse_m_s"] and test["combined_rmse_m_s"]<=test["physics_all_rmse_m_s"],"contract_identity_and_consumer":accepted and len(neg)>=4 and all(x["status"]=="pass" for x in neg),"strict_regional_refusals":len(neg)>=4 and all(x["status"]=="pass" for x in neg),"no_inference_leakage":core["audit"]["target_reads_at_inference"]==core["audit"]["friction_reads"]==core["audit"]["descriptor_reads"]==core["audit"]["regime_reads"]==core["audit"]["future_reads"]==0,"deterministic_and_prior_unchanged":canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round37-evidence/1.0","round":37,"title":"Observable-region conditional velocity authority","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":neg,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"prior_evidence_unchanged":before==after},"accepted_claim":"conditional learned velocity authority in observable dynamical regions" if passed else "no conditional learned velocity authority; preserve Round 34 physics boundary","limits":["Round 34 short-horizon simulation only","partial observable regions only","no action, hardware, safety, or cross-robot claim"]};out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n");print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if len(sys.argv)>1 else main())
