from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent;d=root/"data/round741-fresh-evaluation-corpus";path=d/"counterfactuals.npz";r=json.loads((d/"manifest.json").read_text());rid=r.pop("manifest_id");tv=json.loads((root/"build-round741-distributional-tail/training-verification.json").read_text())
 with np.load(path,allow_pickle=False) as z:x={k:z[k].copy() for k in z.files}
 boundaries=True
 for block,(base,role) in enumerate(((741400,"selection"),(741500,"calibration"))):
  selected=x["seed_block"]==block;boundaries &= set(x["episode_seed"][selected].tolist())==set(range(base,base+16)) and set(x["role"][selected].tolist())=={role} and int(selected.sum())==128 and set(x["step_index"][selected].tolist())==set(range(8))
 utility=np.stack([prospective_task_utility(x["candidate_successor_states"][i:i+1],request_at(x,i))[0] for i in range(256)]).astype(np.float32);c={"schema_status":r.get("schema")=="worldmodel.round741.fresh-evaluation-corpus.v1" and r.get("status")=="complete_pending_independent_verification","manifest_identity":rid==canonical_id(r),"tensor_hash":r.get("tensor_sha256")==sha256(path),"training_bound":r.get("training_verification_evidence_id")==tv.get("evidence_id") and tv.get("status")=="passed","preregistration":r.get("preregistration_sha256")==sha256(root/"specs/round741_distributional_tail_regret_preregistration.json"),"inventory":x["state"].shape==(256,4,31) and x["candidate_successor_states"].shape==(256,8,4,31) and r.get("counterfactual_transition_count")==2048,"boundaries":boundaries,"decision_frozen":bool(x["decision_frozen_before_outcome"].all()),"exact_replay":bool(np.max(x["maximum_reset_error"])==np.max(x["live_restore_error"])==np.max(x["live_branch_error"])==0),"utilities_recomputed":np.array_equal(utility,x["candidate_utilities"]),"finite":bool(all(np.isfinite(x[k]).all() for k in ("state","candidate_actions","candidate_successor_states","candidate_utilities"))),"role_firewall":r.get("fit_records_used") is False and r.get("outer_collected") is False,"acceptance_hardware_firewall":r.get("round684_seeds_opened") is False and r.get("hardware_dispatch_count")==0};c={k:bool(v) for k,v in c.items()};e={"schema":"worldmodel.round741.fresh-evaluation-corpus-verification.v1","round":741,"status":"passed" if all(c.values()) else "failed","checks_passed":sum(c.values()),"checks_total":len(c),"checks":c,"manifest_id":rid,"selection_tensorization_authorized":all(c.values()),"calibration_status":"sealed","round684_seeds_opened":False};e["evidence_id"]=canonical_id(e);(d/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));raise SystemExit(0 if all(c.values()) else 1)
if __name__=="__main__":main()
