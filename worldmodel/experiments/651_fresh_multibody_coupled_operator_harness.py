from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_multibody_coupled_operator import FreshCoupledOperatorError,compile_fresh_coupled_operator
from src.nonlocal_tetrahedral_chain_contract import canonical
FG3=ROOT/"data/round-651-fresh-multibody-contact-frame-jacobian-evidence.json";FG2=ROOT/"data/round-651-fresh-multibody-contact-geometry-evidence.json";FG1=ROOT/"data/round-651-fresh-multibody-state-reconciliation-evidence.json";SEAL=ROOT/"data/round-650-packaging-regression-seal-evidence.json";G3=ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json";G2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";G1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";REQ=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";EX=ROOT/"examples";EV=ROOT/"data";D=ROOT/"examples/round650_embodied_action_planning";A=D/"actuator-action.json";EQ=D/"action-conditioned-event-query.json";TQ=D/"action-conditioned-coupled-transition-query.json";R=ROOT/"examples/round651_fresh_state_revalidation";RQ=R/"fresh-observation-reconciliation-query.json";GQ=R/"fresh-contact-geometry-query.json";JQ=R/"fresh-contact-jacobian-query.json";MESH=ROOT/"examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json";SCENE=ROOT/"examples/round649_multibody_contact_graph/multibody-scene.json";Q=R/"fresh-coupled-operator-query.json"
def compile(q=Q,g3=FG3):return compile_fresh_coupled_operator(g3,FG2,FG1,SEAL,G3,G2,G1,REQ,EX,EV,A,EQ,TQ,RQ,GQ,JQ,MESH,SCENE,q)
def main()->int:
 r=compile();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate3_lineage_and_receipt_bound",r["gate_3_evidence_identity"]=="0931f848cfb14dc3a77d9e43f1a5e8b5a5501ccf6a08b880462fd452ea63368a" and bool(r["fresh_contact_jacobian_receipt_id"]))
 ck("fresh_sequence_41_operator_bound",r["state_sequence"]==41 and r["fresh_edge_length_range_m"][0]<1<r["fresh_edge_length_range_m"][1])
 ck("complete_27d_mass_metric_compliance",r["generalized_dimension"]==27 and all(len(r[x])==27 and all(len(row)==27 for row in r[x]) for x in ("mass_matrix_kg","effective_metric","compliance_operator")))
 ck("declared_deformable_mass_and_topology",r["deformable_edge_count"]==15 and abs(r["deformable_mass_kg"]-1166.6666666666667)<1e-12)
 ck("declared_rigid_mass_and_inertia",r["rigid_mass_kg"]==2. and r["rigid_world_inertia_kg_m2"]==[[.008,0.,0.],[0.,.008,0.],[0.,0.,.008]])
 ck("effective_metric_symmetric_positive_definite",r["minimum_effective_metric_eigenvalue"]>=.001 and r["maximum_effective_metric_symmetry_error"]<=1e-12)
 ck("compliance_symmetric_inverse_closure",r["maximum_compliance_symmetry_error"]<=1e-12 and r["inverse_closure_error"]<=1e-10)
 ck("dimensioned_6d_delassus",r["contact_dimension"]==6 and len(r["delassus_operator"])==6 and all(len(x)==6 for x in r["delassus_operator"]))
 ck("delassus_symmetric_positive_definite",r["minimum_delassus_eigenvalue_kg_inverse"]>=1e-6 and r["maximum_delassus_symmetry_error"]<=1e-12)
 ck("cross_contact_coupling_material",r["cross_contact_block_frobenius_kg_inverse"]>=.01)
 ck("angular_inertia_materially_contributes",r["angular_inertia_contribution_frobenius_kg_inverse"]>=1.)
 ck("off_diagonal_terms_change_response",r["off_diagonal_response_delta_norm_m_s"]>=.001)
 ck("contact_generalized_quadratic_duality",r["mass_contact_duality_error_j"]<=1e-12 and abs(r["contact_quadratic_j"]-r["generalized_compliance_quadratic_j"])<=1e-12)
 ck("proper_rotation_covariance",r["maximum_rotation_covariance_error"]<=1e-10)
 ck("operator_only_nonexecuting_boundary",not any(r[x] for x in ("contact_response_solved","simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm651-g4-") as td:
  td=Path(td);out=td/"o.json";args=[sys.executable,str(ROOT/"build_fresh_coupled_operator.py"),"--fresh-gate3",str(FG3),"--fresh-gate2",str(FG2),"--fresh-gate1",str(FG1),"--seal",str(SEAL),"--gate3",str(G3),"--gate2",str(G2),"--action-gate1",str(G1),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--action",str(A),"--event-query",str(EQ),"--transition-query",str(TQ),"--reconciliation-query",str(RQ),"--geometry-query",str(GQ),"--jacobian-query",str(JQ),"--mesh",str(MESH),"--scene",str(SCENE),"--operator-query",str(Q),"--output",str(out)];run=subprocess.run(args,capture_output=True,text=True,timeout=120);q=json.loads(Q.read_text());att=[]
  for mut in (lambda x:x.__setitem__("effective_step_s",-.001),lambda x:x.__setitem__("deformable_tangent_model","reference_laplacian"),lambda x:x.__setitem__("mass_model","identity"),lambda x:x.__setitem__("minimum_cross_contact_block_frobenius_kg_inverse",10.),lambda x:x.__setitem__("maximum_inverse_closure_error",1e-20),lambda x:x["covariance_rotation"].__setitem__(0,[1.,0.,0.]),lambda x:x["authority"].__setitem__("physical_execution_authorized",True)):
   z=copy.deepcopy(q);mut(z);p=td/f"q{len(att)}.json";p.write_bytes(canonical(z))
   try:compile(p);att.append(False)
   except (FreshCoupledOperatorError,ValueError,OSError):att.append(True)
  bad=json.loads(FG3.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad.json";bp.write_bytes(canonical(bad))
  try:compile(Q,bp);att.append(False)
  except (FreshCoupledOperatorError,ValueError,OSError):att.append(True)
  ck("determinism_cli_and_step_tangent_mass_threshold_inverse_covariance_authority_lineage_controls",compile()["fresh_coupled_operator_receipt_id"]==r["fresh_coupled_operator_receipt_id"] and run.returncode==0 and json.loads(out.read_text())["fresh_coupled_operator_receipt_id"]==r["fresh_coupled_operator_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);ev={"schema":"worldmodel.round651.fresh-multibody-coupled-operator-evidence.v1","round":651,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"fresh_coupled_operator_receipt_id":r["fresh_coupled_operator_receipt_id"],"gate_3_evidence_identity":r["gate_3_evidence_identity"],"state_sequence":41,"minimum_effective_metric_eigenvalue":r["minimum_effective_metric_eigenvalue"],"minimum_delassus_eigenvalue_kg_inverse":r["minimum_delassus_eigenvalue_kg_inverse"],"cross_contact_block_frobenius_kg_inverse":r["cross_contact_block_frobenius_kg_inverse"],"angular_inertia_contribution_frobenius_kg_inverse":r["angular_inertia_contribution_frobenius_kg_inverse"],"off_diagonal_response_delta_norm_m_s":r["off_diagonal_response_delta_norm_m_s"],"inverse_closure_error":r["inverse_closure_error"],"mass_contact_duality_error_j":r["mass_contact_duality_error_j"],"maximum_rotation_covariance_error":r["maximum_rotation_covariance_error"],"repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};ev["evidence_identity"]=hashlib.sha256(canonical(ev)).hexdigest();(ROOT/"data/round-651-fresh-multibody-coupled-operator-evidence.json").write_bytes(canonical(ev));assert passed==16,json.dumps(ev,indent=2);print(json.dumps(ev,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
