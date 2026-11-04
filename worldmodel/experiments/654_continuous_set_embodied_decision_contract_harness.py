from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.continuous_set_embodied_decision_contract import ContinuousSetEmbodiedDecisionContractError,compile_continuous_set_embodied_decision_contract
from src.nonlocal_tetrahedral_chain_contract import canonical
SEAL=ROOT/"data/round-653-packaging-regression-seal-evidence.json";CONTRACT=ROOT/"specs/round654_gate1_continuous_set_embodied_decision_contract.json"
def compile_contract(path=CONTRACT,seal=SEAL):return compile_continuous_set_embodied_decision_contract(seal,path)
def main()->int:
 r=compile_contract();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("round653_seal_identity_and_authority_bound",r["round_653_seal_evidence_identity"]=="92f00ff100af24c955e1749689efa594d041dc6f1347279a522be693867deb67" and not r["physical_execution_authorized"])
 ck("fresh_canonical_si_interface_frozen",r["canonical_interface"]=={"input":"fresh_canonical_world_state_plus_candidate_action_envelopes","output":"proposal_or_abstention_with_reachable_consequence_certificate","state_sequence_must_increase":True,"units":"SI"})
 ck("three_dimensioned_candidate_actions_frozen",r["candidate_action_count"]==3 and [x["id"] for x in r["candidate_actions"]]==["reverse","hold","forward"] and all(x["command"]=="actuator_gain_delta" and x["unit"]=="1" for x in r["candidate_actions"]))
 ck("action_envelopes_have_expected_order",r["candidate_actions"][0]["upper"]<0 and r["candidate_actions"][1]["lower"]==r["candidate_actions"][1]["upper"]==0 and r["candidate_actions"][2]["lower"]>0)
 ck("shared_initial_uncertainty_required_per_action",all(x["shared_initial_uncertainty_required"] for x in r["intervention_obligations"]) and "shared_initial_uncertainty_identity" in r["required_per_action_evidence"])
 ck("complete_reachable_set_required_per_action",all(x["reachable_set_certificate_required"] for x in r["intervention_obligations"]) and "complete_continuous_reachable_set" in r["required_per_action_evidence"])
 ck("causal_attribution_required_per_action",all(x["causal_attribution_required"] for x in r["intervention_obligations"]) and "causal_consequence_attribution" in r["required_per_action_evidence"])
 ck("five_hard_physical_constraints_frozen",len(r["hard_constraints"])==5 and all(x["constraint_verdict_count_required"]==5 for x in r["intervention_obligations"]) and "nonpenetration" in r["hard_constraints"])
 ck("five_dimensionless_objective_terms_normalized",len(r["objective_terms"])==5 and r["absolute_objective_weight_sum"]==1.0 and all(x["unit"]=="1" for x in r["objective_terms"]))
 ck("robust_interval_minimax_margin_frozen",r["decision_rule"]["method"]=="robust_interval_minimax" and r["decision_rule"]["required_dominance_margin"]==0.01)
 ck("every_reachable_cell_must_be_admissible",r["decision_rule"]["all_reachable_cells_must_be_admissible"])
 ck("ambiguity_stale_state_and_budget_exhaustion_abstain",all(r["decision_rule"][k]=="abstain" for k in ("overlapping_or_unresolved_scores","missing_or_stale_state","budget_exhausted")))
 ck("contract_does_not_select_or_emit_proposal",not r["action_selection_executed"] and not r["reachable_set_evaluation_executed"] and not r["proposal_emitted"] and r["abstention_required_until_all_gates_certify"])
 ck("deterministic_contract_receipt",compile_contract()["continuous_set_embodied_decision_contract_receipt_id"]==r["continuous_set_embodied_decision_contract_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm654-g1-") as t:
  td=Path(t);out=td/"nested/plan.json";run=subprocess.run([sys.executable,str(ROOT/"build_continuous_set_embodied_decision_contract.py"),"--seal",str(SEAL),"--contract",str(CONTRACT),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cli=json.loads(out.read_text()) if out.is_file() else {};ck("zero_code_cli_materializes_identical_contract",run.returncode==0 and cli.get("continuous_set_embodied_decision_contract_receipt_id")==r["continuous_set_embodied_decision_contract_receipt_id"])
  base=json.loads(CONTRACT.read_text());refused=[];muts=(lambda x:x["candidate_actions"].pop(),lambda x:x["candidate_actions"][1].__setitem__("upper",0.1),lambda x:x["required_per_action_evidence"].remove("complete_continuous_reachable_set"),lambda x:x["hard_constraints"].remove("nonpenetration"),lambda x:x["objective_terms"][0].__setitem__("weight",0.1),lambda x:x["decision_rule"].__setitem__("overlapping_or_unresolved_scores","select"),lambda x:x["claim_policy"].__setitem__("proposal_is_not_dispatch",False),lambda x:x["modalities"].__setitem__("video_input",True),lambda x:x["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:compile_contract(p);refused.append(False)
   except (ContinuousSetEmbodiedDecisionContractError,ValueError,OSError):refused.append(True)
  bad=json.loads(SEAL.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-seal.json";bp.write_bytes(canonical(bad))
  try:compile_contract(CONTRACT,bp);refused.append(False)
  except (ContinuousSetEmbodiedDecisionContractError,ValueError,OSError):refused.append(True)
  ck("lineage_semantics_claim_modality_authority_attacks_fail_closed",all(refused) and r["claim_policy"]["contract_materialization_is_not_action_selection"] and r["claim_policy"]["proposal_is_not_dispatch"] and not any(r[k] for k in ("visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.continuous-set-embodied-decision-contract-evidence.v1","round":654,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_653_seal_evidence_identity":r["round_653_seal_evidence_identity"],"continuous_set_embodied_decision_contract_receipt_id":r["continuous_set_embodied_decision_contract_receipt_id"],"candidate_action_count":r["candidate_action_count"],"hard_constraint_count":len(r["hard_constraints"]),"objective_term_count":len(r["objective_terms"]),"action_selection_executed":False,"reachable_set_evaluation_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-continuous-set-embodied-decision-contract-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
