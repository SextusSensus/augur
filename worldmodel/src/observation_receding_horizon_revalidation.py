from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.robust_interval_minimax_selection import compile_robust_interval_minimax_selection
G7_ID="9052228342464c2c064025e436a4711a4c9601977cefc4c59613b10ab77330d6";G7_RECEIPT="506156627fe13456d556880f584fb5b9dfd5e67aeff045e960dd9244273c189a";STATE_ID="114f86872e79cd5034de5d6b877a53dbd07c762c673f4c53179b36f3561b92c7";INTERVENTION_RECEIPT="477d24d87fa120c5acc52fa536048fad2437d89e997e45411af34ec62bbe94a8"
class ObservationRecedingHorizonRevalidationError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text());
 if not isinstance(v,dict):raise ObservationRecedingHorizonRevalidationError("JSON root differs")
 return v
def _artifact(p,schema,key,receipt):
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=receipt or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise ObservationRecedingHorizonRevalidationError("artifact differs")
 return v
def _evidence(p):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round654.robust-interval-minimax-selection-evidence.v1" or v.get("gate")!=7 or v.get("status")!="pass" or stored!=G7_ID or stored!=hashlib.sha256(canonical(u)).hexdigest():raise ObservationRecedingHorizonRevalidationError("Gate 7 evidence differs")
 return v
def _expected_axes():return [{"lower":-2e-7,"name":"rigid_center_x_offset_m","unit":"m","upper":2e-7},{"lower":-2e-7,"name":"rigid_center_y_offset_m","unit":"m","upper":2e-7},{"lower":-5e-9,"name":"rigid_center_z_offset_m","unit":"m","upper":5e-9},{"lower":-.0002,"name":"rigid_normal_velocity_offset_m_s","unit":"m/s","upper":.0002},{"lower":.98,"name":"actuator_gain","unit":"1","upper":1.02}]
def _validate_request(q):
 if set(q)!={"schema","request_id","round_654_gate7_evidence_identity","round_654_gate7_selection_receipt_id","expected_shared_initial_uncertainty_identity","previous_decision","fresh_observation","freshness_policy","revalidation_policy","claim_policy"} or q.get("schema")!="worldmodel.observation-receding-horizon-revalidation.v1" or q.get("request_id")!="round654-fresh-observation-selection-revalidation" or q.get("round_654_gate7_evidence_identity")!=G7_ID or q.get("round_654_gate7_selection_receipt_id")!=G7_RECEIPT or q.get("expected_shared_initial_uncertainty_identity")!=STATE_ID:raise ObservationRecedingHorizonRevalidationError("request identity differs")
 expected_f={"state_sequence_must_strictly_increase":True,"maximum_observation_age_ns":100000000,"future_timestamp":"abstain","duplicate_or_regressed_sequence":"abstain","state_identity_mismatch":"abstain"};expected_r={"previous_selection_invalidated_on_new_observation":True,"selection_certificate_must_be_recomputed_and_receipt_equal":True,"selected_action_must_remain_eligible_and_unchanged":True,"proposal_contains_no_dispatch_authority":True}
 if q.get("freshness_policy")!=expected_f or q.get("revalidation_policy")!=expected_r or q.get("claim_policy")!={"revalidation_is_not_dispatch":True,"bounded_fixture_only":True}:raise ObservationRecedingHorizonRevalidationError("revalidation policy differs")
def _freshness(q,actual_state_id):
 old=q["previous_decision"];obs=q["fresh_observation"];age=obs.get("decision_at_ns",0)-obs.get("observed_at_ns",0)
 if not all(isinstance(obs.get(k),int) and not isinstance(obs.get(k),bool) for k in ("state_sequence","observed_at_ns","decision_at_ns")):return "abstain","invalid_observation_scalar",age
 if obs["state_sequence"]<=old.get("state_sequence",-1):return "abstain","duplicate_or_regressed_sequence",age
 if age<0:return "abstain","future_timestamp",age
 if age>q["freshness_policy"]["maximum_observation_age_ns"]:return "abstain","stale_observation",age
 if obs.get("uncertainty_axes")!=_expected_axes() or actual_state_id!=STATE_ID:return "abstain","state_identity_mismatch",age
 return "fresh","fresh_supported_observation",age
def compile_observation_receding_horizon_revalidation(g7e_path:Path,selection_path:Path,g6e_path:Path,objectives_path:Path,constraints_path:Path,g7policy_path:Path,interventions_path:Path,request_path:Path)->dict[str,Any]:
 ev=_evidence(g7e_path);sel=_artifact(selection_path,"worldmodel.robust-interval-minimax-selection-certificate.v1","robust_interval_minimax_selection_receipt_id",G7_RECEIPT);inter=_artifact(interventions_path,"worldmodel.candidate-action-intervention-set.v1","candidate_action_intervention_set_receipt_id",INTERVENTION_RECEIPT);q=_load(request_path);_validate_request(q)
 if ev.get("robust_interval_minimax_selection_receipt_id")!=G7_RECEIPT or sel.get("selected_action_id")!=q["previous_decision"].get("selected_action_id") or inter.get("shared_initial_uncertainty_identity")!=STATE_ID:raise ObservationRecedingHorizonRevalidationError("selection lineage differs")
 verdict,reason,age=_freshness(q,hashlib.sha256(canonical(q["fresh_observation"].get("uncertainty_axes"))).hexdigest())
 recomputed=None
 if verdict=="fresh":
  recomputed=compile_robust_interval_minimax_selection(g6e_path,objectives_path,constraints_path,g7policy_path)
  if recomputed["robust_interval_minimax_selection_receipt_id"]!=G7_RECEIPT or recomputed["selected_action_id"] not in [x["action_id"] for x in inter["interventions"]] or recomputed["selected_action_id"]!=sel["selected_action_id"]:raise ObservationRecedingHorizonRevalidationError("fresh recomputation differs")
 proposal={"state_sequence":q["fresh_observation"]["state_sequence"],"state_identity":STATE_ID,"selected_action_id":sel["selected_action_id"],"action_envelope":next(x["action_envelope"] for x in inter["interventions"] if x["action_id"]==sel["selected_action_id"]),"selection_receipt_id":G7_RECEIPT,"dispatch_authorized":False} if verdict=="fresh" else None
 out={"schema":"worldmodel.observation-receding-horizon-revalidation-certificate.v1","status":"fresh_selection_revalidated_proposal_only" if proposal else "abstain","round_654_gate7_evidence_identity":ev["evidence_identity"],"round_654_gate7_selection_receipt_id":sel["robust_interval_minimax_selection_receipt_id"],"candidate_action_intervention_set_receipt_id":inter["candidate_action_intervention_set_receipt_id"],"previous_selection_invalidated":True,"observation_freshness_verdict":verdict,"observation_freshness_reason":reason,"observation_age_ns":age,"recomputed_selection_receipt_id":recomputed["robust_interval_minimax_selection_receipt_id"] if recomputed else None,"proposal":proposal,"action_selection_revalidated":bool(proposal),"proposal_emitted":bool(proposal),"proposal_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["observation_receding_horizon_revalidation_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
