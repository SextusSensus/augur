from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-668-outcome-blind-decision-selections.json";RECEIPT="ab994ed7094d48e2f26c3a501f6f5aaa9e4e4f5f4d7076310c5887ea98c720bd";EXPECTED={"vector_gated_hybrid":"22be996344dd247ac6f07bcf2344b66bdab3dfa1a0310e7b501faa75577efc99","scalar_gated_hybrid":"ca82f905fd6e2936f1d8f2979c41a0add07562ab5acaf3df4630db1e9c8591dc","ungated_hybrid":"a5bf8fef106b116eeb43ba273ca44fbcbc81902e029b0e4be69d37439df731ab","analytic_prior":"ef115a0e0c15cdc41958ca46b5b14b456115f4baec5e3ca68599d2a8f435e3b8","learned_only":"67521d0f3b1d0727394cd05bc4ed2ac08e6e21ae9d2bcac5ab78f84eca1ef8fe","persistence":"ef115a0e0c15cdc41958ca46b5b14b456115f4baec5e3ca68599d2a8f435e3b8","random_choice":"504a3e8fb4cd7c7d1cea75648985c55b0315e9d9cfd03a40d3950560807affa6"}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 before=sha(RESULT);result=json.loads(RESULT.read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("selection_receipt_is_exact",result["selection_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("selection_receipt_id");check("complete_selection_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("all_seven_selection_hashes_are_exact",result["selection_sha256"]==EXPECTED)
 check("population_shape_is_exact",result["scene_count"]==96 and result["candidate_count"]==16 and result["candidate_horizon"]==80)
 check("all_models_select_once_per_scene",all(len(values)==96 for values in result["selections"].values()))
 check("all_candidate_indices_are_in_range",all(0<=index<16 for values in result["selections"].values() for index in values))
 check("vector_selector_is_not_single_index",len(set(result["selections"]["vector_gated_hybrid"]))==2)
 check("learned_selector_is_noncollapsed",len(set(result["selections"]["learned_only"]))==10)
 check("random_choice_is_seed_modulo_sixteen",result["selections"]["random_choice"]==[(668516+index)%16 for index in range(96)])
 check("six_model_cost_certificates_are_complete",len(result["cost_certificates"])==6 and all(len(item["all_candidate_cost_sha256"])==64 for item in result["cost_certificates"].values()))
 check("selection_input_commitment_is_exact",result["decision_input_commitment"]=="a47c5716ef14069f0b881e66985a68d4d93a20bd823f05b70675f0150ca4c318")
 check("selection_precedes_oracle",result["selection_artifact_frozen_before_simulator_oracle"] and result["model_selections_executed"])
 check("decision_outcomes_remain_nonexistent",not result["decision_outcomes_materialized"] and not result["decision_outcomes_opened"])
 check("prediction_and_stress_targets_remain_closed",not result["prediction_heldout_targets_opened"] and not result["stress_targets_opened"])
 check("no_model_hardware_or_deployment_authority_exists",not any(result[n] for n in ("learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g11-") as directory:
  output=Path(directory)/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"select_feasible_robust_decisions.py"),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=120);check("full_reselection_is_byte_identical_and_source_result_immutable",run.returncode==0 and output.read_bytes()==RESULT.read_bytes() and before==sha(RESULT))
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.preoutcome-selection-evidence.v1","round":668,"gate":11,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"selection_receipt_id":RECEIPT,"model_selections_executed":True,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-preoutcome-selection-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
