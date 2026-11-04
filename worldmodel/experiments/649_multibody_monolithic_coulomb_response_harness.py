from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multibody_monolithic_coulomb_response import MultibodyMonolithicCoulombError,compile_multibody_monolithic_coulomb
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 p={"gate5":ROOT/"data/round-649-multibody-coupled-delassus-evidence.json","gate4":ROOT/"data/round-649-multibody-contact-frame-jacobian-evidence.json","gate3":ROOT/"data/round-649-multibody-continuous-event-order-evidence.json","gate2":ROOT/"data/round-649-multibody-contact-candidate-witness-evidence.json","gate1":ROOT/"data/round-649-multibody-contact-graph-scene-contract-evidence.json","predecessor":ROOT/"data/round-648-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json","scene":ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json","candidate_query":ROOT/"examples/round649_multibody_contact_graph/contact-candidate-query.json","event_query":ROOT/"examples/round649_multibody_contact_graph/continuous-event-order-query.json","jacobian_query":ROOT/"examples/round649_multibody_contact_graph/contact-jacobian-query.json","delassus_query":ROOT/"examples/round649_multibody_contact_graph/coupled-delassus-query.json","response_query":ROOT/"examples/round649_multibody_contact_graph/monolithic-coulomb-response-query.json"};names=tuple(p);q=json.loads(p["response_query"].read_text(encoding="utf-8"))
 def compile_value(value=q,g5=p["gate5"]):
  with tempfile.TemporaryDirectory(prefix="wm649-g6-value-") as t:
   x=Path(t)/"query.json";x.write_bytes(canonical(value));return compile_multibody_monolithic_coulomb(g5,*[p[n] for n in names[1:-1]],x)
 def rejected(value=q,g5=p["gate5"]):
  try:compile_value(value,g5)
  except (MultibodyMonolithicCoulombError,OSError,ValueError):return True
  return False
 r=compile_multibody_monolithic_coulomb(*[p[n] for n in names]);imp=r["contact_impulse_frame_n_s"];post=r["post_contact_velocity_frame_m_s"]
 check("gate5_identity_and_receipt_bound",r["gate_5_evidence_identity"]=="1ef53fe3036d4c641b1d7b0caf52d10c8f6a698b50995cbf2f18acbb348b4310" and r["multibody_delassus_receipt_id"]=="f2b956207a6374bf6539cc2b5b92809b5923f935e4951079898ccdc3606229e6")
 check("joint_response_contract_verified",r["schema"]=="worldmodel.multibody-monolithic-coulomb-response.v1" and r["status"]=="joint_normals_coulomb_rigid_angular_response_verified")
 check("both_contacts_solved_monolithically",r["contact_order"]==["environment:sphere--moving-ceiling","interbody:sphere--chain-face"] and not r["sequential_overwrite_used"])
 check("both_contacts_select_sliding",r["selected_regimes"]==["sliding","sliding"] and r["feasible_active_set_count"]>=1)
 check("both_normal_impulses_positive",imp[0]>0 and imp[3]>0)
 check("both_post_normal_speeds_closed",abs(post[0])<=1e-9 and abs(post[3])<=1e-9)
 check("normal_complementarity_certified",r["normal_complementarity_residual_n_m"]<=1e-9)
 check("both_coulomb_disks_saturated",r["coulomb_cone_residual_n_s"]<=1e-9)
 check("maximum_dissipation_directions",max(r["maximum_dissipation_alignment_residuals"])<=1e-5)
 check("friction_is_dissipative",all(x<=1e-10 for x in r["frictional_work_j"]) and r["total_frictional_work_j"]<0)
 check("rigid_linear_and_angular_response_present",sum(x*x for x in r["rigid_linear_velocity_change_m_s"])>1 and sum(x*x for x in r["rigid_angular_velocity_change_rad_s"])>1)
 check("deformable_response_present",r["deformable_velocity_change_norm_m_s"]>1e-3)
 check("bounded_analytical_nonexecuting_boundary",r["simulation_step_computed"] and not any(r[n] for n in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_multibody_monolithic_coulomb(*[p[n] for n in names])["multibody_coulomb_response_receipt_id"]==r["multibody_coulomb_response_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm649-g6-") as t:
  root=Path(t);out=root/"deep/output.json";cmd=[sys.executable,str(ROOT/"build_multibody_monolithic_coulomb_response.py")]
  for n,x in p.items():cmd.extend(["--"+n.replace("_","-"),str(x)])
  cmd.extend(["--output",str(out)]);run=subprocess.run(cmd,cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text(encoding="utf-8"))["multibody_coulomb_response_receipt_id"]==r["multibody_coulomb_response_receipt_id"])
  regime=copy.deepcopy(q);regime["expected_regimes"]["interbody:sphere--chain-face"]="sticking";friction=copy.deepcopy(q);friction["friction_coefficients"]["environment:sphere--moving-ceiling"]=-.3;authority=copy.deepcopy(q);authority["authority"]["physical_execution_authorized"]=True;g=json.loads(p["gate5"].read_text(encoding="utf-8"));g["evidence_identity"]="0"*64;bad=root/"gate5.json";bad.write_bytes(canonical(g));check("regime_friction_authority_and_lineage_attacks_rejected",rejected(regime) and rejected(friction) and rejected(authority) and rejected(g5=bad))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round649.multibody-monolithic-coulomb-response-evidence.v1","round":649,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multibody_coulomb_response_receipt_id":r["multibody_coulomb_response_receipt_id"],"gate_5_evidence_identity":r["gate_5_evidence_identity"],"selected_regimes":r["selected_regimes"],"normal_complementarity_residual_n_m":r["normal_complementarity_residual_n_m"],"coulomb_cone_residual_n_s":r["coulomb_cone_residual_n_s"],"maximum_dissipation_alignment_residuals":r["maximum_dissipation_alignment_residuals"],"total_frictional_work_j":r["total_frictional_work_j"],"rigid_angular_velocity_change_rad_s":r["rigid_angular_velocity_change_rad_s"],"deformable_velocity_change_norm_m_s":r["deformable_velocity_change_norm_m_s"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-649-multibody-monolithic-coulomb-response-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
