from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-667-fresh-physical-decision-selections.json";RECEIPT="f56c6cc47deab603cf960c462a7f3ec3e8f003a2ff98bdc9aa2a417fc8669465";EXPECTED={"bounded_gated_hybrid":"7c22fd809e3b4eaef987613fd08d48c53ab33b68479d682c88b08bf02fa60b30","analytic_prior":"076a27c79e5ace2a3d47f9dd2e83e4ff6ea8872b3c2218f66c92b89b55f36560","learned_only":"4171a7b5bd65ef1a8e4e2a81ab053762e803846eb684b5a4604d46de8a0bd171","persistence":"622a8eabda1bb68902da08a319af44b5c1b7c0d9f5e225806e5f955ec3fdf98f","random_choice":"1be2e527d112287ad80e070ff5a3ff1fac133b399d6fbb1a51a3999eeae8806f"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 before=sha(RESULT);r=json.loads(RESULT.read_text());checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("selection_receipt_is_exact",r["selection_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("selection_receipt_id");check("complete_selection_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("all_five_selection_hashes_are_exact",r["selection_sha256"]==EXPECTED)
 check("population_shape_is_exact",r["scene_count"]==64 and r["candidate_count"]==9 and r["candidate_horizon"]==10)
 check("all_models_select_once_per_scene",all(len(v)==64 for v in r["selections"].values()))
 check("all_candidate_indices_are_in_range",all(0<=x<9 for v in r["selections"].values() for x in v))
 check("gated_selection_is_noncollapsed",len(set(r["selections"]["bounded_gated_hybrid"]))>=7)
 check("learned_selection_is_noncollapsed",len(set(r["selections"]["learned_only"]))>=7)
 check("random_choice_is_seed_modulo_n",r["selections"]["random_choice"]==[(667304+i)%9 for i in range(64)])
 check("four_model_cost_certificates_are_complete",len(r["cost_certificates"])==4 and all(len(v["all_candidate_cost_sha256"])==64 for v in r["cost_certificates"].values()))
 check("selection_input_commitment_is_exact",r["decision_input_commitment"]=="02892c08294fd50608bd21f237d1e42aafbf51f0232543a9e97f5b8a1eb7284e")
 check("selection_precedes_simulator_oracle",r["selection_artifact_frozen_before_simulator_oracle"] and r["model_selections_executed"])
 check("decision_outcomes_remain_nonexistent",not r["decision_outcomes_materialized"] and not r["decision_outcomes_opened"])
 check("prediction_and_stress_targets_remain_closed",not r["prediction_heldout_targets_opened"] and not r["stress_targets_opened"])
 check("no_model_hardware_or_deployment_authority_exists",not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g10-") as temp:
  out=Path(temp)/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"select_fresh_physical_decisions.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);check("full_reselection_is_byte_identical_and_source_result_immutable",run.returncode==0 and out.read_bytes()==RESULT.read_bytes() and before==sha(RESULT))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.preoutcome-selection-evidence.v1","round":667,"gate":10,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"selection_receipt_id":RECEIPT,"model_selections_executed":True,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-preoutcome-selection-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
