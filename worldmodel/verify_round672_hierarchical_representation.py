from __future__ import annotations
import hashlib,json,tempfile
from pathlib import Path
from src.round672_hierarchical_representation import Round672HierarchicalRepresentationError,decode_franka_lift,decode_ur10,encode_franka_lift,encode_ur10,execute,materialize
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;POLICY=ROOT/"specs/round672_gate3_hierarchical_representation_contract.json";RESULT=ROOT/"data/round-672-hierarchical-representation.json";EVIDENCE=ROOT/"data/round-672-hierarchical-representation-evidence.json"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def main():
 p=json.loads(POLICY.read_text());r=json.loads(RESULT.read_text());original=sha(RESULT);checks=[]
 def c(name,value):checks.append({"name":name,"passed":bool(value)})
 c("certificate_is_content_addressed",valid(r,"hierarchical_representation_receipt_id"))
 c("gate2_lineage_is_exact",r["gate2_evidence_identity"]==p["predecessor"]["evidence_identity"] and sha(ROOT/p["predecessor"]["path"])==p["predecessor"]["sha256"])
 retained=p["retained_representation"]
 c("round671_carrier_is_exact_and_demoted",sha(ROOT/retained["policy_path"])==retained["policy_sha256"] and sha(ROOT/retained["certificate_path"])==retained["certificate_sha256"] and sha(ROOT/retained["evidence_path"])==retained["evidence_sha256"] and retained["flat_descriptor_transfer_claim"] is False)
 mathc=p["mathematical_contract"]
 c("shared_native_equations_are_explicit",set(mathc)=={"native_carrier","body_encoding","task_conditioning","shared_dynamics","native_decoding","support_fit","carrier_reversibility","masked_objective"})
 carrier=p["lossless_carrier"]
 c("carrier_capacity_masks_and_roundtrip_are_frozen",carrier["state_capacity"]==32 and carrier["action_capacity"]==16 and carrier["goal_capacity"]==16 and carrier["contact_capacity"]==16 and carrier["history_capacity"]==5 and carrier["native_round_trip_exact"] and all(carrier[x] for x in ("masked_values_excluded_from_attention","masked_values_excluded_from_normalization","masked_targets_excluded_from_loss")))
 latent=p["shared_latent"]
 c("latent_is_relational_not_native_slots",latent["shared_core_may_not_read_native_slot_index"] and latent["body_and_task_identity_enter_only_through_adapters"] and latent["latent_coordinates_are_not_declared_physical_units"] and len(latent["relational_edges"])==8)
 interfaces=p["adapter_interfaces"]
 c("shared_body_task_and_support_parameters_are_separate",[interfaces[x] for x in ("shared_parameters","body_parameters","task_parameters","normalization_parameters","delay_parameters")]==["theta","phi_b","psi_tau","n_b","d_b"])
 norm=p["normalization_contract"]
 c("normalization_is_support_only_and_fail_explicit",not(set(norm["fit_roles"])&set(norm["forbidden_fit_roles"])) and norm["target_derived_normalization_forbidden"] and norm["unfit_state"]=="identity_with_unqualified_flag")
 delay=p["delay_contract"]
 c("controller_delay_is_support_only_per_body",delay["support_only_candidate_delays"]==[0,1,2,3,4,5] and delay["per_body_and_action_group"] and delay["protected_target_fit_forbidden"])
 c("goal_contract_blocks_future_leakage",p["goal_contract"]["persistent_until_replaced"] and p["goal_contract"]["goal_may_not_be_inferred_from_future_state"] and p["goal_contract"]["exact_copy_quantities_excluded_from_dynamics_loss"])
 c("contact_unknown_is_not_no_contact",p["contact_contract"]["missing_contact_is_unknown_not_no_contact"] and p["contact_contract"]["continuous_force_mask_independent_from_mode_mask"] and p["contact_contract"]["mode_topology"]=="categorical")
 u=p["ur10_adapter"]
 c("ur10_schema_and_target_partition_are_exact",len(u["state_order"])==25 and len(u["action_order"])==6 and u["target_state_indices"]==list(range(12)) and u["exact_copy_state_indices"]==list(range(12,19)) and r["ur10_predicted_target_dimension"]==12)
 state=[0.1*i for i in range(12)]+[0.4,-0.1,0.5,1.0,0.0,0.0,0.0]+[0.02*i for i in range(6)];action=[-0.03*i for i in range(6)];encoded=encode_ur10(p,state,action);decoded=decode_ur10(encoded)
 c("ur10_lossless_carrier_round_trips_exactly",decoded["state"]==state and decoded["action"]==action and len(encoded["state_values"])==32 and len(encoded["action_values"])==16)
 c("ur10_padding_is_zero_masked_and_typed",all(x==0 for x in encoded["state_values"][25:]+encoded["action_values"][6:]) and not any(encoded["state_valid_mask"][25:]+encoded["action_valid_mask"][6:]) and all(x["quantity"]=="padding" for x in encoded["state_descriptors"][25:]+encoded["action_descriptors"][6:]))
 franka_state=[0.01*i for i in range(32)];franka_action=[0.02*i for i in range(7)]+[1.0];franka_encoded=encode_franka_lift(p,franka_state,franka_action);franka_decoded=decode_franka_lift(franka_encoded)
 c("franka_lift_schema_and_carrier_round_trip_exactly",r["franka_lift_native_state_dimension"]==32 and r["franka_lift_native_action_dimension"]==8 and r["franka_lift_predicted_target_dimension"]==21 and franka_decoded["state"]==franka_state and franka_decoded["action"]==franka_action and all(x==0 for x in franka_encoded["action_values"][8:]))
 bad_quat=False
 try:encode_ur10(p,state[:15]+[2.0,0.0,0.0,0.0]+state[19:],action)
 except Round672HierarchicalRepresentationError:bad_quat=True
 c("nonunit_goal_quaternion_fails_closed",bad_quat)
 tampered=dict(encoded);tampered["state_values"]=list(tampered["state_values"]);tampered["state_values"][-1]=1.0;tampered["carrier_receipt_id"]=hashlib.sha256(canonical({k:v for k,v in tampered.items() if k!="carrier_receipt_id"})).hexdigest();padding=False
 try:decode_ur10(tampered)
 except Round672HierarchicalRepresentationError:padding=True
 c("masked_padding_tamper_fails_closed",padding)
 widow=p["widowx_support_adapter"]
 c("widowx_remains_provisional_and_support_only",widow["training_eligibility"]=="support_only_pending_semantic_manifest" and widow["fail_closed_if_semantics_unresolved"] and "shared_core" in widow["forbidden_fit"] and len(widow["unresolved"])==4)
 c("no_fit_targets_training_or_authority",all(r[x] is False for x in ("normalization_fitted","delay_fitted","targets_created","targets_opened","model_inference_performed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")) and r["progress_percent"]==97.34)
 second=False
 try:execute(ROOT,POLICY,RESULT)
 except Round672HierarchicalRepresentationError as exc:second=str(exc)=="Round 672 Gate 3 already exists"
 c("second_execution_fails_without_mutation",second and sha(RESULT)==original)
 mutation=False
 with tempfile.TemporaryDirectory() as td:
  bad=dict(p);bad["shared_latent"]=dict(bad["shared_latent"]);bad["shared_latent"]["shared_core_may_not_read_native_slot_index"]=False;bp=Path(td)/"policy.json";bo=Path(td)/"result.json";bp.write_text(json.dumps(bad))
  try:execute(ROOT,bp,bo)
  except Round672HierarchicalRepresentationError:mutation=not bo.exists()
 c("native_slot_leakage_mutation_fails_before_output",mutation)
 evidence={"schema":"worldmodel.round672.hierarchical-representation-evidence.v1","round":672,"gate":3,"status":"pass" if all(x["passed"] for x in checks) else "fail","gate2_evidence_identity":r["gate2_evidence_identity"],"certificate_receipt_id":r["hierarchical_representation_receipt_id"],"result_sha256":original,"policy_sha256":sha(POLICY),"implementation_sha256":sha(ROOT/"src/round672_hierarchical_representation.py"),"cli_sha256":sha(ROOT/"build_round672_hierarchical_representation.py"),"checks":checks,"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"progress_percent":97.34,"targets_created":False,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2));return 0 if evidence["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
