from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.monolithic_two_contact_coulomb import MonolithicTwoContactCoulombError,compile_monolithic_two_contact_coulomb
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 data=ROOT/"data";base=ROOT/"examples/round648_coupled_multicontact";paths={"gate1":data/"round-648-coupled-multicontact-scenario-contract-evidence.json","gate2":data/"round-648-multicontact-event-order-certificate-evidence.json","gate3":data/"round-648-stacked-multicontact-jacobian-evidence.json","gate4":data/"round-648-coupled-multicontact-delassus-evidence.json","predecessor":data/"round-647-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json","scenario":base/"two-contact-scenario.json","event_query":base/"event-order-certificate-query.json","jacobian_query":base/"stacked-contact-jacobian-query.json","delassus_query":base/"coupled-delassus-query.json","solve_query":base/"monolithic-two-contact-coulomb-query.json"}
 def compile_paths(solve=paths["solve_query"],gate4=paths["gate4"]):return compile_monolithic_two_contact_coulomb(paths["gate1"],paths["gate2"],paths["gate3"],gate4,paths["predecessor"],paths["mesh"],paths["scenario"],paths["event_query"],paths["jacobian_query"],paths["delassus_query"],solve)
 r=compile_paths();p=r["contact_impulse_frame_n_s"];v=r["post_relative_velocity_frame_m_s"]
 check("gate4_lineage_and_operator_replay_bound",r["gate4_evidence_identity"]=="41da534e3f7f6b31889427ca37d35232cfaf37fe1f0c836a703f4e83f62346bf")
 check("monolithic_contract_verified",r["schema"]=="worldmodel.monolithic-two-contact-coulomb.v1" and r["status"]=="monolithic_equalities_two_normals_two_coulomb_verified")
 check("six_equalities_solved",r["equality_row_count"]==6 and r["equality_residual_m_s"]<2e-15)
 check("both_normal_impulses_positive",p[0]>7000 and p[3]>1200)
 check("both_post_normal_velocities_closed",abs(v[0])<2e-14 and abs(v[3])<2e-14)
 check("normal_complementarity_verified",r["normal_complementarity_residual_n_m"]<2e-12)
 check("mixed_active_set_selected",r["selected_regimes"]==["sticking","sliding"] and r["active_set_candidates_feasible"]==2)
 check("environment_sticking_verified",max(abs(v[1]),abs(v[2]))<2e-14 and (p[1]**2+p[2]**2)**.5<.2*p[0])
 check("self_coulomb_disk_saturated",abs((p[4]**2+p[5]**2)**.5-.25*p[3])<2e-12 and r["coulomb_cone_residual_n_s"]==0)
 check("maximum_dissipation_verified",r["maximum_dissipation_alignment_residuals"][0]==0 and r["maximum_dissipation_alignment_residuals"][1]<1e-6)
 check("friction_work_nonpositive",max(r["frictional_work_j"])<1e-12 and r["total_frictional_work_j"]<0)
 check("metric_energy_nonincrease",r["metric_energy_change_j"]<0)
 check("single_monolithic_response",not r["sequential_overwrite_used"] and len(r["projected_delassus_operator_kg_inverse"])==6)
 check("analytical_nonexecuting_boundary",r["simulation_step_computed"] and not r["physical_dynamics_executed"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 check("deterministic_receipt",compile_paths()["monolithic_two_contact_receipt_id"]==r["monolithic_two_contact_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm648-g5-") as temporary:
  root=Path(temporary);output=root/"deep/out.json";command=[sys.executable,str(ROOT/"build_monolithic_two_contact_coulomb.py")]
  for name,path in paths.items():command.extend(["--"+name.replace("_","-"),str(path)])
  command.extend(["--output",str(output)]);run=subprocess.run(command,cwd=root,capture_output=True,text=True)
  base_query=json.loads(paths["solve_query"].read_text(encoding="utf-8"));attacks=[]
  for key,value in (("angular_grid_count",128),("angular_refinement_iterations",48),("friction_law","box_friction")):
   attack=copy.deepcopy(base_query);attack[key]=value;attacks.append(attack)
  equality=copy.deepcopy(base_query);equality["equality_constraints"]["node_ids"]=["n1"];attacks.append(equality)
  friction=copy.deepcopy(base_query);friction["friction_coefficients"]["self:n0--n4-n5-n6"]=0.;attacks.append(friction)
  regime=copy.deepcopy(base_query);regime["expected_regimes"]["environment:n3--moving-plane"]="sliding";attacks.append(regime)
  authority=copy.deepcopy(base_query);authority["authority"]["physical_execution_authorized"]=True;attacks.append(authority)
  def rejected(value):
   path=root/(hashlib.sha256(canonical(value)).hexdigest()+".json");path.write_bytes(canonical(value))
   try:compile_paths(solve=path)
   except (MonolithicTwoContactCoulombError,OSError,ValueError):return True
   return False
  gate4=json.loads(paths["gate4"].read_text(encoding="utf-8"));gate4["evidence_identity"]="0"*64;bad=root/"gate4.json";bad.write_bytes(canonical(gate4))
  try:compile_paths(gate4=bad);lineage=False
  except (MonolithicTwoContactCoulombError,OSError,ValueError):lineage=True
  check("cli_relocation_and_contract_lineage_attacks",run.returncode==0 and json.loads(output.read_text(encoding="utf-8"))["monolithic_two_contact_receipt_id"]==r["monolithic_two_contact_receipt_id"] and all(rejected(x) for x in attacks) and lineage)
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round648.monolithic-two-contact-coulomb-evidence.v1","round":648,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"monolithic_two_contact_receipt_id":r["monolithic_two_contact_receipt_id"],"gate4_evidence_identity":r["gate4_evidence_identity"],"selected_regimes":r["selected_regimes"],"normal_complementarity_residual_n_m":r["normal_complementarity_residual_n_m"],"coulomb_cone_residual_n_s":r["coulomb_cone_residual_n_s"],"total_frictional_work_j":r["total_frictional_work_j"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(data/"round-648-monolithic-two-contact-coulomb-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
