from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id,sha256
from src.round741_distributional_tail_regret import DistributionalTailRegretModel

def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round741-selection-tensors";path=d/"selection.npz";v=json.loads((d/"verification.json").read_text());m=json.loads((d/"manifest.json").read_text());training=json.loads((root/"build-round741-distributional-tail/training-result.json").read_text());freeze=json.loads((root/"build-round741-distributional-tail/selection-freeze.json").read_text());fid=freeze.pop("freeze_id")
 with np.load(path,allow_pickle=False) as z:x={k:z[k].copy() for k in z.files}
 utility=[];q90=[]
 for run in training["runs"]:
  p=torch.load(root/run["checkpoint_path"],map_location="cpu",weights_only=False);model=DistributionalTailRegretModel();model.load_state_dict(p["model_state_dict"],strict=True);model.eval();n=p["normalization"];h=((x["history"]-n["history_mean"].numpy())/n["history_scale"].numpy()).astype(np.float32);c=((x["candidate_features"]-n["candidate_mean"].numpy())/n["candidate_scale"].numpy()).astype(np.float32)
  with torch.inference_mode():o=model(torch.from_numpy(h),torch.from_numpy(x["history_length"]),torch.from_numpy(c))
  utility.append(o["expected_utility"].numpy()*float(n["utility_scale"])+float(n["utility_mean"]));q90.append(o["regret_q90"].numpy()*float(n["regret_scale"]))
 utility=np.mean(utility,axis=0);q90=np.mean(q90,axis=0);results=[]
 for order,beta in enumerate((0.,.25,.5,1.,2.)):
  chosen=np.argmax(utility-beta*q90,axis=1);reg=x["target_utility"].max(1)-x["target_utility"][np.arange(128),chosen];results.append({"beta_order":order,"beta":beta,"state_count":128,"epsilon_optimal_rate":float(np.mean(reg<=.01)),"mean_selected_oracle_regret":float(np.mean(reg)),"maximum_selected_oracle_regret":float(np.max(reg)),"mean_selected_true_advantage":float(np.mean(x["target_utility"][np.arange(128),chosen]-x["target_utility"][:,0]))})
 chosen=min(results,key=lambda z:(-z["epsilon_optimal_rate"],z["mean_selected_oracle_regret"],z["maximum_selected_oracle_regret"],z["beta_order"]));checks={"freeze_identity":fid==canonical_id(freeze),"selection_verified":v.get("status")=="passed" and v.get("selection_authorized"),"bindings":freeze.get("training_result_id")==training.get("result_id") and freeze.get("selection_manifest_id")==m.get("manifest_id") and freeze.get("selection_verification_evidence_id")==v.get("evidence_id") and freeze.get("selection_artifact_sha256")==sha256(path),"candidate_order":freeze.get("beta_results")==results,"choice":freeze.get("chosen_beta")==chosen["beta"] and freeze.get("chosen_metrics")==chosen,"role_firewall":freeze.get("accessed_role_files")==["selection.npz"] and freeze.get("calibration_opened") is False,"outer_firewall":freeze.get("outer_collected") is False and freeze.get("round684_seeds_opened") is False};checks={k:bool(z) for k,z in checks.items()};e={"schema":"worldmodel.round741.beta-selection-verification.v1","round":741,"status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"freeze_id":fid,"chosen_beta":chosen["beta"],"calibration_tensorization_authorized":all(checks.values()),"round684_seeds_opened":False};e["evidence_id"]=canonical_id(e);(root/"build-round741-distributional-tail/selection-verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));raise SystemExit(0 if all(checks.values()) else 1)
if __name__=="__main__":main()
