from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.monolithic_nonlocal_coulomb_impulse import MonolithicCoulombImpulseError,compile_monolithic_nonlocal_coulomb
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate2=ROOT/"data/round-647-nonlocal-vertex-triangle-closest-point-evidence.json";gate3=ROOT/"data/round-647-swept-nonlocal-vertex-face-ccd-evidence.json";gate4=ROOT/"data/round-647-nonlocal-contact-frame-jacobian-evidence.json";base=ROOT/"examples/round647_nonlocal_self_contact";mesh=base/"nonlocal-tetrahedral-chain.json";sweep=base/"swept-nonlocal-ccd-query.json";jacobian=base/"contact-jacobian-query.json";query_path=base/"monolithic-coulomb-impulse-query.json";query=json.loads(query_path.read_text())
 def compile_value(value=query,evidence=gate4):
  with tempfile.TemporaryDirectory(prefix="wm647-g5-value-") as temporary:
   path=Path(temporary)/"query.json";path.write_bytes(canonical(value));return compile_monolithic_nonlocal_coulomb(gate2,gate3,evidence,mesh,sweep,jacobian,path)
 def rejected(value=query,evidence=gate4):
  try:compile_value(value,evidence)
  except (MonolithicCoulombImpulseError,OSError,ValueError):return True
  return False
 receipt=compile_monolithic_nonlocal_coulomb(gate2,gate3,gate4,mesh,sweep,jacobian,query_path);impulse=receipt["contact_impulse_frame_n_s"];post=receipt["post_relative_velocity_frame_m_s"]
 check("gate4_lineage_and_kinematics_replay_bound",receipt["gate4_evidence_identity"]=="df27a167443dc916b67801e7d97030d6f957f120dda0b45859e3c706ecb2db6a")
 check("monolithic_coulomb_contract_verified",receipt["schema"]=="worldmodel.monolithic-nonlocal-coulomb-impulse.v1" and receipt["status"]=="monolithic_coulomb_impulse_verified")
 check("six_equalities_materially_couple_contact",receipt["equality_row_count"]==6 and abs(receipt["contact_effective_mass_inverse"][0][0]-receipt["contact_effective_mass_inverse_without_equalities"][0][0])>5e-4 and max(abs(x) for x in receipt["equality_impulse_multipliers_n_s"])>20)
 check("sliding_regime_selected",receipt["regime"]=="sliding" and impulse[0]>190)
 check("normal_impact_complementarity_verified",abs(post[0])<1e-14 and receipt["normal_complementarity_residual_n_m"]<2e-13)
 check("coulomb_disk_boundary_saturated",abs(receipt["tangential_impulse_norm_n_s"]-.2*receipt["normal_impulse_n_s"])<1e-13 and receipt["coulomb_cone_residual_n_s"]==0)
 check("maximum_dissipation_direction_verified",receipt["maximum_dissipation_alignment_residual"]<3e-7 and receipt["frictional_work_j"]<0)
 check("equality_and_stationarity_residuals_small",receipt["equality_residual_m_s"]<2e-14 and receipt["stationarity_residual_n_s"]<6e-14)
 check("kinetic_energy_nonincrease_verified",receipt["kinetic_energy_change_j"]<-500)
 check("linear_momentum_conserved",max(abs(x) for x in receipt["linear_momentum_change_kg_m_s"])<2e-13)
 check("global_sliding_search_oracle_agrees",receipt["sliding_search_objective_gap"]<1e-9)
 sticking=copy.deepcopy(query);sticking["friction_law"]["coefficient"]=.3;sticking["expected_regime"]="sticking";stick=compile_value(sticking);check("sticking_control_verified",stick["regime"]=="sticking" and max(abs(x) for x in stick["post_relative_velocity_frame_m_s"])<2e-14 and stick["tangential_impulse_norm_n_s"]<.3*stick["normal_impulse_n_s"])
 check("deterministic_receipt",compile_monolithic_nonlocal_coulomb(gate2,gate3,gate4,mesh,sweep,jacobian,query_path)["monolithic_coulomb_receipt_id"]==receipt["monolithic_coulomb_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm647-g5-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_monolithic_nonlocal_coulomb_impulse.py"),"--gate2",str(gate2),"--gate3",str(gate3),"--gate4",str(gate4),"--mesh",str(mesh),"--sweep",str(sweep),"--jacobian-query",str(jacobian),"--solve-query",str(query_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["monolithic_coulomb_receipt_id"]==receipt["monolithic_coulomb_receipt_id"])
  friction=copy.deepcopy(query);friction["friction_law"]["coefficient"]=-.1;equality=copy.deepcopy(query);equality["equality_constraints"]["tied_node_ids"]=["n5"];regime=copy.deepcopy(query);regime["expected_regime"]="sticking";check("friction_equality_and_regime_attacks_rejected",rejected(friction) and rejected(equality) and rejected(regime))
  authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True;gate_value=json.loads(gate4.read_text());gate_value["evidence_identity"]="0"*64;gate_path=root/"gate4.json";gate_path.write_bytes(canonical(gate_value));check("authority_and_lineage_attacks_rejected",rejected(authority) and rejected(query,gate_path))
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round647.monolithic-nonlocal-coulomb-impulse-evidence.v1","round":647,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"monolithic_coulomb_receipt_id":receipt["monolithic_coulomb_receipt_id"],"gate4_evidence_identity":receipt["gate4_evidence_identity"],"regime":receipt["regime"],"contact_impulse_frame_n_s":impulse,"post_relative_velocity_frame_m_s":post,"equality_residual_m_s":receipt["equality_residual_m_s"],"stationarity_residual_n_s":receipt["stationarity_residual_n_s"],"normal_complementarity_residual_n_m":receipt["normal_complementarity_residual_n_m"],"coulomb_cone_residual_n_s":receipt["coulomb_cone_residual_n_s"],"frictional_work_j":receipt["frictional_work_j"],"kinetic_energy_change_j":receipt["kinetic_energy_change_j"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-647-monolithic-nonlocal-coulomb-impulse-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
