from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.observation_receding_horizon_revalidation import ObservationRecedingHorizonRevalidationError,compile_observation_receding_horizon_revalidation
from src.nonlocal_tetrahedral_chain_contract import canonical
G7=ROOT/"data/round-654-robust-interval-minimax-selection-evidence.json";SEL=ROOT/"data/round-654-robust-interval-minimax-selection-certificate.json";G6=ROOT/"data/round-654-interval-physical-action-objective-evidence.json";OBJ=ROOT/"data/round-654-interval-physical-action-objective-certificate.json";CON=ROOT/"data/round-654-terminal-reachable-cell-constraint-certificate.json";G7P=ROOT/"specs/round654_gate7_robust_interval_minimax_selection_policy.json";INT=ROOT/"data/round-654-candidate-action-intervention-set.json";REQ=ROOT/"specs/round654_gate8_observation_receding_horizon_revalidation.json"
def build(req=REQ,g7=G7,sel=SEL,inter=INT):return compile_observation_receding_horizon_revalidation(g7,sel,G6,OBJ,CON,G7P,inter,req)
def main()->int:
 inputs=(G7,SEL,G6,OBJ,CON,G7P,INT,REQ);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate7_evidence_and_selection_receipts_are_recomputed",r["round_654_gate7_evidence_identity"]=="9052228342464c2c064025e436a4711a4c9601977cefc4c59613b10ab77330d6" and r["round_654_gate7_selection_receipt_id"]=="506156627fe13456d556880f584fb5b9dfd5e67aeff045e960dd9244273c189a")
 ck("intervention_state_lineage_is_recomputed",r["candidate_action_intervention_set_receipt_id"]=="477d24d87fa120c5acc52fa536048fad2437d89e997e45411af34ec62bbe94a8")
 ck("new_sequence_invalidates_previous_selection",r["previous_selection_invalidated"] and r["proposal"]["state_sequence"]==101)
 ck("fresh_observation_age_is_within_frozen_limit",r["observation_freshness_verdict"]=="fresh" and r["observation_age_ns"]==50000000)
 ck("complete_selection_certificate_is_recomputed",r["recomputed_selection_receipt_id"]==r["round_654_gate7_selection_receipt_id"])
 ck("forward_selection_remains_eligible_and_unchanged",r["proposal"]["selected_action_id"]=="forward" and r["proposal"]["action_envelope"]["lower"]==.01 and r["proposal"]["action_envelope"]["upper"]==.02)
 ck("proposal_binds_exact_fresh_state_identity",r["proposal"]["state_identity"]=="114f86872e79cd5034de5d6b877a53dbd07c762c673f4c53179b36f3561b92c7")
 ck("revalidated_result_is_proposal_only_without_dispatch",r["proposal_emitted"] and r["proposal_only"] and not r["proposal"]["dispatch_authorized"] and not r["hardware_dispatch_performed"])
 with tempfile.TemporaryDirectory(prefix="wm654-g8-") as t:
  td=Path(t);base=json.loads(REQ.read_text())
  def probe(name,mut):
   z=copy.deepcopy(base);mut(z);p=td/f"{name}.json";p.write_bytes(canonical(z));return build(req=p)
  duplicate=probe("duplicate",lambda z:z["fresh_observation"].__setitem__("state_sequence",100));regressed=probe("regressed",lambda z:z["fresh_observation"].__setitem__("state_sequence",99));ck("duplicate_and_regressed_sequences_abstain",duplicate["status"]=="abstain" and duplicate["observation_freshness_reason"]=="duplicate_or_regressed_sequence" and not duplicate["proposal_emitted"] and regressed["status"]=="abstain" and regressed["proposal"] is None)
  stale=probe("stale",lambda z:z["fresh_observation"].__setitem__("decision_at_ns",1100000001));ck("over_age_observation_abstains",stale["observation_freshness_reason"]=="stale_observation" and stale["recomputed_selection_receipt_id"] is None)
  future=probe("future",lambda z:z["fresh_observation"].__setitem__("decision_at_ns",999999999));ck("future_timestamp_abstains",future["observation_freshness_reason"]=="future_timestamp" and not future["action_selection_revalidated"])
  changed=probe("changed",lambda z:z["fresh_observation"]["uncertainty_axes"][-1].__setitem__("lower",.99));ck("unsupported_changed_state_abstains_instead_of_reusing_selection",changed["observation_freshness_reason"]=="state_identity_mismatch" and not changed["proposal_emitted"])
  out=td/"nested/result.json";run=subprocess.run([sys.executable,str(ROOT/"build_observation_receding_horizon_revalidation.py"),"--gate7",str(G7),"--selection",str(SEL),"--gate6",str(G6),"--objectives",str(OBJ),"--constraints",str(CON),"--gate7-policy",str(G7P),"--interventions",str(INT),"--request",str(REQ),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};ck("cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli.get("observation_receding_horizon_revalidation_receipt_id")==r["observation_receding_horizon_revalidation_receipt_id"] and build()["observation_receding_horizon_revalidation_receipt_id"]==r["observation_receding_horizon_revalidation_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  refused=[]
  for name,path,key in (("selection",SEL,"selected_action_id"),("intervention",INT,"shared_initial_uncertainty_identity")):
   z=json.loads(path.read_text());z[key]="tampered";p=td/f"{name}-tamper.json";p.write_bytes(canonical(z))
   try:build(sel=p) if name=="selection" else build(inter=p);refused.append(False)
   except (ObservationRecedingHorizonRevalidationError,ValueError,OSError):refused.append(True)
  ck("stale_receipt_selection_and_state_lineage_tampering_is_refused",all(refused))
  refused=[]
  for i,mut in enumerate((lambda z:z["freshness_policy"].__setitem__("maximum_observation_age_ns",200000000),lambda z:z["revalidation_policy"].__setitem__("previous_selection_invalidated_on_new_observation",False),lambda z:z["revalidation_policy"].__setitem__("proposal_contains_no_dispatch_authority",False),lambda z:z["claim_policy"].__setitem__("revalidation_is_not_dispatch",False))):
   z=copy.deepcopy(base);mut(z);p=td/f"policy-{i}.json";p.write_bytes(canonical(z))
   try:build(req=p);refused.append(False)
   except (ObservationRecedingHorizonRevalidationError,ValueError,OSError):refused.append(True)
  ck("freshness_revalidation_and_authority_policy_attacks_fail_closed",all(refused))
 ck("training_safety_deployment_and_execution_authority_remain_false",not any(r[k] for k in ("visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.observation-receding-horizon-revalidation-evidence.v1","round":654,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate7_evidence_identity":r["round_654_gate7_evidence_identity"],"round_654_gate7_selection_receipt_id":r["round_654_gate7_selection_receipt_id"],"observation_receding_horizon_revalidation_receipt_id":r["observation_receding_horizon_revalidation_receipt_id"],"fresh_state_sequence":r["proposal"]["state_sequence"],"selected_action_id":r["proposal"]["selected_action_id"],"proposal_emitted":True,"proposal_only":True,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-observation-receding-horizon-revalidation-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
