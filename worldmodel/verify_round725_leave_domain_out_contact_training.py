from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id,sha256
from src.round719_contact_residual_ranker import ContactResidualSetRanker


def main()->None:
 root=Path(__file__).resolve().parent;build=root/"build-round725-leave-domain-out-contact-training";result=json.loads((build/"training-result.json").read_text());source=root/"data/round725-multidomain-contact-features";manifest=json.loads((source/"manifest.json").read_text());verification=json.loads((source/"verification.json").read_text());stored=result.pop("result_id")
 with np.load(source/"features.npz",allow_pickle=False) as data:raw=data["raw_features"].astype(np.float32);utility=data["utility_target"].astype(np.float32);domain=data["domain_id"].astype(np.int64)
 recomputed=[];strict=True
 try:
  for row in result["runs"]:
   heldout=row["heldout_domain"];valid=domain==heldout;checkpoint=torch.load(root/row["checkpoint_path"],map_location="cpu",weights_only=False);model=ContactResidualSetRanker();model.load_state_dict(checkpoint["model_state_dict"],strict=True);model.eval();observed=raw[valid,:,:227];vx=((observed-checkpoint["feature_mean"].numpy())/checkpoint["feature_scale"].numpy()).astype(np.float32);pred=[]
   with torch.inference_mode():
    for features in vx:pred.append(model.forward_exact(torch.from_numpy(features)[None]).numpy())
   scores=raw[valid,:,475]+np.asarray(pred)*float(checkpoint["residual_scale"])+float(checkpoint["residual_mean"]);selected=np.argmax(scores,axis=1);truth=utility[valid];regret=truth.max(1)-truth[np.arange(len(truth)),selected];recomputed.append({"state_count":int(valid.sum()),"epsilon_optimal_rate":float(np.mean(regret<=.005)),"mean_selected_oracle_regret":float(np.mean(regret)),"maximum_selected_oracle_regret":float(np.max(regret)),"mean_selected_true_advantage":float(np.mean(truth[np.arange(len(truth)),selected]-truth[:,0]))})
 except Exception:strict=False
 close=lambda a,b:abs(a-b)<=1e-12;metrics=bool(strict and all(all((rv[k]==sv[k] if k=="state_count" else close(rv[k],sv[k])) for k in rv) for rv,sv in zip(recomputed,[r["heldout_validation"] for r in result["runs"]])));release=all(v["epsilon_optimal_rate"]>=.95 and v["mean_selected_oracle_regret"]<=.005 for v in recomputed)
 checks={"schema_status":result.get("schema")=="worldmodel.round725.leave-domain-out-contact-training-result.v1" and result.get("status")=="terminal_training_complete_pending_independent_verification","identity":stored==canonical_id(result),"source_manifest":result.get("source_manifest_id")==manifest.get("manifest_id") and result.get("source_verification_evidence_id")==verification.get("evidence_id"),"source_verified":verification.get("status")=="passed" and verification.get("checks_passed")==verification.get("checks_total")==15,"source_tensor":sha256(source/"features.npz")==manifest.get("tensor_sha256"),"inventory":result.get("member_count")==3 and result.get("total_optimizer_steps")==12000 and [r["heldout_domain"] for r in result["runs"]]==[0,1,2],"feature_boundary":result.get("feature_width")==227 and result.get("predicted_successor_features_used") is False,"preregistration":result.get("preregistration_sha256")==sha256(root/"specs/round725_multidomain_contact_generalization_preregistration.json"),"fixed_terminals":all(r["optimizer_steps"]==r["terminal_metrics"]["step"]==4000 for r in result["runs"]),"checkpoint_hashes":all(sha256(root/r["checkpoint_path"])==r["checkpoint_sha256"] for r in result["runs"]),"independent_parameters":len({r["parameter_hash"] for r in result["runs"]})==3,"strict_load_and_metrics":metrics,"release_recomputed":result.get("all_leave_domain_out_release_gates_passed")==release is False and result.get("fresh_closed_loop_permission")=="denied","firewalls":result.get("rejected_development_data_access_count")==result.get("round684_access_count")==result.get("hardware_dispatch_count")==0};checks={k:bool(v) for k,v in checks.items()};e={"schema":"worldmodel.round725.leave-domain-out-contact-training-verification.v1","round":725,"status":"verified_rejected" if all(checks.values()) and not release else "verification_failed" if not all(checks.values()) else "verified_accepted","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"training_result_id":stored,"heldout_validations":recomputed,"all_release_gates_passed":release,"fresh_closed_loop_permission":"denied" if not release else "granted","round684_seeds_opened":False};e["evidence_id"]=canonical_id(e);(build/"training-verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));
 if not all(checks.values()):raise SystemExit(1)


if __name__=="__main__":main()
