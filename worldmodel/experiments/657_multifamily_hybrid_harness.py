from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multifamily_hybrid_compiler import MultifamilyHybridError,compile_multifamily_hybrid
from src.variable_scene_reasoning_contract import canonical
G5=ROOT/"data/round-657-constraint-jacobian-evidence.json";INTERVAL=ROOT/"data/round-657-interval-evaluation.json";POLICY=ROOT/"specs/round657_gate6_multifamily_hybrid_policy.json";LAWS=ROOT/"examples/round657_physical_law_compiler/seven-family-typed-laws.json";BINDINGS=ROOT/"examples/round657_physical_law_compiler/interval-bindings.json";REQUEST=ROOT/"examples/round657_physical_law_compiler/multifamily-hybrid-request.json"
def build(g5=G5,interval=INTERVAL,policy=POLICY,laws=LAWS,bindings=BINDINGS,request=REQUEST,frozen=True):return compile_multifamily_hybrid(g5,interval,policy,laws,bindings,request,enforce_frozen_inputs=frozen)
def main():
 inputs=(G5,INTERVAL,POLICY,LAWS,BINDINGS,REQUEST);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();rows={x["operator_family"]:x for x in r["operator_certificates"]};checks=[]
 def check(n,p):checks.append({"name":n,"passed":bool(p)})
 check("gate5_constraint_evidence_is_exact_and_self_verified",r["round_657_gate5_evidence_identity"]=="c3c2de7128184e339fe088092bd8cd423ff0030509dbc52776ea75583b045a6c" and r["round_657_gate5_receipt_id"]=="4503fd99df20532446bf333b79861f808eea9454118326adde2b8cf30a66a374")
 check("gate3_interval_result_is_exact_and_self_verified",r["round_657_gate3_interval_receipt_id"]=="b1dc5b333c09b6018e5751f17e1d806448a43f7f69579a003a86bb61c11d3997")
 check("all_four_required_operator_families_are_compiled",r["operator_family_count"]==4 and set(rows)=={"constitutive","contact","actuation","hybrid_guard_reset"})
 damping=rows["constitutive"];check("negative_damping_structure_opposes_velocity_and_is_passive",damping["damping_opposes_velocity"] and damping["passivity_certified"] and damping["dissipation_power_interval"][1]<0)
 check("damping_force_intervals_preserve_signed_world_vector_enclosure",damping["output_interval"][0][0]<=-.18<=damping["output_interval"][0][1] and damping["output_interval"][1][1]<0 and damping["output_interval"][2][0]<=-.12<=damping["output_interval"][2][1])
 contact=rows["contact"];check("uncertain_contact_guard_retains_contact_and_separated_modes",contact["guard_disposition"]=="unresolved" and contact["retained_modes"]==["contact","separated"] and contact["gap_interval"][0]<0<contact["gap_interval"][1])
 act=rows["actuation"];check("actuation_is_componentwise_bounded_in_declared_robot_basis",act["componentwise_limits_certified"] and act["frame"]=="robot_base" and act["component_order"]==["fx","fy","fz"])
 hybrid=rows["hybrid_guard_reset"];check("newton_restitution_reset_maps_closing_to_separating_velocity",hybrid["pre_state_interval"]==[-1.2,-.8] and hybrid["post_state_interval"][0]>0 and hybrid["post_state_interval"][0]<=.16 and hybrid["post_state_interval"][1]>=.36)
 check("unresolved_guard_retains_no_event_and_impact_reset_branches",hybrid["all_admissible_modes_retained"] and {x["branch_id"] for x in hybrid["retained_branches"]}=={"impact_reset","no_event"} and r["unresolved_modes_retained"])
 check("operator_and_complete_receipt_identities_are_canonical",all(x["operator_certificate_id"]==hashlib.sha256(canonical({k:v for k,v in x.items() if k!="operator_certificate_id"})).hexdigest() for x in rows.values()) and r["multifamily_hybrid_receipt_id"]==hashlib.sha256(canonical({k:v for k,v in r.items() if k!="multifamily_hybrid_receipt_id"})).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm657-g6-") as temporary:
  d=Path(temporary);out=d/"nested/result.json";cmd=[sys.executable,str(ROOT/"build_multifamily_hybrid_operators.py"),"--gate5-evidence",str(G5),"--interval-result",str(INTERVAL),"--policy",str(POLICY),"--laws",str(LAWS),"--bindings",str(BINDINGS),"--request",str(REQUEST),"--output",str(out)];run=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};laws=json.loads(LAWS.read_text());laws["laws"].reverse();[x["nodes"].reverse() for x in laws["laws"]];path=d/"reordered.json";path.write_bytes(canonical(laws));rr=build(laws=path,frozen=False)
  check("zero_code_cli_repetition_and_storage_order_are_deterministic",run.returncode==0 and cli.get("multifamily_hybrid_receipt_id")==r["multifamily_hybrid_receipt_id"]==build()["multifamily_hybrid_receipt_id"]==rr["multifamily_hybrid_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  laws=json.loads(LAWS.read_text());laws["laws"][2]["nodes"][3]["operator"]="absolute_value";path=d/"bad-sign.json";path.write_bytes(canonical(laws))
  try:build(laws=path,frozen=False);bad=False
  except (ValueError,KeyError,TypeError):bad=True
  check("constitutive_sign_attack_fails_closed",bad)
  b=json.loads(BINDINGS.read_text());b["parameter_intervals"]["damping"]=[-.6,-.4];path=d/"negative-damping.json";path.write_bytes(canonical(b))
  try:build(bindings=path,frozen=False);bad=False
  except (ValueError,KeyError,TypeError):bad=True
  check("positive_dissipation_attack_fails_closed",bad)
  b=json.loads(BINDINGS.read_text());b["parameter_intervals"]["force_limit"]=[[1,1],[1,1],[1,1]];path=d/"small-limit.json";path.write_bytes(canonical(b))
  try:build(bindings=path,frozen=False);bad=False
  except (ValueError,KeyError,TypeError):bad=True
  check("actuation_limit_attack_fails_closed",bad)
  base=json.loads(REQUEST.read_text());refused=[]
  mutations=(lambda x:x["hybrid_reset"].__setitem__("restitution_interval",[-.1,.2]),lambda x:x["hybrid_reset"].__setitem__("pre_state_interval",[-.1,.1]),lambda x:x["hybrid_reset"].__setitem__("state_dimension_vector",[0]*7),lambda x:x.__setitem__("expected_retained_branches",["impact_reset"]))
  for i,mutation in enumerate(mutations):
   q=copy.deepcopy(base);mutation(q);path=d/f"hybrid-{i}.json";path.write_bytes(canonical(q))
   try:build(request=path,frozen=False);refused.append(False)
   except (ValueError,KeyError,TypeError):refused.append(True)
  interval=json.loads(INTERVAL.read_text());interval["interval_evaluation_receipt_id"]="0"*64;path=d/"bad-interval.json";path.write_bytes(canonical(interval))
  try:build(interval=path,frozen=False);refused.append(False)
  except (ValueError,KeyError,TypeError):refused.append(True)
  g=json.loads(G5.read_text());g["evidence_identity"]="0"*64;path=d/"bad-g5.json";path.write_bytes(canonical(g))
  try:build(g5=path,frozen=False);refused.append(False)
  except (ValueError,KeyError,TypeError):refused.append(True)
  check("restitution_closing_dimension_branch_interval_and_lineage_attacks_fail_closed",all(refused))
 check("multifamily_compilation_has_no_training_dispatch_or_physical_authority",all(r[x] for x in ("constitutive_compiled","contact_compiled","actuation_compiled","hybrid_guard_reset_compiled","certified_multifamily_operators_emitted")) and not any(r[x] for x in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round657.multifamily-hybrid-evidence.v1","round":657,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_657_gate5_evidence_identity":r["round_657_gate5_evidence_identity"],"round_657_gate5_receipt_id":r["round_657_gate5_receipt_id"],"multifamily_hybrid_receipt_id":r["multifamily_hybrid_receipt_id"],"operator_family_count":4,"retained_hybrid_branch_count":len(hybrid["retained_branches"]),"constitutive_compiled":True,"contact_compiled":True,"actuation_compiled":True,"hybrid_guard_reset_compiled":True,"certified_multifamily_operators_emitted":True,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-657-multifamily-hybrid-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
