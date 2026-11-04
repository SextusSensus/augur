from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.coupled_constrained_uncertainty import CoupledConstrainedUncertaintyError,compile_coupled_constrained_uncertainty
from src.deformable_contact_friction import compile_deformable_contact_step
from src.deformable_physical_state_contract import canonical
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gates=[ROOT/"data/round-645-deformable-physical-state-contract-evidence.json",ROOT/"data/round-645-objective-tetrahedral-deformation-evidence.json",ROOT/"data/round-645-hyperelastic-energy-stress-evidence.json",ROOT/"data/round-645-tetrahedral-internal-force-tangent-evidence.json",ROOT/"data/round-645-implicit-deformable-integration-evidence.json",ROOT/"data/round-645-deformable-contact-friction-evidence.json",ROOT/"data/round-645-holonomic-closed-chain-evidence.json"]
 deformable=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text());contact=json.loads((ROOT/"examples/round645_deformable_reasoning/contact-plane.json").read_text());chain=json.loads((ROOT/"examples/round645_deformable_reasoning/closed-chain-state.json").read_text());uncertainty=json.loads((ROOT/"examples/round645_deformable_reasoning/coupled-constraint-uncertainty.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g8-") as temporary:
  root=Path(temporary);deform_path=root/"deformable.json";contact_path=root/"contact.json";chain_path=root/"chain.json";uncertainty_path=root/"uncertainty.json"
  def run(d=deformable,c=contact,ch=chain,u=uncertainty,gs=gates):
   deform_path.write_bytes(canonical(d));contact_path.write_bytes(canonical(c));chain_path.write_bytes(canonical(ch));uncertainty_path.write_bytes(canonical(u));return compile_coupled_constrained_uncertainty(*gs,deform_path,contact_path,chain_path,uncertainty_path,.01)
  def rejected(d=deformable,c=contact,ch=chain,u=uncertainty,gs=gates):
   try:run(d,c,ch,u,gs)
   except (CoupledConstrainedUncertaintyError,OSError,ValueError):return True
   return False
  receipt=run();matrix=np.asarray(receipt["constraint_matrix"]);velocity=np.asarray(receipt["nominal_solved_velocity"]);impulse=np.asarray(receipt["nominal_generalized_impulse"]);multiplier=np.asarray(receipt["nominal_constraint_multipliers"])
  check("gate7_closed_chain_lineage_bound",receipt["gate7_evidence_identity"]=="1d901269582acec3e3ab99393e759ec754ff0a2c005e329ba806ffafc4bd2f1c")
  check("all_uncertainty_corners_enumerated",receipt["scenario_count"]==32 and len(receipt["corner_scenarios"])==32)
  check("nominal_coupled_constraints_satisfied",np.linalg.norm(matrix@velocity)<1e-12)
  check("kkt_stationarity_identity",np.linalg.norm(impulse+matrix.T@multiplier)<1e-12 and receipt["worst_stationarity_residual_n_s"]<1e-12)
  check("mass_metric_projection_never_increases_energy",receipt["minimum_projection_energy_loss_j"]>0 and all(x["final_kinetic_energy_j"]<=x["initial_kinetic_energy_j"] for x in receipt["corner_scenarios"]))
  check("all_schur_systems_well_conditioned",receipt["worst_schur_condition_number"]<100 and all(np.isfinite(x["schur_condition_number"]) for x in receipt["corner_scenarios"]))
  node_impulse=np.asarray(receipt["nominal_node_attachment_impulse_n_s"]);mechanism_impulse=np.asarray(receipt["nominal_mechanism_attachment_generalized_impulse_n_m_s"]);endpoint=-matrix[2:,len(receipt["deformable_velocity_order"]):];check("attachment_action_reaction_balance",np.linalg.norm(mechanism_impulse+endpoint.T@node_impulse)<1e-12)
  check("constraint_impulses_do_zero_admissible_power",abs(float(impulse@velocity))<1e-12)
  predictor=compile_deformable_contact_step(*gates[:5],deform_path,contact_path,.01);predicted={n["node_id"]:n for n in predictor["corrected_state"]["nodes"]};coupled={n["node_id"]:n for n in receipt["coupled_deformable_velocity_state"]["nodes"]};unchanged=[]
  for node_id in ["n1","n2","n3"]:
   for axis in range(3):
    if node_id=="n1" and axis<2:continue
    unchanged.append(abs(coupled[node_id]["velocity_m_s"][axis]-predicted[node_id]["velocity_m_s"][axis]))
  check("uncoupled_deformable_components_preserved",max(unchanged)<1e-14)
  check("fixed_deformable_node_preserved",coupled["n0"]["velocity_m_s"]==[0.,0.,0.])
  mass_values={x["node_mass_scale"] for x in receipt["corner_scenarios"]};inertia_tuples={tuple(x["joint_inertias_kg_m2"]) for x in receipt["corner_scenarios"]};check("declared_uncertainty_bounds_are_exhaustive",mass_values=={.9,1.1} and len(inertia_tuples)==16)
  low=receipt["corner_scenarios"][0];high=receipt["corner_scenarios"][16];check("mass_uncertainty_changes_coupled_solution_certificate",low["node_mass_scale"]==.9 and high["node_mass_scale"]==1.1 and abs(low["constraint_projection_energy_loss_j"]-high["constraint_projection_energy_loss_j"])>1e-6)
  angle=.37;q=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]]);rot_d=copy.deepcopy(deformable)
  for n in rot_d["nodes"]:n["reference_position_m"][:2]=(q@np.asarray(n["reference_position_m"][:2])).tolist();n["position_m"][:2]=(q@np.asarray(n["position_m"][:2])).tolist();n["velocity_m_s"][:2]=(q@np.asarray(n["velocity_m_s"][:2])).tolist()
  for f in rot_d["external_forces"]:f["force_n"][:2]=(q@np.asarray(f["force_n"][:2])).tolist()
  rot_ch=copy.deepcopy(chain);rot_ch["anchors"]["left_m"]=(q@np.asarray(rot_ch["anchors"]["left_m"])).tolist();rot_ch["anchors"]["right_m"]=(q@np.asarray(rot_ch["anchors"]["right_m"])).tolist();rot_ch["generalized_coordinates"]["left_base_rad"]+=angle;rot_ch["generalized_coordinates"]["right_base_rad"]+=angle;rot=run(rot_d,contact,rot_ch);labels=receipt["deformable_velocity_order"];nfree=len(labels);expected=velocity.copy()
  for node_id in ["n1","n2","n3"]:
   ix=labels.index(node_id+":x");iy=labels.index(node_id+":y");expected[[ix,iy]]=q@velocity[[ix,iy]]
  covariance_error=float(np.max(np.abs(np.asarray(rot["nominal_solved_velocity"])-expected)));check("proper_rotation_covariance",covariance_error<1e-12)
  run();out=root/"receipt.json";command=[sys.executable,str(ROOT/"build_coupled_constrained_uncertainty.py")]
  for i,g in enumerate(gates,1):command += [f"--gate{i}-evidence",str(g)]
  command += ["--deformable-state",str(deform_path),"--contact",str(contact_path),"--closed-chain-state",str(chain_path),"--uncertainty",str(uncertainty_path),"--time-step-s","0.01","--output",str(out)];done=subprocess.run(command,cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["coupled_constraint_receipt_id"]==receipt["coupled_constraint_receipt_id"])
  fake=root/"gate7.json";fv=json.loads(gates[6].read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));fake_gates=gates[:6]+[fake];check("gate7_substitution_rejected",rejected(gs=fake_gates))
  bad=copy.deepcopy(uncertainty);bad["node_mass_scale_interval"]=[1.1,.9];fixed=copy.deepcopy(uncertainty);fixed["attachment_node_id"]="n0";escalated=copy.deepcopy(uncertainty);escalated["authority"]["deployment_approved"]=True;check("invalid_uncertainty_attachment_and_authority_refusal",rejected(u=bad) and rejected(u=fixed) and rejected(u=escalated))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.coupled-constrained-uncertainty-evidence.v1","round":645,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"coupled_constraint_receipt_id":receipt["coupled_constraint_receipt_id"],"gate7_evidence_identity":receipt["gate7_evidence_identity"],"scenario_count":receipt["scenario_count"],"worst_constraint_residual_m_s":receipt["worst_constraint_residual_m_s"],"worst_stationarity_residual_n_s":receipt["worst_stationarity_residual_n_s"],"worst_schur_condition_number":receipt["worst_schur_condition_number"],"minimum_projection_energy_loss_j":receipt["minimum_projection_energy_loss_j"],"rotation_covariance_max_error":covariance_error,"uncertainty_all_corners_verified":True,"constraint_conservation_verified":True,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-coupled-constrained-uncertainty-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
