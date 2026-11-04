from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from select_round741_beta import predictions
from src.round680_decision_head import canonical_id

def metrics(truth:np.ndarray,chosen:np.ndarray)->dict:
 r=truth.max(1)-truth[np.arange(len(truth)),chosen]
 return {"epsilon_optimal_rate":float(np.mean(r<=.01)),"mean_regret":float(r.mean()),"maximum_regret":float(r.max()),"catastrophic_count":int(np.sum(r>.1)),"fallback_rate":float(np.mean(chosen==0))}

def main()->None:
 root=Path(__file__).resolve().parent;tr=json.loads((root/"build-round741-distributional-tail/training-result.json").read_text());sv=json.loads((root/"build-round741-distributional-tail/selection-verification.json").read_text())
 with np.load(root/"data/round741-selection-tensors/selection.npz",allow_pickle=False) as z:s={k:z[k].copy() for k in z.files}
 p=predictions(root,s,tr["runs"]);u=p["expected_utility"].mean(0);risk=p["catastrophic_probability"].mean(0);learn=np.argmax(u,1);selected_risk=risk[np.arange(128),learn];candidates=[]
 for order,q in enumerate(np.linspace(0,1,101)):
  threshold=float(np.quantile(selected_risk,q));chosen=learn.copy();chosen[selected_risk>=threshold]=0;candidates.append({"order":order,"risk_quantile":float(q),"risk_threshold":threshold,**metrics(s["target_utility"],chosen)})
 best=min(candidates,key=lambda x:(-x["epsilon_optimal_rate"],x["mean_regret"],x["maximum_regret"],x["order"]));freeze={"schema":"worldmodel.round741.hybrid-fallback-freeze.v1","round":741,"status":"frozen_from_selection_before_hybrid_calibration","selection_verification_evidence_id":sv["evidence_id"],"rule":"use candidate zero when learned selected-action catastrophic probability is greater than or equal to threshold","fallback":"persistence_candidate_zero","candidate_grid":"selection-risk quantiles 0.00 through 1.00 inclusive at 0.01 increments","chosen":best,"selection_gate_passed":best["epsilon_optimal_rate"]>=.97 and best["mean_regret"]<=.01 and best["maximum_regret"]<=.5,"calibration_used_for_selection":False,"fresh_closed_loop_permission":"denied","round684_seeds_opened":False};freeze["freeze_id"]=canonical_id(freeze);b=root/"build-round741-distributional-tail";(b/"hybrid-freeze.json").write_text(json.dumps(freeze,indent=2)+"\n")
 with np.load(root/"data/round741-calibration-tensors/calibration.npz",allow_pickle=False) as z:c={k:z[k].copy() for k in z.files}
 cp=predictions(root,c,tr["runs"]);cu=cp["expected_utility"].mean(0);cr=cp["catastrophic_probability"].mean(0);cl=np.argmax(cu,1);sr=cr[np.arange(128),cl];choice=cl.copy();choice[sr>=best["risk_threshold"]]=0;cal=metrics(c["target_utility"],choice);g={"epsilon":cal["epsilon_optimal_rate"]>=.97,"mean_regret":cal["mean_regret"]<=.01,"maximum_regret":cal["maximum_regret"]<=.5};result={"schema":"worldmodel.round741.hybrid-calibration-result.v1","round":741,"status":"verified_rejected" if not all(g.values()) else "pending_independent_verification","hybrid_freeze_id":freeze["freeze_id"],"metrics":cal,"gates":g,"all_gates_passed":all(g.values()),"fresh_closed_loop_permission":"pending_independent_verification" if all(g.values()) else "denied","round684_seeds_opened":False};result["result_id"]=canonical_id(result);(b/"hybrid-calibration-result.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps({"freeze":freeze,"calibration":result},indent=2))
if __name__=="__main__":main()
