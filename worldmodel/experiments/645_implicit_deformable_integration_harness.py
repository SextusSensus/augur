from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.implicit_deformable_integration import ImplicitDeformableIntegrationError,compile_implicit_deformable_step
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate1=ROOT/"data/round-645-deformable-physical-state-contract-evidence.json";gate2=ROOT/"data/round-645-objective-tetrahedral-deformation-evidence.json";gate3=ROOT/"data/round-645-hyperelastic-energy-stress-evidence.json";gate4=ROOT/"data/round-645-tetrahedral-internal-force-tangent-evidence.json";base=json.loads((ROOT/"examples/round645_deformable_reasoning/tetrahedral-state.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm645-g5-") as temporary:
  root=Path(temporary);state_path=root/"state.json"
  def write(v):state_path.write_bytes(canonical(v))
  def run(v,dt=.01,iterations=30,g4=gate4):write(v);return compile_implicit_deformable_step(gate1,gate2,gate3,g4,state_path,dt,iterations)
  def rejected(v,dt=.01,iterations=30,g4=gate4):
   try:run(v,dt,iterations,g4)
   except (ImplicitDeformableIntegrationError,OSError,ValueError):return True
   return False
  receipt=run(base);next_state=receipt["next_state"]
  check("gate4_force_tangent_lineage_bound",receipt["gate4_evidence_identity"]=="c83f487a1aee7ffe553d2bbba1f596e8e72fedebf8f081165ccd90fe0d9d2b5b")
  check("newton_converged_to_certified_residual",receipt["final_residual_norm_n"]<=receipt["convergence_target_n"] and receipt["accepted_newton_steps"]>=1)
  check("fixed_node_position_and_velocity_enforced",next_state["nodes"][0]["position_m"]==base["nodes"][0]["position_m"] and next_state["nodes"][0]["velocity_m_s"]==[0.,0.,0.])
  check("time_advances_exactly_one_step",next_state["time"]["tick"]==1 and abs(next_state["time"]["seconds"]-.01)<1e-15)
  check("residual_reduction",receipt["final_residual_norm_n"]<1e-8*receipt["initial_residual_norm_n"])
  check("incremental_potential_descends",receipt["incremental_objective_final_j"]<receipt["incremental_objective_initial_j"])
  check("discrete_mechanical_energy_nonincrease",receipt["numerical_dissipation_j"]>=0 and receipt["final_mechanical_energy_j"]<=receipt["initial_mechanical_energy_j"])
  check("orientation_preserved_and_state_finite",receipt["final_jacobian_determinant"]>0 and all(np.isfinite([z for n in next_state["nodes"] for z in n["position_m"]+n["velocity_m_s"]])))
  rest=copy.deepcopy(base);rest["external_forces"]=[]
  for n in rest["nodes"]:n["velocity_m_s"]=[0.,0.,0.]
  equilibrium=run(rest);check("zero_load_rest_equilibrium_preserved",equilibrium["accepted_newton_steps"]==0 and equilibrium["next_state"]["nodes"]==rest["nodes"] and equilibrium["numerical_dissipation_j"]==0.)
  rigid=copy.deepcopy(rest);rigid["boundary_conditions"]=[]
  for n in rigid["nodes"]:n["velocity_m_s"]=[.1,-.05,.02]
  rigid_step=run(rigid);expected=np.array([.001,-.0005,.0002]);actual=np.asarray([n["position_m"] for n in rigid_step["next_state"]["nodes"]])-np.asarray([n["position_m"] for n in rigid["nodes"]]);check("free_rigid_translation_preserved",np.max(np.abs(actual-expected))<1e-12 and abs(rigid_step["final_elastic_energy_j"])<1e-12)
  half1=run(base,.005);half2=run(half1["next_state"],.005);full_positions=np.asarray([n["position_m"] for n in next_state["nodes"]]);half_positions=np.asarray([n["position_m"] for n in half2["next_state"]["nodes"]]);refinement_delta=float(np.max(np.abs(full_positions-half_positions)));check("time_step_refinement_is_bounded",refinement_delta<5e-4 and half2["final_jacobian_determinant"]>0)
  write(base);out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_implicit_deformable_integration.py"),"--gate1-evidence",str(gate1),"--gate2-evidence",str(gate2),"--gate3-evidence",str(gate3),"--gate4-evidence",str(gate4),"--state",str(state_path),"--time-step-s","0.01","--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["implicit_step_receipt_id"]==receipt["implicit_step_receipt_id"])
  fake=root/"gate4.json";fv=json.loads(gate4.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));check("gate4_substitution_rejected",rejected(base,g4=fake))
  check("invalid_time_step_rejected",rejected(base,0.) and rejected(base,-.01) and rejected(base,float("nan")))
  check("nonconvergence_rejected",rejected(base,.01,1))
  inverted=copy.deepcopy(base);inverted["nodes"][1]["position_m"],inverted["nodes"][2]["position_m"]=inverted["nodes"][2]["position_m"],inverted["nodes"][1]["position_m"];escalated=copy.deepcopy(base);escalated["authority"]["dynamics_execution_permitted"]=True;check("invalid_state_and_authority_rejected",rejected(inverted) and rejected(escalated))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.implicit-deformable-integration-evidence.v1","round":645,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"implicit_step_receipt_id":receipt["implicit_step_receipt_id"],"gate4_evidence_identity":receipt["gate4_evidence_identity"],"time_step_s":receipt["time_step_s"],"newton_iterations":receipt["iterations"],"initial_residual_norm_n":receipt["initial_residual_norm_n"],"final_residual_norm_n":receipt["final_residual_norm_n"],"numerical_dissipation_j":receipt["numerical_dissipation_j"],"final_jacobian_determinant":receipt["final_jacobian_determinant"],"time_step_refinement_position_delta_m":refinement_delta,"energy_stability_verified":True,"constraint_enforcement_verified":True,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-implicit-deformable-integration-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
