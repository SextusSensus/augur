from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.physical_world_model import PhysicalWorldModel
from src.round680_decision_head import canonical_id

def main()->None:
 root=Path(__file__).resolve().parent;z=np.load(root/"data/round741-fresh-evaluation-corpus/counterfactuals.npz");i=0;history=np.concatenate([z["state"][i].reshape(-1),z["edge_features"][i].reshape(-1),z["previous_action"][i]])[None].astype(np.float32);goal={"task_id":str(z["task_id"][i]),"task_geometry":z["task_geometry"][i],"task_geometry_mask":z["task_geometry_mask"][i],"previous_action":z["previous_action"][i]};model=PhysicalWorldModel(root);a=model.decide(z["state"][i],history,z["candidate_actions"][i],goal);b=model.decide(z["state"][i],history,z["candidate_actions"][i],goal);perm=np.asarray([3,0,7,2,5,1,6,4]);c=model.decide(z["state"][i],history,z["candidate_actions"][i][perm],goal);malformed=False
 try:model.decide(z["state"][i],np.zeros((1,203),np.float32),z["candidate_actions"][i],goal)
 except ValueError:malformed=True
 checks={"deterministic":a.selected_index==b.selected_index and np.array_equal(a.selected_action,b.selected_action) and a.expected_utility==b.expected_utility,"permutation_equivariant":int(perm[c.selected_index])==a.selected_index,"finite":np.isfinite(a.predicted_successor).all() and np.isfinite([a.expected_utility,a.uncertainty,a.regret_q90,a.catastrophic_probability]).all(),"schema":a.selected_action.shape==(8,) and a.predicted_successor.shape==(4,31) and a.decision_source in {"learned","analytic_fallback"},"fail_closed_claim":a.diagnostics["execution_authorized"] is False and a.diagnostics["learned_only_calibration_passed"] is False and a.diagnostics["hybrid_calibration_passed"] is False,"malformed_rejected":malformed};checks={k:bool(v) for k,v in checks.items()};r={"schema":"worldmodel.physical-world-model-api-verification.v1","status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"example_selected_index":a.selected_index,"example_decision_source":a.decision_source,"deployment_approved":False,"fresh_closed_loop_permission":"denied"};r["evidence_id"]=canonical_id(r);out=root/"build-physical-world-model-api";out.mkdir(exist_ok=True);(out/"verification.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2));raise SystemExit(0 if all(checks.values()) else 1)
if __name__=="__main__":main()
