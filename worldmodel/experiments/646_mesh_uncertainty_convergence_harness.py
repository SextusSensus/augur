from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.mesh_uncertainty_convergence import MeshUncertaintyConvergenceError,compile_mesh_uncertainty_convergence

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-646-conforming-tetrahedral-mesh-contract-evidence.json";gate3=ROOT/"data/round-646-tetrahedral-interface-patch-test-evidence.json";gate4=ROOT/"data/round-646-sparse-global-mechanics-operator-evidence.json";gate7=ROOT/"data/round-646-self-contact-topology-exclusion-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";rest=ROOT/"examples/round646_multielement_mechanics/rest-assembly-request.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/uncertainty-convergence-request.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g8-") as temporary:
  root=Path(temporary);request_path=root/"request.json"
  def write(v):request_path.write_bytes(canonical(v))
  def run(v,g7=gate7):write(v);return compile_mesh_uncertainty_convergence(gate1,gate3,gate4,g7,mesh,rest,request_path)
  def rejected(v,g7=gate7):
   try:run(v,g7)
   except (MeshUncertaintyConvergenceError,OSError,ValueError):return True
   return False
  receipt=run(base);scenarios=receipt["scenarios"]
  check("gate7_and_sparse_operator_lineage_bound",receipt["gate7_evidence_identity"]=="e6abb995d1e775a0455447bb848b3a7ee36c292fa91c4085c4b2b4d5b5554781" and receipt["sparse_operator_receipt_id"]=="29a09ed79de5bb74d6c969dd004433032645208e08eb997ab6e46c1b869a4ec5")
  check("six_constraints_remove_rigid_modes",receipt["full_dof_count"]==15 and receipt["constrained_dof_count"]==6 and receipt["free_dof_count"]==9)
  check("reduced_mass_and_stiffness_spd",receipt["reduced_stiffness_minimum_eigenvalue_n_m"]>0 and receipt["reduced_mass_minimum_eigenvalue_kg"]>0)
  check("all_interval_corners_enumerated",receipt["all_uncertainty_corners_verified"] and receipt["uncertainty_scenario_count"]==4)
  check("complete_refinement_run_count",receipt["integration_run_count"]==16 and receipt["simulation_steps_computed"]==240)
  check("deterministic_corner_order",[(s["mass_scale"],s["stiffness_scale"]) for s in scenarios]==[(.9,.8),(.9,1.2),(1.1,.8),(1.1,1.2)])
  check("quadratic_energy_conserved",receipt["energy_conservation_verified"] and receipt["maximum_energy_conservation_residual_j"]<1e-12)
  check("implicit_midpoint_time_reversible",receipt["time_reversibility_verified"] and receipt["maximum_time_reversal_residual"]<1e-12)
  check("refinement_errors_strictly_decrease",all(all(s["refinement_runs"][i]["state_error"]>s["refinement_runs"][i+1]["state_error"] for i in range(3)) for s in scenarios))
  check("second_order_convergence_observed",receipt["second_order_convergence_verified"] and receipt["minimum_observed_convergence_order"]>1.9)
  check("finest_grid_error_bounded",receipt["maximum_finest_state_error"]<1e-4)
  low,high=receipt["terminal_displacement_norm_interval_m"];check("nominal_terminal_state_corner_contained",receipt["nominal_contained_by_corner_interval"] and low<=receipt["nominal_terminal_displacement_norm_m"]<=high)
  check("frequency_uncertainty_monotonicity_verified",receipt["frequency_interval_monotonicity_verified"])
  check("constrained_dof_drift_zero",receipt["maximum_constraint_drift"]==0.)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_mesh_uncertainty_convergence.py"),"--gate1-evidence",str(gate1),"--gate3-evidence",str(gate3),"--gate4-evidence",str(gate4),"--gate7-evidence",str(gate7),"--mesh",str(mesh),"--rest-request",str(rest),"--request",str(request_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["uncertainty_convergence_receipt_id"]==receipt["uncertainty_convergence_receipt_id"] and run(base)["uncertainty_convergence_receipt_id"]==receipt["uncertainty_convergence_receipt_id"])
  fake=root/"gate7.json";fv=json.loads(gate7.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["mass_scale_interval"]=[1.1,.9];b=rejected(changed);changed=copy.deepcopy(base);changed["step_counts"]=[4,8,15,30];c=rejected(changed);changed=copy.deepcopy(base);changed["constrained_dofs"][5]=changed["constrained_dofs"][0];d=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["hardware_dispatch_permitted"]=True;e=rejected(changed);check("lineage_interval_refinement_constraint_authority_attacks_rejected",a and b and c and d and e)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.mesh-uncertainty-convergence-evidence.v1","round":646,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"uncertainty_convergence_receipt_id":receipt["uncertainty_convergence_receipt_id"],"gate7_evidence_identity":receipt["gate7_evidence_identity"],"sparse_operator_receipt_id":receipt["sparse_operator_receipt_id"],"uncertainty_scenario_count":receipt["uncertainty_scenario_count"],"integration_run_count":receipt["integration_run_count"],"simulation_steps_computed":receipt["simulation_steps_computed"],"maximum_energy_conservation_residual_j":receipt["maximum_energy_conservation_residual_j"],"maximum_time_reversal_residual":receipt["maximum_time_reversal_residual"],"minimum_observed_convergence_order":receipt["minimum_observed_convergence_order"],"maximum_finest_state_error":receipt["maximum_finest_state_error"],"terminal_displacement_norm_interval_m":receipt["terminal_displacement_norm_interval_m"],"nominal_terminal_displacement_norm_m":receipt["nominal_terminal_displacement_norm_m"],"frequency_interval_monotonicity_verified":True,"all_uncertainty_corners_verified":True,"energy_conservation_verified":True,"second_order_convergence_verified":True,"time_reversibility_verified":True,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-mesh-uncertainty-convergence-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
