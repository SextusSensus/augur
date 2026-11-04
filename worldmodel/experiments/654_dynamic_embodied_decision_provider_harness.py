from __future__ import annotations
import copy,hashlib,json,math,random,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.dynamic_embodied_decision_provider import DynamicEmbodiedDecisionProviderError,compile_dynamic_embodied_decision
from src.nonlocal_tetrahedral_chain_contract import canonical
G8=ROOT/"data/round-654-observation-receding-horizon-revalidation-evidence.json";REQ=ROOT/"specs/round654_gate9_dynamic_embodied_decision_request.json";SOURCE=ROOT/"src/dynamic_embodied_decision_provider.py"
def run(req=REQ,g8=G8):return compile_dynamic_embodied_decision(g8,req)
def write(td,name,v):
 p=td/name
 try:p.write_bytes(canonical(v))
 except ValueError:p.write_text(json.dumps(v,allow_nan=True))
 return p
def main()->int:
 base=json.loads(REQ.read_text());r=run();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate8_lineage_and_changed_sequence_102_request_identity",r["round_654_gate8_evidence_identity"]=="8daba684c19c1a716ad9755c3f6c3582b3e791a6ce588a76bd4093d1b29e40cc" and r["status"]=="proposal_only" and r["zero_code_request_executed"] and r["state_sequence"]==102 and r["request_identity"]==hashlib.sha256(canonical(base)).hexdigest())
 ck("all_three_actions_receive_fresh_reachable_sets",r["candidate_action_count"]==3 and r["total_reachable_path_count"]==221 and all(x["created_cell_count"]>0 and x["path_count"]==len(x["paths"]) for x in r["action_certificates"]))
 ck("every_dynamic_path_has_complete_finite_three_step_state",all(len(p["states"])==3 and all(math.isfinite(v) for s in p["states"] for k in ("tangential_velocity_interval_m_s","slip_distance_interval_m","kinetic_energy_interval_j") for v in s[k]) for a in r["action_certificates"] for p in a["paths"]))
 ck("hard_constraints_are_universal_over_all_paths",r["dynamic_constraint_evaluation_executed"] and all(a["all_constraints_certified"] and all(p["constraint_certified"] for p in a["paths"]) for a in r["action_certificates"]))
 ck("interval_objectives_cover_every_path",r["dynamic_objective_evaluation_executed"] and all(a["cost_hull"][0]<=p["objective_cost_interval"][0]<=p["objective_cost_interval"][1]<=a["cost_hull"][1] for a in r["action_certificates"] for p in a["paths"]))
 ck("matched_nonhold_causal_consequences_are_explicit",len(r["causal_consequences"])==2 and {x["action_id"] for x in r["causal_consequences"]}=={"reverse","forward"} and all(x["reference_action_id"]=="hold" for x in r["causal_consequences"]))
 ck("robust_minimax_selects_hold_with_required_margin",r["dynamic_action_selection_executed"] and [x["action_id"] for x in r["robust_ranking"]]==["hold","forward","reverse"] and r["selected_action_id"]=="hold" and r["selection_margin"]>=.01)
 ck("fresh_proposal_binds_request_sequence_and_forbids_dispatch",r["proposal_emitted"] and r["proposal"]["state_sequence"]==102 and r["proposal"]["request_identity"]==r["request_identity"] and not r["proposal"]["dispatch_authorized"])
 before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory(prefix="wm654-g9-") as t:
  td=Path(t);narrow=copy.deepcopy(base);narrow["request_id"]="changed-narrower";narrow["state_sequence"]=103;narrow["previous_state_sequence"]=102;narrow["uncertainty_axes"]["actuator_gain"]=[.995,1.005];nr=run(write(td,"narrow.json",narrow));ck("second_changed_request_recomputes_without_source_edits",nr["status"]=="proposal_only" and nr["request_identity"]!=r["request_identity"] and nr["state_sequence"]==103 and hashlib.sha256(SOURCE.read_bytes()).hexdigest()==before)
  stale=copy.deepcopy(base);stale["decision_at_ns"]=2200000000;sr=run(write(td,"stale.json",stale));outside=copy.deepcopy(base);outside["uncertainty_axes"]["actuator_gain"]=[.97,1.01];ou=run(write(td,"outside.json",outside));ck("stale_and_outside_domain_requests_abstain",sr["abstention_reason"]=="stale_observation" and ou["abstention_reason"]=="request_outside_certified_uncertainty_domain" and not sr["proposal_emitted"] and not ou["proposal_emitted"])
  budget=copy.deepcopy(base);budget["maximum_cell_count_per_action"]=1;br=run(write(td,"budget.json",budget));margin=copy.deepcopy(base);margin["required_selection_margin"]=.3;mr=run(write(td,"margin.json",margin));weakmargin=copy.deepcopy(base);weakmargin["required_selection_margin"]=0.;wm=run(write(td,"weak-margin.json",weakmargin));ck("budget_insufficient_and_weakened_margin_requests_abstain",br["abstention_reason"]=="subdivision_budget_exhausted" and mr["abstention_reason"]=="insufficient_robust_selection_margin" and wm["abstention_reason"]=="request_outside_certified_execution_envelope")
  forbidden=[]
  for f in ("user_code","callback","network_url","image"):
   z=copy.deepcopy(base);z[f]="forbidden"
   try:run(write(td,f+".json",z));forbidden.append(False)
   except DynamicEmbodiedDecisionProviderError:forbidden.append(True)
  ck("code_callback_network_and_visual_fields_are_rejected",all(forbidden))
  out=td/"nested/result.json";cli=subprocess.run([sys.executable,str(ROOT/"run_dynamic_embodied_decision_provider.py"),"--gate8",str(G8),"--request",str(REQ),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cv=json.loads(out.read_text()) if out.is_file() else {};ck("deterministic_zero_code_cli_matches_direct_provider",cli.returncode==0 and cv.get("dynamic_embodied_decision_receipt_id")==r["dynamic_embodied_decision_receipt_id"]==run()["dynamic_embodied_decision_receipt_id"])
  attacks=[]
  for i,mut in enumerate((lambda z:z.__setitem__("round_654_gate8_evidence_identity","0"*64),lambda z:z.__setitem__("step_duration_s",float("nan")),lambda z:z["modalities"].__setitem__("image_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))):
   z=copy.deepcopy(base);mut(z)
   try:run(write(td,f"attack-{i}.json",z));attacks.append(False)
   except (DynamicEmbodiedDecisionProviderError,ValueError,OSError):attacks.append(True)
  bad=json.loads(G8.read_text());bad["evidence_identity"]="0"*64
  try:run(REQ,write(td,"bad-g8.json",bad));attacks.append(False)
  except (DynamicEmbodiedDecisionProviderError,ValueError,OSError):attacks.append(True)
  ck("lineage_margin_nonfinite_modality_and_authority_attacks_fail_closed",all(attacks))
 rng=random.Random(65409);oracle=True
 for _ in range(2048):
  gain=rng.uniform(.99,1.01);dv=rng.uniform(-1e-4,1e-4)
  for a in r["action_certificates"]:
   delta={"reverse":rng.uniform(-.02,-.01),"hold":0.,"forward":rng.uniform(.01,.02)}[a["action_id"]];g=gain+delta;mode="stick" if g<=.9824227496641291*(1+dv) else "slide_contact_0";matches=[p for p in a["paths"] if p["source_bounds"]["actuator_gain"][0]<=g<=p["source_bounds"]["actuator_gain"][1] and p["source_bounds"]["rigid_normal_velocity_offset_m_s"][0]<=dv<=p["source_bounds"]["rigid_normal_velocity_offset_m_s"][1] and p["mode"]==mode and p["states"][-1]["tangential_velocity_interval_m_s"][0]<= (0. if mode=="stick" else .44*g-.06) <=p["states"][-1]["tangential_velocity_interval_m_s"][1]];oracle &= bool(matches)
 ck("2048_matched_changed_state_action_oracles_are_enclosed",oracle)
 ck("provider_is_nonvisual_confined_untrained_and_nondispatching",not any(r[k] for k in ("visual_processing_performed","network_access_performed","callback_or_user_code_executed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.dynamic-embodied-decision-provider-evidence.v1","round":654,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate8_evidence_identity":r["round_654_gate8_evidence_identity"],"dynamic_embodied_decision_receipt_id":r["dynamic_embodied_decision_receipt_id"],"default_state_sequence":r["state_sequence"],"default_reachable_path_count":r["total_reachable_path_count"],"default_selected_action_id":r["selected_action_id"],"changed_certified_request_count":2,"abstention_case_count":4,"deterministic_matched_sample_count":2048,"zero_code_request_executed":True,"dynamic_reachability_executed":True,"dynamic_constraint_evaluation_executed":True,"dynamic_objective_evaluation_executed":True,"dynamic_action_selection_executed":True,"proposal_emitted":True,"proposal_only":True,"repository_fixture_only":True,"visual_processing_performed":False,"network_access_performed":False,"callback_or_user_code_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-dynamic-embodied-decision-provider-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
