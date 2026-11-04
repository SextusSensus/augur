from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.coupled_implicit_nonlocal_contact_transition import CoupledImplicitTransitionError,compile_coupled_implicit_transition
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 data=ROOT/"data";base=ROOT/"examples/round647_nonlocal_self_contact";gate2=data/"round-647-nonlocal-vertex-triangle-closest-point-evidence.json";gate3=data/"round-647-swept-nonlocal-vertex-face-ccd-evidence.json";gate4=data/"round-647-nonlocal-contact-frame-jacobian-evidence.json";gate5=data/"round-647-monolithic-nonlocal-coulomb-impulse-evidence.json";mesh=base/"nonlocal-tetrahedral-chain.json";sweep=base/"swept-nonlocal-ccd-query.json";jacobian=base/"contact-jacobian-query.json";coulomb=base/"monolithic-coulomb-impulse-query.json";query_path=base/"coupled-implicit-transition-query.json";query=json.loads(query_path.read_text())
 def compile_value(value=query,evidence=gate5):
  with tempfile.TemporaryDirectory(prefix="wm647-g6-value-") as temporary:
   path=Path(temporary)/"query.json";path.write_bytes(canonical(value));return compile_coupled_implicit_transition(gate2,gate3,gate4,evidence,mesh,sweep,jacobian,coulomb,path)
 def rejected(value=query,evidence=gate5):
  try:compile_value(value,evidence)
  except (CoupledImplicitTransitionError,OSError,ValueError):return True
  return False
 receipt=compile_coupled_implicit_transition(gate2,gate3,gate4,gate5,mesh,sweep,jacobian,coulomb,query_path)
 check("gate5_lineage_and_impulse_replay_bound",receipt["gate5_evidence_identity"]=="1b77f37b4939fcf950cf36557c171d0419d6bfe8f0eec57ea9fca5710a2e702c")
 check("coupled_implicit_transition_contract_verified",receipt["schema"]=="worldmodel.coupled-implicit-nonlocal-contact-transition.v1" and receipt["status"]=="coupled_implicit_transition_verified")
 check("neo_hookean_energy_assembled",receipt["initial_elastic_energy_j"]>2000 and receipt["final_elastic_energy_j"]>0)
 check("nonzero_internal_force_coupled",receipt["initial_internal_force_norm_n"]>5000)
 check("implicit_metric_positive_definite",receipt["implicit_metric_minimum_eigenvalue"]>41)
 check("elasticity_materially_changes_contact_transition",receipt["velocity_difference_from_impulse_only_m_s"]>2e-3)
 check("sliding_coulomb_response_verified",receipt["contact_regime"]=="sliding" and receipt["coulomb_cone_residual_n_s"]==0 and receipt["contact_impulse_frame_n_s"][0]>190)
 check("normal_contact_and_gap_preserved",abs(receipt["post_contact_velocity_frame_m_s"][0])<1e-14 and receipt["normal_complementarity_residual_n_m"]<2e-13 and abs(receipt["next_contact_gap_m"])<1e-14)
 check("equality_and_monolithic_stationarity_verified",receipt["equality_residual_m_s"]<1e-14 and receipt["stationarity_residual_n_s"]<2e-13)
 check("next_mesh_orientation_positive",receipt["minimum_next_element_volume_m3"]>.023)
 check("friction_and_mechanical_energy_dissipate",receipt["frictional_work_j"]<0 and receipt["mechanical_energy_change_j"]<-500)
 check("linear_momentum_conserved",max(abs(x) for x in receipt["linear_momentum_change_kg_m_s"])<2e-13)
 softer=copy.deepcopy(query);softer["material"]["young_modulus_pa"]=500.;soft=compile_value(softer);check("material_scaling_control_verified",abs(soft["initial_internal_force_norm_n"]-.5*receipt["initial_internal_force_norm_n"])<1e-9 and 0<soft["velocity_difference_from_impulse_only_m_s"]<receipt["velocity_difference_from_impulse_only_m_s"] and soft["minimum_next_element_volume_m3"]>0)
 check("deterministic_receipt_and_search_oracle",receipt["sliding_search_objective_gap"]<3e-8 and compile_coupled_implicit_transition(gate2,gate3,gate4,gate5,mesh,sweep,jacobian,coulomb,query_path)["coupled_implicit_transition_receipt_id"]==receipt["coupled_implicit_transition_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm647-g6-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";args=[sys.executable,str(ROOT/"build_coupled_implicit_nonlocal_contact_transition.py"),"--gate2",str(gate2),"--gate3",str(gate3),"--gate4",str(gate4),"--gate5",str(gate5),"--mesh",str(mesh),"--sweep",str(sweep),"--jacobian-query",str(jacobian),"--coulomb-query",str(coulomb),"--transition-query",str(query_path),"--output",str(out)];run=subprocess.run(args,cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["coupled_implicit_transition_receipt_id"]==receipt["coupled_implicit_transition_receipt_id"])
  dt=copy.deepcopy(query);dt["time_step_s"]=-1e-4;material=copy.deepcopy(query);material["material"]["poisson_ratio"]=.5;regime=copy.deepcopy(query);regime["expected_contact_regime"]="sticking";authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True;gate_value=json.loads(gate5.read_text());gate_value["evidence_identity"]="0"*64;gate_path=root/"gate5.json";gate_path.write_bytes(canonical(gate_value));check("time_material_regime_authority_and_lineage_attacks_rejected",rejected(dt) and rejected(material) and rejected(regime) and rejected(authority) and rejected(query,gate_path))
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round647.coupled-implicit-nonlocal-contact-transition-evidence.v1","round":647,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"coupled_implicit_transition_receipt_id":receipt["coupled_implicit_transition_receipt_id"],"gate5_evidence_identity":receipt["gate5_evidence_identity"],"time_step_s":receipt["time_step_s"],"initial_elastic_energy_j":receipt["initial_elastic_energy_j"],"final_elastic_energy_j":receipt["final_elastic_energy_j"],"initial_internal_force_norm_n":receipt["initial_internal_force_norm_n"],"contact_regime":receipt["contact_regime"],"contact_impulse_frame_n_s":receipt["contact_impulse_frame_n_s"],"equality_residual_m_s":receipt["equality_residual_m_s"],"stationarity_residual_n_s":receipt["stationarity_residual_n_s"],"minimum_next_element_volume_m3":receipt["minimum_next_element_volume_m3"],"mechanical_energy_change_j":receipt["mechanical_energy_change_j"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-647-coupled-implicit-nonlocal-contact-transition-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
