from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.monolithic_equality_contact_solve import MonolithicConstraintError,compile_monolithic_equality_contact_solve

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-646-conforming-tetrahedral-mesh-contract-evidence.json";gate3=ROOT/"data/round-646-tetrahedral-interface-patch-test-evidence.json";gate4=ROOT/"data/round-646-sparse-global-mechanics-operator-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";rest=ROOT/"examples/round646_multielement_mechanics/rest-assembly-request.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/monolithic-constraint-request.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g5-") as temporary:
  root=Path(temporary);request_path=root/"request.json"
  def write(v):request_path.write_bytes(canonical(v))
  def run(v,g4=gate4):write(v);return compile_monolithic_equality_contact_solve(gate1,gate3,g4,mesh,rest,request_path)
  def rejected(v,g4=gate4):
   try:run(v,g4)
   except (MonolithicConstraintError,OSError,ValueError):return True
   return False
  receipt=run(base);velocity=receipt["solved_velocity_m_s"]
  check("gate4_sparse_operator_lineage_bound",receipt["gate4_evidence_identity"]=="60c83599f309ca7b6038c68f0536548eb852e73e58b488dc9f4a856af60b879d" and receipt["sparse_operator_receipt_id"]=="29a09ed79de5bb74d6c969dd004433032645208e08eb997ab6e46c1b869a4ec5")
  check("all_contact_active_sets_enumerated",receipt["candidate_active_sets_evaluated"]==4 and len(receipt["candidate_summaries"])==4)
  check("unique_active_contact_selected",receipt["selected_active_contact_ids"]==["n3-floor"] and sum(x["status"]=="feasible" for x in receipt["candidate_summaries"])==1)
  check("fixed_node_equalities_satisfied",velocity["n0"]==[0.,0.,0.])
  check("relative_attachment_equality_satisfied",abs(velocity["n1"][0]-.1)<1e-15 and abs(velocity["n2"][0]-.1)<1e-15)
  check("active_contact_nonpenetrating",velocity["n3"][2]==0. and receipt["contact_slacks_m_s"]["n3-floor"]==0.)
  check("inactive_contact_free_motion_preserved",velocity["n4"][2]==.2 and receipt["contact_slacks_m_s"]["n4-floor"]==.2)
  check("normal_impulse_dual_solution_verified",receipt["normal_impulses_n_s"]=={"n3-floor":37.5,"n4-floor":0.})
  check("primal_feasibility_verified",receipt["primal_feasibility_verified"] and receipt["equality_residual_m_s"]<1e-15 and receipt["minimum_contact_slack_m_s"]>=0.)
  check("dual_and_complementarity_verified",receipt["dual_feasibility_verified"] and receipt["complementarity_verified"] and receipt["complementarity_residual_n_m"]==0.)
  check("kkt_stationarity_verified",receipt["stationarity_verified"] and receipt["stationarity_residual_n_s"]==0.)
  check("momentum_impulse_balance_verified",receipt["momentum_impulse_balance_residual_n_s"]==0.)
  check("projection_energy_certificate_verified",receipt["initial_kinetic_energy_j"]==19.625 and receipt["final_kinetic_energy_j"]==1.75 and receipt["projection_energy_loss_j"]==17.875)
  check("rotation_and_node_permutation_covariance",receipt["rotation_covariance_max_error_m_s"]<1e-15 and receipt["node_permutation_covariance_max_error_m_s"]==0.)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_monolithic_equality_contact_solve.py"),"--gate1-evidence",str(gate1),"--gate3-evidence",str(gate3),"--gate4-evidence",str(gate4),"--mesh",str(mesh),"--rest-request",str(rest),"--request",str(request_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["monolithic_solve_receipt_id"]==receipt["monolithic_solve_receipt_id"] and run(base)["monolithic_solve_receipt_id"]==receipt["monolithic_solve_receipt_id"])
  fake=root/"gate4.json";fv=json.loads(gate4.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["time_step_s"]=-.01;b=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["physical_execution_authorized"]=True;c=rejected(changed);changed=copy.deepcopy(base);changed["equalities"].append({"constraint_id":"force-n3-down","terms":[{"node_id":"n3","axis":"z","coefficient":1.}],"rhs_m_s":-1.});d=rejected(changed);check("lineage_time_authority_infeasibility_attacks_rejected",a and b and c and d)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.monolithic-equality-contact-solve-evidence.v1","round":646,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"monolithic_solve_receipt_id":receipt["monolithic_solve_receipt_id"],"gate4_evidence_identity":receipt["gate4_evidence_identity"],"sparse_operator_receipt_id":receipt["sparse_operator_receipt_id"],"candidate_active_sets_evaluated":receipt["candidate_active_sets_evaluated"],"selected_active_contact_ids":receipt["selected_active_contact_ids"],"active_normal_impulse_n_s":receipt["normal_impulses_n_s"]["n3-floor"],"equality_residual_m_s":receipt["equality_residual_m_s"],"complementarity_residual_n_m":receipt["complementarity_residual_n_m"],"stationarity_residual_n_s":receipt["stationarity_residual_n_s"],"momentum_impulse_balance_residual_n_s":receipt["momentum_impulse_balance_residual_n_s"],"projection_energy_loss_j":receipt["projection_energy_loss_j"],"rotation_covariance_max_error_m_s":receipt["rotation_covariance_max_error_m_s"],"node_permutation_covariance_max_error_m_s":receipt["node_permutation_covariance_max_error_m_s"],"monolithic_solve_verified":True,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-monolithic-equality-contact-solve-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
