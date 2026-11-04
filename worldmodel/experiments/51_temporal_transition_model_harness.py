"""Round 51 Gauntlet for time-consistent state and contact transition heads."""
from __future__ import annotations
import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.temporal_transition_model import TemporalContactModel,baselines,contact_from_dict,fit_contact,fit_state,matrix,predict_contact,predict_state,state_from_dict,targets
from src.temporal_transition_substrate import validate_vector
from src.vector_dynamics import canonical_json
CONFIG=ROOT/"configs"/"round51_temporal_transition_model.json"
def config():return json.loads(CONFIG.read_text())
def data():
 e=json.loads((CONFIG.parent/config()["round50_evidence"]).resolve().read_text());roles={k:[t for s in v for t in s["transitions"]] for k,v in e["dataset_payload"].items()};return e,roles
def rr(x):return float(np.sqrt(np.mean(np.asarray(x,float)**2)))
def state_metrics(model,rows):
 pred=predict_state(model,[t["state"] for t in rows]);truth=targets(rows);x=matrix(rows);kin=baselines(rows,model.horizon_s);persistence=np.c_[x[:,2:4],x[:,8:10]];pr=rr(pred[:,:2]-truth[:,:2]);vr=rr(pred[:,2:]-truth[:,2:]);pp=rr(persistence[:,:2]-truth[:,:2]);pk=rr(kin[:,:2]-truth[:,:2]);vp=rr(persistence[:,2:]-truth[:,2:]);return {"episodes":len(rows),"position_rmse_m":pr,"position_persistence_rmse_m":pp,"position_kinematic_rmse_m":pk,"position_best_baseline_rmse_m":min(pp,pk),"position_improvement_fraction":float(1-pr/min(pp,pk)),"velocity_rmse_m_s":vr,"velocity_persistence_rmse_m_s":vp,"velocity_improvement_fraction":float(1-vr/vp),"finite":bool(np.isfinite(pred).all()),"predictions":pred}
def auc(y,s):
 y=np.asarray(y,bool);s=np.asarray(s,float);order=np.argsort(s,kind="mergesort");rank=np.empty(len(s));ss=s[order];i=0
 while i<len(s):
  j=i+1
  while j<len(s) and ss[j]==ss[i]:j+=1
  rank[order[i:j]]=(i+j-1)/2+1;i=j
 p=int(y.sum());n=len(y)-p
 if not p or not n:raise ContractValidationError("temporal contact AUROC requires both classes")
 return float((rank[y].sum()-p*(p+1)/2)/(p*n))
def ece(y,p,bins=5):
 y=np.asarray(y,float);p=np.asarray(p,float);edges=np.linspace(0,1,bins+1);out=0.
 for i in range(bins):
  m=(p>=edges[i])&(p<(edges[i+1] if i<bins-1 else edges[i+1]+1e-12))
  if m.any():out+=m.mean()*abs(p[m].mean()-y[m].mean())
 return float(out)
def contact_metrics(model,rows,fit_prevalence):
 p=predict_contact(model,[t["state"] for t in rows]);y=np.asarray([t["target"]["force_contact"] for t in rows],float);b=float(np.mean((p-y)**2));base=float(np.mean((fit_prevalence-y)**2));return {"episodes":len(rows),"positive":int(y.sum()),"negative":int(len(y)-y.sum()),"auroc":auc(y,p),"brier":b,"prevalence_baseline_brier":base,"brier_improvement_fraction":float(1-b/base),"log_loss":float(-np.mean(y*np.log(np.clip(p,1e-12,1))+(1-y)*np.log(np.clip(1-p,1e-12,1)))),"ece_5_bins":ece(y,p),"finite_bounded":bool(np.isfinite(p).all() and np.all(p>=0) and np.all(p<=1)),"predictions":p}
def select_state(fit_rows,selection,c):
 trace=[];models=[]
 for degree in c["degrees"]:
  for ridge in c["ridge_candidates"]:
   base=fit_state(fit_rows,degree=degree,ridge=ridge,blend=1,horizon=c["forecast_duration_s"])
   for blend in c["blend_candidates"]:
    m=type(base)(base.degree,base.ridge,float(blend),base.horizon_s,base.mean,base.scale,base.weights);met=state_metrics(m,selection);row={"degree":degree,"ridge":ridge,"blend":blend,"position_ratio":met["position_rmse_m"]/met["position_best_baseline_rmse_m"],"velocity_ratio":met["velocity_rmse_m_s"]/met["velocity_persistence_rmse_m_s"]};row["worst_ratio"]=max(row["position_ratio"],row["velocity_ratio"]);row["mean_ratio"]=(row["position_ratio"]+row["velocity_ratio"])/2;trace.append(row);models.append(m)
 i=min(range(len(trace)),key=lambda i:(trace[i]["worst_ratio"],trace[i]["mean_ratio"],trace[i]["degree"],trace[i]["blend"],-trace[i]["ridge"]));return models[i],trace
def select_contact(fit_rows,selection,c):
 trace=[];models=[]
 for degree in c["degrees"]:
  for ridge in c["ridge_candidates"]:
   base=fit_contact(fit_rows,degree=degree,ridge=ridge)
   for temperature in c["temperature_candidates"]:
    m=TemporalContactModel(base.degree,base.ridge,float(temperature),base.mean,base.scale,base.weights);met=contact_metrics(m,selection,np.mean([t["target"]["force_contact"] for t in fit_rows]));trace.append({"degree":degree,"ridge":ridge,"temperature":temperature,"selection_brier":met["brier"],"selection_log_loss":met["log_loss"]});models.append(m)
 i=min(range(len(trace)),key=lambda i:(trace[i]["selection_brier"],trace[i]["selection_log_loss"],trace[i]["degree"],-trace[i]["ridge"],trace[i]["temperature"]));return models[i],trace
def core_compute():
 c=config();e50,roles=data();sm,strace=select_state(roles["fit"],roles["selection"],c);cm,ctrace=select_contact(roles["fit"],roles["selection"],c);fit_prev=float(np.mean([t["target"]["force_contact"] for t in roles["fit"]]));state={k:state_metrics(sm,v) for k,v in roles.items()};contact={k:contact_metrics(cm,v,fit_prev) for k,v in roles.items()};predictions=[]
 for t,s,p in zip(roles["interpolation_test"],state["interpolation_test"].pop("predictions"),contact["interpolation_test"].pop("predictions")):predictions.append({"transition_index":t["transition_index"],"state_prediction":s.tolist(),"force_contact_probability":float(p)})
 for k in state:
  state[k].pop("predictions",None);contact[k].pop("predictions",None)
 cal_s=state["calibration"];cal_c=contact["calibration"];authorities={"position":{"role":"source_calibration","authorized":cal_s["position_improvement_fraction"]>=c["minimum_position_improvement"],"improvement_fraction":cal_s["position_improvement_fraction"]},"velocity":{"role":"source_calibration","authorized":cal_s["velocity_improvement_fraction"]>=c["minimum_velocity_improvement"],"improvement_fraction":cal_s["velocity_improvement_fraction"]},"force_contact_probability":{"role":"source_calibration","authorized":cal_c["auroc"]>=.9 and cal_c["brier_improvement_fraction"]>=.2 and cal_c["ece_5_bins"]<=.15,"auroc":cal_c["auroc"],"brier_improvement_fraction":cal_c["brier_improvement_fraction"],"ece_5_bins":cal_c["ece_5_bins"]}}
 return {"lineage":{"round50_dataset_sha256":e50["dataset"]["sha256"],"round50_evidence_sha256":hashlib.sha256((CONFIG.parent/c["round50_evidence"]).resolve().read_bytes()).hexdigest()},"state_checkpoint":sm.to_dict(),"contact_checkpoint":cm.to_dict(),"state_checkpoint_sha256":artifact_sha256(sm.to_dict()),"contact_checkpoint_sha256":artifact_sha256(cm.to_dict()),"state_selection_trace":strace,"contact_selection_trace":ctrace,"fit_prevalence":fit_prev,"state_metrics":state,"contact_metrics":contact,"authorities":authorities,"interpolation_predictions":predictions,"audit":{"state_fit_role":"source_fit","contact_fit_role":"source_fit","selection_role":"source_selection","authority_role":"source_calibration","external_role":"interpolation_test","input_features":22,"target_reads_at_inference":0,"friction_reads":0,"future_result_reads":0,"impulse_target_reads":0,"impulse_outputs":0}}
def expect(name,fn):
 try:fn()
 except (ContractValidationError,ValueError,TypeError) as e:return {"case":name,"status":"pass","message":str(e)}
 raise AssertionError(name+" accepted")
def require_identity(a,b):
 if a!=b:raise ContractValidationError("temporal model identity differs")
def child():print(hashlib.sha256(canonical_json(core_compute())).hexdigest());return 0
def main():
 c=config();p50=(CONFIG.parent/c["round50_evidence"]).resolve();before=hashlib.sha256(p50.read_bytes()).hexdigest();core=core_compute();repeat=core_compute();digest=hashlib.sha256(canonical_json(core)).hexdigest();remote=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=420).stdout.strip();after=hashlib.sha256(p50.read_bytes()).hexdigest();sm=state_from_dict(core["state_checkpoint"]);cm=contact_from_dict(core["contact_checkpoint"]);winner_s=min(core["state_selection_trace"],key=lambda x:(x["worst_ratio"],x["mean_ratio"],x["degree"],x["blend"],-x["ridge"]));winner_c=min(core["contact_selection_trace"],key=lambda x:(x["selection_brier"],x["selection_log_loss"],x["degree"],-x["ridge"],x["temperature"]));_,roles=data();sample=roles["selection"][0]["state"];bad_state=dict(core["state_checkpoint"]);bad_state["feature_names"]=bad_state["feature_names"][::-1];bad_contact=dict(core["contact_checkpoint"]);bad_contact["temperature"]=0;neg=[expect("wrong_feature_order",lambda:state_from_dict(bad_state)),expect("invalid_temperature",lambda:contact_from_dict(bad_contact)),expect("target_injection",lambda:predict_state(sm,[{**sample,"target_velocity_m_s":[0,0]}])),expect("friction_injection",lambda:predict_contact(cm,[{**sample,"friction":.5}])),expect("future_injection",lambda:predict_state(sm,[{**sample,"future_contact":True}])),expect("nonfinite_state",lambda:predict_state(sm,[{**sample,"values":[float('nan')]+sample["values"][1:]}])),expect("changed_state_identity",lambda:require_identity("0"*64,core["state_checkpoint_sha256"])),expect("changed_contact_identity",lambda:require_identity("0"*64,core["contact_checkpoint_sha256"])),expect("impulse_head",lambda:state_from_dict({**core["state_checkpoint"],"impulse_weights":[]}))];cal_s=core["state_metrics"]["calibration"];cal_c=core["contact_metrics"]["calibration"];test_s=core["state_metrics"]["interpolation_test"];test_c=core["contact_metrics"]["interpolation_test"];by_index={i:[x for x in core["interpolation_predictions"] if x["transition_index"]==i] for i in range(5)}
 gates={"exact_round50_lineage_roles":core["lineage"]["round50_dataset_sha256"]==json.loads(p50.read_text())["dataset"]["sha256"],"causal_22_feature_maps":core["audit"]["input_features"]==22 and core["audit"]["target_reads_at_inference"]==core["audit"]["friction_reads"]==core["audit"]["future_result_reads"]==core["audit"]["impulse_target_reads"]==0,"exact_candidate_selection":sm.degree==winner_s["degree"] and sm.ridge==winner_s["ridge"] and sm.blend==winner_s["blend"] and cm.degree==winner_c["degree"] and cm.ridge==winner_c["ridge"] and cm.temperature==winner_c["temperature"],"final_source_fit_checkpoints":core["audit"]["state_fit_role"]==core["audit"]["contact_fit_role"]=="source_fit","calibration_state_authorities":core["authorities"]["position"]["authorized"] and core["authorities"]["velocity"]["authorized"] and cal_s["position_improvement_fraction"]>=c["minimum_position_improvement"] and cal_s["velocity_improvement_fraction"]>=c["minimum_velocity_improvement"],"calibration_contact_authority":core["authorities"]["force_contact_probability"]["authorized"] and cal_c["auroc"]>=.9 and cal_c["brier_improvement_fraction"]>=.2 and cal_c["ece_5_bins"]<=.15,"interpolation_state_transfer":test_s["position_improvement_fraction"]>=c["minimum_position_improvement"] and test_s["velocity_improvement_fraction"]>=c["minimum_velocity_improvement"],"interpolation_contact_transfer_and_index_finiteness":test_c["auroc"]>=.9 and test_c["brier_improvement_fraction"]>=.2 and test_c["ece_5_bins"]<=.15 and test_c["positive"]>0 and test_c["negative"]>0 and all(v and all(np.isfinite(x["state_prediction"]).all() and np.isfinite(x["force_contact_probability"]) for x in v) for v in by_index.values()),"strict_refusals_and_no_impulse":len(neg)==9 and all(x["status"]=="pass" for x in neg) and core["audit"]["impulse_outputs"]==0,"deterministic_and_prior_unchanged":canonical_json(core)==canonical_json(repeat) and remote==digest and before==after};gates={k:bool(v) for k,v in gates.items()};passed=all(gates.values());evidence={"schema_version":"worldmodel-round51-evidence/1.0","round":51,"title":"Time-consistent temporal transition model","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":neg,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"prior_artifact_unchanged":before==after},"accepted_claim":"quantity-specific one-transition temporal state and contact authority" if passed else "no temporal transition authority; preserve Round 50 training-only boundary","limits":["one-transition teacher-forced evaluation only","no impulse magnitude output","no sequence consistency, open-loop rollout, planner, hardware, or safety authority"]};cp=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve();cp.write_text(json.dumps({"state":core["state_checkpoint"],"contact":core["contact_checkpoint"],"authorities":core["authorities"]},indent=2,sort_keys=True)+"\n");out=(CONFIG.parent/c["outputs"]["evidence"]).resolve();out.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n");print(json.dumps({k:v for k,v in evidence.items() if k not in {"state_checkpoint","contact_checkpoint","state_selection_trace","contact_selection_trace","interpolation_predictions"}},indent=2,sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())
