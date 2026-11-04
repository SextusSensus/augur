from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from select_round736_aggregation import committed_metrics
from src.round680_decision_head import canonical_id,sha256
from src.round741_distributional_tail_regret import DistributionalTailRegretModel

def predictions(root:Path,data:dict[str,np.ndarray],runs:list[dict])->dict[str,np.ndarray]:
 values={k:[] for k in ("expected_utility","regret_q90","catastrophic_probability")}
 for run in runs:
  p=torch.load(root/run["checkpoint_path"],map_location="cpu",weights_only=False);m=DistributionalTailRegretModel();m.load_state_dict(p["model_state_dict"],strict=True);m.eval();n=p["normalization"];h=((data["history"]-n["history_mean"].numpy())/n["history_scale"].numpy()).astype(np.float32);c=((data["candidate_features"]-n["candidate_mean"].numpy())/n["candidate_scale"].numpy()).astype(np.float32)
  with torch.inference_mode():o=m(torch.from_numpy(h),torch.from_numpy(data["history_length"]),torch.from_numpy(c))
  values["expected_utility"].append(o["expected_utility"].numpy()*float(n["utility_scale"])+float(n["utility_mean"]));values["regret_q90"].append(o["regret_q90"].numpy()*float(n["regret_scale"]));values["catastrophic_probability"].append(torch.sigmoid(o["catastrophic_logit"]).numpy())
 return {k:np.asarray(v) for k,v in values.items()}

def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round741-selection-tensors";v=json.loads((d/"verification.json").read_text());manifest=json.loads((d/"manifest.json").read_text());training=json.loads((root/"build-round741-distributional-tail/training-result.json").read_text());path=d/"selection.npz"
 if v.get("status")!="passed" or not v.get("selection_authorized") or sha256(path)!=manifest.get("selection_artifact_sha256"):raise SystemExit("Round741 beta selection is not authorized")
 with np.load(path,allow_pickle=False) as z:x={k:z[k].copy() for k in z.files}
 pred=predictions(root,x,training["runs"]);utility=pred["expected_utility"].mean(0);q90=pred["regret_q90"].mean(0);results=[]
 for order,beta in enumerate((0.,.25,.5,1.,2.)):
  metrics=committed_metrics(utility-beta*q90,x["target_utility"]);results.append({"beta_order":order,"beta":beta,**metrics})
 chosen=min(results,key=lambda z:(-z["epsilon_optimal_rate"],z["mean_selected_oracle_regret"],z["maximum_selected_oracle_regret"],z["beta_order"]));out={"schema":"worldmodel.round741.beta-selection-freeze.v1","round":741,"status":"selection_complete_pending_independent_verification","training_result_id":training["result_id"],"selection_manifest_id":manifest["manifest_id"],"selection_verification_evidence_id":v["evidence_id"],"selection_artifact_sha256":sha256(path),"beta_results":results,"chosen_beta":chosen["beta"],"chosen_metrics":chosen,"ensemble_aggregation":"arithmetic_mean_per_output","decision_score":"mean_expected_utility_minus_beta_times_mean_regret_q90","calibration_tail_risk_commitment":"mean selected-action catastrophic probability; descending top ceil(0.10*N)","accessed_role_files":["selection.npz"],"calibration_opened":False,"outer_collected":False,"round684_seeds_opened":False};out["freeze_id"]=canonical_id(out);b=root/"build-round741-distributional-tail";(b/"selection-freeze.json").write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":main()
