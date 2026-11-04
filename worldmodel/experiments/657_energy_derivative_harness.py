from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.energy_derivative_compiler import EnergyDerivativeError,compile_energy_derivatives
from src.variable_scene_reasoning_contract import canonical

G3=ROOT/"data/round-657-interval-evaluation-evidence.json";POLICY=ROOT/"specs/round657_gate4_energy_derivative_policy.json";LAWS=ROOT/"examples/round657_physical_law_compiler/seven-family-typed-laws.json";BINDINGS=ROOT/"examples/round657_physical_law_compiler/interval-bindings.json";REQUEST=ROOT/"examples/round657_physical_law_compiler/energy-derivative-request.json"
def build(g3=G3,policy=POLICY,laws=LAWS,bindings=BINDINGS,request=REQUEST,frozen=True):return compile_energy_derivatives(g3,policy,laws,bindings,request,enforce_frozen_inputs=frozen)
def encloses(interval,value):return interval[0]<=value<=interval[1]

def main()->int:
 inputs=(G3,POLICY,LAWS,BINDINGS,REQUEST);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
 check("gate3_interval_evidence_is_exact_and_self_verified",r["round_657_gate3_evidence_identity"]=="753cbc208056863bda28e2e6f5d4f7105aeb516f7abe915de1a03aca7ad14fa8" and r["round_657_gate3_receipt_id"]=="b1dc5b333c09b6018e5751f17e1d806448a43f7f69579a003a86bb61c11d3997")
 check("derivatives_bind_the_same_six_node_elastic_energy_dag",r["law_id"]=="elastic-potential-energy" and r["source_expression_node_ids"]==["energy","k","displacement2","displacement","q","target"] and r["same_expression_dag_lineage_verified"])
 check("negative_potential_gradient_is_explicitly_the_force_convention",r["status"]=="potential_energy_force_hessian_tangent_certified" and all(item.get("op")=="negate" for item in r["derivative_dags"]["force"]))
 check("energy_gradient_and_hessian_dimensions_are_joule_force_and_stiffness",r["energy_dimension_vector"]==[2,1,-2,0,0,0,0] and r["gradient_force_dimension_vector"]==[1,1,-2,0,0,0,0] and r["hessian_tangent_dimension_vector"]==[0,1,-2,0,0,0,0])
 check("force_and_tangent_retain_declared_world_basis_component_order",r["frame"]=="world" and r["component_order"]==["x","y","z"] and r["differentiate_with_respect_to"]=="position")
 check("symbolic_gradient_at_midpoint_matches_elastic_force_analytic_value",all(math.isclose(a,b,abs_tol=1e-12) for a,b in zip(r["finite_difference"]["gradient_exact"],[-41.,-28.7,-16.4])))
 check("outward_force_intervals_enclose_all_axis_endpoint_extrema",all(encloses(interval,low) and encloses(interval,high) for interval,(low,high) in zip(r["force_intervals"],[(32.,50.4),(16.,42.),(8.,25.2)])))
 check("energy_hessian_is_diagonal_twice_stiffness_interval",all(encloses(r["hessian_intervals"][i][i],80.) and encloses(r["hessian_intervals"][i][i],84.) for i in range(3)) and all(r["hessian_intervals"][i][j]==[0.,0.] for i in range(3) for j in range(3) if i!=j))
 check("force_tangent_is_the_negative_energy_hessian",all(encloses(r["force_tangent_intervals"][i][i],-84.) and encloses(r["force_tangent_intervals"][i][i],-80.) for i in range(3)) and all(r["force_tangent_intervals"][i][j]==[0.,0.] for i in range(3) for j in range(3) if i!=j))
 check("symbolic_hessian_is_exactly_symmetric",r["hessian_symmetry_verified"] and all(r["derivative_dags"]["hessian"][i][j]==r["derivative_dags"]["hessian"][j][i] for i in range(3) for j in range(3)))
 fd=r["finite_difference"];check("independent_central_differences_verify_gradient_and_hessian",fd["maximum_gradient_absolute_error"]<=1e-6 and fd["maximum_hessian_absolute_error"]<=1e-5)
 check("derivative_dag_and_complete_receipt_are_canonical",r["derivative_dag_identity"]==hashlib.sha256(canonical(r["derivative_dags"])).hexdigest() and r["energy_derivative_receipt_id"]==hashlib.sha256(canonical({k:v for k,v in r.items() if k!="energy_derivative_receipt_id"})).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm657-g4-") as temporary:
  d=Path(temporary);output=d/"nested/result.json";run=subprocess.run([sys.executable,str(ROOT/"build_energy_derivatives.py"),"--gate3-evidence",str(G3),"--policy",str(POLICY),"--laws",str(LAWS),"--bindings",str(BINDINGS),"--request",str(REQUEST),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(output.read_text()) if output.is_file() else {}
  reordered=json.loads(LAWS.read_text());reordered["laws"].reverse();[law["nodes"].reverse() for law in reordered["laws"]];path=d/"reordered.json";path.write_bytes(canonical(reordered));rr=build(laws=path,frozen=False)
  check("zero_code_cli_repetition_and_storage_order_are_deterministic",run.returncode==0 and cli.get("energy_derivative_receipt_id")==r["energy_derivative_receipt_id"]==build()["energy_derivative_receipt_id"]==rr["energy_derivative_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  base_laws=json.loads(LAWS.read_text());nonsmooth=copy.deepcopy(base_laws);nonsmooth["laws"][1]["nodes"][4]["operator"]="absolute_value";path=d/"nonsmooth.json";path.write_bytes(canonical(nonsmooth))
  try:build(laws=path,frozen=False);nonsmooth_refused=False
  except (EnergyDerivativeError,KeyError,TypeError):nonsmooth_refused=True
  check("unsupported_nonsmooth_energy_derivative_fails_closed",nonsmooth_refused)
  refused=[]
  for index,mutate in enumerate((lambda q:q.__setitem__("differentiate_with_respect_to","velocity"),lambda q:q.__setitem__("gradient_dimension_vector",[0]*7))):
   q=json.loads(REQUEST.read_text());mutate(q);path=d/f"request-{index}.json";path.write_bytes(canonical(q))
   try:build(request=path,frozen=False);refused.append(False)
   except (EnergyDerivativeError,KeyError,TypeError):refused.append(True)
  b=json.loads(BINDINGS.read_text());del b["parameter_intervals"]["stiffness"];path=d/"missing-stiffness.json";path.write_bytes(canonical(b))
  try:build(bindings=path,frozen=False);refused.append(False)
  except (EnergyDerivativeError,KeyError,TypeError):refused.append(True)
  g=json.loads(G3.read_text());g["evidence_identity"]="0"*64;path=d/"bad-g3.json";path.write_bytes(canonical(g))
  try:build(g3=path,frozen=False);refused.append(False)
  except (EnergyDerivativeError,KeyError,TypeError):refused.append(True)
  check("wrong_variable_dimension_missing_binding_and_lineage_attacks_fail_closed",all(refused))
 check("certificate_emits_math_only_without_training_dispatch_or_physical_authority",r["symbolic_gradient_executed"] and r["symbolic_hessian_executed"] and r["certified_derivative_operator_emitted"] and not any(r[k] for k in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round657.energy-derivative-evidence.v1","round":657,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_657_gate3_evidence_identity":r["round_657_gate3_evidence_identity"],"round_657_gate3_receipt_id":r["round_657_gate3_receipt_id"],"energy_derivative_receipt_id":r["energy_derivative_receipt_id"],"law_id":r["law_id"],"force_interval_count":len(r["force_intervals"]),"hessian_entry_count":9,"maximum_gradient_absolute_error":fd["maximum_gradient_absolute_error"],"maximum_hessian_absolute_error":fd["maximum_hessian_absolute_error"],"symbolic_gradient_executed":True,"symbolic_hessian_executed":True,"certified_derivative_operator_emitted":True,"repository_fixture_only":True,"proposal_emitted":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-657-energy-derivative-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
