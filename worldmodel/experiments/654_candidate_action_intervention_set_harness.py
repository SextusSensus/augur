from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.candidate_action_intervention_set import CandidateActionInterventionSetError,build_candidate_action_intervention_set
from src.nonlocal_tetrahedral_chain_contract import canonical
G1=ROOT/"data/round-654-continuous-set-embodied-decision-contract-evidence.json";DE=ROOT/"data/round-653-continuous-hybrid-reachability-contract-evidence.json";DC=ROOT/"specs/round653_gate1_continuous_hybrid_reachability_contract.json";POLICY=ROOT/"specs/round654_gate2_candidate_action_intervention_policy.json"
def build(policy=POLICY,g1=G1,de=DE,dc=DC):return build_candidate_action_intervention_set(g1,de,dc,policy)
def main()->int:
 before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (G1,DE,DC,POLICY)};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate1_and_round653_domain_lineage_self_verified",r["round_654_gate1_evidence_identity"]=="eb2843c793a80a8e841f62a3840adb9414fbf9a26f138daa950a56a6073e9904" and r["round_653_domain_evidence_identity"]=="fe992f84423ab503419096ebe56cf3b4c0fef0bd55959309e2be34eb8a970c47")
 ck("five_axis_continuous_initial_world_preserved",r["uncertainty_dimension"]==5 and all(len(x["initial_axes"])==5 for x in r["interventions"]))
 ck("initial_world_byte_identical_across_actions",len({canonical(x["initial_axes"]) for x in r["interventions"]})==1)
 ck("shared_initial_uncertainty_identity_exact",len({x["shared_initial_uncertainty_identity"] for x in r["interventions"]})==1 and r["interventions"][0]["shared_initial_uncertainty_identity"]==r["shared_initial_uncertainty_identity"])
 ck("three_ordered_candidate_interventions",r["candidate_action_count"]==3 and [x["action_id"] for x in r["interventions"]]==["reverse","hold","forward"])
 ck("action_symbols_and_intervention_ids_unique",len({x["action_noise_symbol"] for x in r["interventions"]})==3 and len({x["intervention_identity"] for x in r["interventions"]})==3)
 ck("dimensioned_action_envelopes_exact",[(x["action_envelope"]["lower"],x["action_envelope"]["upper"]) for x in r["interventions"]]==[(-.02,-.01),(0.,0.),(.01,.02)] and all(x["action_envelope"]["unit"]=="1" for x in r["interventions"]))
 exact=[(.96,1.01),(.98,1.02),(.99,1.04)];ck("outward_applied_gain_encloses_exact_minkowski_sum",all(x["applied_actuator_gain"]["lower"]<=lo and x["applied_actuator_gain"]["upper"]>=hi for x,(lo,hi) in zip(r["interventions"],exact)))
 ck("intervention_gain_bounds_monotone",all(r["interventions"][i]["applied_actuator_gain"][k]<r["interventions"][i+1]["applied_actuator_gain"][k] for i in range(2) for k in ("lower","upper")))
 ck("base_and_action_affine_dependencies_distinct",all(x["applied_actuator_gain"]["affine_coefficients"]=={"initial_actuator_gain":1.0,x["action_noise_symbol"]:1.0} for x in r["interventions"]))
 ck("only_action_symbol_differs_by_contract",r["causal_matching"]["only_action_symbol_may_differ"] and all(x["only_action_symbol_differs"] for x in r["interventions"]))
 contained=True
 for i in range(4096):
  gb=.98+.04*((i*2654435761%4096)/4095);af=((i*2246822519%4096)/4095)
  for x in r["interventions"]:
   a=x["action_envelope"];u=a["lower"]+(a["upper"]-a["lower"])*af;y=gb+u;b=x["applied_actuator_gain"];contained &= b["lower"]<=y<=b["upper"]
 ck("twelve_thousand_continuum_action_applications_enclosed",contained)
 ck("source_inputs_immutable",before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in before})
 ck("deterministic_intervention_receipt",build()["candidate_action_intervention_set_receipt_id"]==r["candidate_action_intervention_set_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm654-g2-") as t:
  td=Path(t);out=td/"nested/interventions.json";run=subprocess.run([sys.executable,str(ROOT/"build_candidate_action_intervention_set.py"),"--gate1",str(G1),"--domain-evidence",str(DE),"--domain-contract",str(DC),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cli=json.loads(out.read_text()) if out.is_file() else {};ck("zero_code_cli_reproduces_intervention_set",run.returncode==0 and cli.get("candidate_action_intervention_set_receipt_id")==r["candidate_action_intervention_set_receipt_id"])
  base=json.loads(POLICY.read_text());refused=[];muts=(lambda x:x["action_interventions"].pop(),lambda x:x["action_interventions"][0].__setitem__("noise_symbol","initial_actuator_gain"),lambda x:x["shared_initial_domain"].__setitem__("all_nonaction_symbols_shared",False),lambda x:x["affine_application"].__setitem__("rounding","nearest"),lambda x:x["causal_matching"].__setitem__("only_action_symbol_may_differ",False),lambda x:x["causal_matching"].__setitem__("cross_action_state_substitution","allow"),lambda x:x["claim_policy"].__setitem__("intervention_materialization_is_not_selection",False))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:build(p);refused.append(False)
   except (CandidateActionInterventionSetError,ValueError,OSError):refused.append(True)
  bad=json.loads(G1.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-g1.json";bp.write_bytes(canonical(bad))
  try:build(POLICY,bp);refused.append(False)
  except (CandidateActionInterventionSetError,ValueError,OSError):refused.append(True)
  ck("lineage_matching_rounding_and_claim_attacks_fail_closed",all(refused) and not any(r[k] for k in ("dynamics_executed","reachable_set_evaluation_executed","action_selection_executed","proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.candidate-action-intervention-set-evidence.v1","round":654,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate1_evidence_identity":r["round_654_gate1_evidence_identity"],"round_653_domain_evidence_identity":r["round_653_domain_evidence_identity"],"candidate_action_intervention_set_receipt_id":r["candidate_action_intervention_set_receipt_id"],"shared_initial_uncertainty_identity":r["shared_initial_uncertainty_identity"],"candidate_action_count":r["candidate_action_count"],"deterministic_continuum_application_count":4096*3,"dynamics_executed":False,"reachable_set_evaluation_executed":False,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-candidate-action-intervention-set-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
