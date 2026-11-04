from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.constraint_jacobian_compiler import ConstraintJacobianError,compile_constraint_jacobians
from src.variable_scene_reasoning_contract import canonical
G4=ROOT/"data/round-657-energy-derivative-evidence.json";POLICY=ROOT/"specs/round657_gate5_constraint_jacobian_policy.json";LAWS=ROOT/"examples/round657_physical_law_compiler/seven-family-typed-laws.json";BINDINGS=ROOT/"examples/round657_physical_law_compiler/interval-bindings.json";REQUEST=ROOT/"examples/round657_physical_law_compiler/constraint-jacobian-request.json"
def build(g4=G4,policy=POLICY,laws=LAWS,bindings=BINDINGS,request=REQUEST,frozen=True):return compile_constraint_jacobians(g4,policy,laws,bindings,request,enforce_frozen_inputs=frozen)
def contains(i,x):return i[0]<=x<=i[1]
def main()->int:
 inputs=(G4,POLICY,LAWS,BINDINGS,REQUEST);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();rows={x["constraint_id"]:x for x in r["constraint_certificates"]};checks=[]
 def check(n,p):checks.append({"name":n,"passed":bool(p)})
 check("gate4_energy_derivative_evidence_is_exact_and_self_verified",r["round_657_gate4_evidence_identity"]=="12541cfc59cd630ac8f31409b726add8ad322f37f9f8d87d6c63799e437dc05b" and r["round_657_gate4_receipt_id"]=="8b7cf688b96ac9a75a2bd24299f4d4dca203e568da53fe0d5cd56f29df0db567")
 check("all_residuals_and_jacobians_bind_the_same_constraint_expression_dag",r["law_id"]=="target-distance-squared" and r["source_expression_node_ids"]==["residual","error","q","target"] and r["same_expression_dag_lineage_verified"])
 check("residual_and_jacobian_dimensions_are_length_squared_and_length",r["residual_dimension_vector"]==[2,0,0,0,0,0,0] and r["jacobian_dimension_vector"]==[1,0,0,0,0,0,0] and r["frame"]=="world" and r["component_order"]==["x","y","z"])
 check("three_constraints_cover_all_three_set_membership_dispositions",len(rows)==3 and r["disposition_counts"]=={"certified_admissible":1,"certified_inadmissible":1,"unresolved":1})
 outer=rows["outer-reach-ball"];check("inequality_upper_bound_below_zero_certifies_admissibility",outer["relation"]=="less_equal" and outer["residual_interval"][1]<=0 and outer["disposition"]=="certified_admissible")
 tight=rows["tight-reach-ball"];check("inequality_lower_bound_above_zero_certifies_inadmissibility",tight["residual_interval"][0]>0 and tight["disposition"]=="certified_inadmissible")
 shell=rows["iso-distance-shell"];check("equality_interval_crossing_tolerance_boundary_remains_unresolved",shell["residual_interval"][0]<-shell["tolerance"] and shell["residual_interval"][1]>shell["tolerance"] and shell["disposition"]=="unresolved")
 expected=[(-1.2,-.8),(-1.,-.4),(-.6,-.2)];check("outward_jacobian_intervals_enclose_analytic_endpoint_extrema",all(contains(outer["jacobian_intervals"][i],a) and contains(outer["jacobian_intervals"][i],b) for i,(a,b) in enumerate(expected)))
 check("independent_central_differences_verify_every_symbolic_jacobian",all(x["maximum_jacobian_absolute_error"]<=1e-6 for x in rows.values()))
 check("constraint_and_complete_receipt_identities_are_canonical",all(x["constraint_certificate_id"]==hashlib.sha256(canonical({k:v for k,v in x.items() if k!="constraint_certificate_id"})).hexdigest() for x in rows.values()) and r["constraint_jacobian_receipt_id"]==hashlib.sha256(canonical({k:v for k,v in r.items() if k!="constraint_jacobian_receipt_id"})).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm657-g5-") as temporary:
  d=Path(temporary);out=d/"nested/result.json";run=subprocess.run([sys.executable,str(ROOT/"build_constraint_jacobians.py"),"--gate4-evidence",str(G4),"--policy",str(POLICY),"--laws",str(LAWS),"--bindings",str(BINDINGS),"--request",str(REQUEST),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {}
  laws=json.loads(LAWS.read_text());laws["laws"].reverse();[x["nodes"].reverse() for x in laws["laws"]];lp=d/"reordered-laws.json";lp.write_bytes(canonical(laws));q=json.loads(REQUEST.read_text());q["constraints"].reverse();qp=d/"reordered-request.json";qp.write_bytes(canonical(q));reordered=build(laws=lp,request=qp,frozen=False)
  check("zero_code_cli_repetition_and_storage_order_are_deterministic",run.returncode==0 and cli.get("constraint_jacobian_receipt_id")==r["constraint_jacobian_receipt_id"]==build()["constraint_jacobian_receipt_id"]==reordered["constraint_jacobian_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  base=json.loads(REQUEST.read_text());att=copy.deepcopy(base);att["constraints"][2]["tolerance"]=-1;path=d/"negative-tolerance.json";path.write_bytes(canonical(att))
  try:build(request=path,frozen=False);negative=False
  except (ValueError,KeyError,TypeError):negative=True
  check("negative_equality_tolerance_fails_closed",negative)
  refused=[]
  for index,mutation in enumerate((lambda x:x["constraints"][0].__setitem__("relation","greater_equal"),lambda x:x.__setitem__("jacobian_dimension_vector",[0]*7))):
   attacked=copy.deepcopy(base);mutation(attacked);path=d/f"request-{index}.json";path.write_bytes(canonical(attacked))
   try:build(request=path,frozen=False);refused.append(False)
   except (ValueError,KeyError,TypeError):refused.append(True)
  check("unsupported_relation_and_dimension_attacks_fail_closed",all(refused))
  nonsmooth=json.loads(LAWS.read_text());nonsmooth["laws"][3]["nodes"][3]["operator"]="absolute_value";path=d/"nonsmooth.json";path.write_bytes(canonical(nonsmooth))
  try:build(laws=path,frozen=False);bad=False
  except (ValueError,KeyError,TypeError):bad=True
  check("unsupported_nonsmooth_constraint_jacobian_fails_closed",bad)
  b=json.loads(BINDINGS.read_text());del b["quantity_intervals"]["target_position"];path=d/"missing-binding.json";path.write_bytes(canonical(b));attacks=[]
  try:build(bindings=path,frozen=False);attacks.append(False)
  except (ValueError,KeyError,TypeError):attacks.append(True)
  g=json.loads(G4.read_text());g["evidence_identity"]="0"*64;path=d/"bad-g4.json";path.write_bytes(canonical(g))
  try:build(g4=path,frozen=False);attacks.append(False)
  except (ValueError,KeyError,TypeError):attacks.append(True)
  check("missing_binding_and_stale_predecessor_attacks_fail_closed",all(attacks))
 check("set_membership_compilation_has_no_training_dispatch_or_physical_authority",r["constraint_residuals_compiled"] and r["symbolic_jacobians_compiled"] and r["admissible_set_semantics_executed"] and r["certified_constraint_operator_emitted"] and not any(r[k] for k in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round657.constraint-jacobian-evidence.v1","round":657,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_657_gate4_evidence_identity":r["round_657_gate4_evidence_identity"],"round_657_gate4_receipt_id":r["round_657_gate4_receipt_id"],"constraint_jacobian_receipt_id":r["constraint_jacobian_receipt_id"],"constraint_count":len(rows),"jacobian_entry_count":sum(len(x["jacobian_intervals"]) for x in rows.values()),"disposition_counts":r["disposition_counts"],"constraint_residuals_compiled":True,"symbolic_jacobians_compiled":True,"admissible_set_semantics_executed":True,"certified_constraint_operator_emitted":True,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-657-constraint-jacobian-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
