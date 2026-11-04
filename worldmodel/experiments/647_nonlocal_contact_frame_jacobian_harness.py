from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.nonlocal_contact_frame_jacobian import NonlocalContactJacobianError,compile_nonlocal_contact_jacobian
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate2=ROOT/"data/round-647-nonlocal-vertex-triangle-closest-point-evidence.json";gate3=ROOT/"data/round-647-swept-nonlocal-vertex-face-ccd-evidence.json";mesh=ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json";sweep=ROOT/"examples/round647_nonlocal_self_contact/swept-nonlocal-ccd-query.json";query_path=ROOT/"examples/round647_nonlocal_self_contact/contact-jacobian-query.json";query=json.loads(query_path.read_text())
 def compile_value(value=query,sweep_value=None,evidence=gate3):
  with tempfile.TemporaryDirectory(prefix="wm647-g4-value-") as temporary:
   root=Path(temporary);qp=root/"query.json";qp.write_bytes(canonical(value));sp=sweep
   if sweep_value is not None:sp=root/"sweep.json";sp.write_bytes(canonical(sweep_value))
   return compile_nonlocal_contact_jacobian(gate2,evidence,mesh,sp,qp)
 def rejected(value=query,sweep_value=None,evidence=gate3):
  try:compile_value(value,sweep_value,evidence)
  except (NonlocalContactJacobianError,OSError,ValueError):return True
  return False
 receipt=compile_nonlocal_contact_jacobian(gate2,gate3,mesh,sweep,query_path);frame=receipt["contact_frame"];jacobian=receipt["contact_jacobian"]
 check("gate3_lineage_and_recomputed_sweep_bound",receipt["gate3_evidence_identity"]=="cfa9935102c9fffcad38599f457f7d414612806c1d13015f4a10bc6636655bb4")
 check("two_sided_contact_contract_verified",receipt["schema"]=="worldmodel.nonlocal-contact-frame-jacobian.v1" and receipt["status"]=="two_sided_contact_jacobian_verified")
 check("certified_impact_geometry_bound",abs(receipt["impact_time_s"]-.0090272059936781)<1e-15 and abs(receipt["contact_distance_m"]-.03)<1e-14)
 check("interior_barycentric_contact_bound",min(receipt["barycentric_coordinates"])>0 and abs(sum(receipt["barycentric_coordinates"])-1)<1e-14)
 check("right_handed_orthonormal_frame",receipt["frame_orthogonality_max_error"]<3e-15 and abs(receipt["frame_handedness"]-1)<1e-14)
 check("three_by_twenty_one_sparse_jacobian",receipt["jacobian_shape"]==[3,21] and receipt["jacobian_nonzero_count"]==36)
 active={0,4,5,6};inactive_zero=all(abs(jacobian[r][3*i+a])==0 for r in range(3) for i in range(7) if i not in active for a in range(3));face_weights=receipt["barycentric_coordinates"];weighted=all(abs(jacobian[r][3*(4+j)+a]+face_weights[j]*jacobian[r][a])<1e-15 for r in range(3) for j in range(3) for a in range(3));check("vertex_face_blocks_and_inactive_sparsity",inactive_zero and weighted)
 expected=[-5.,1.2,-.7];check("relative_frame_velocity_verified",max(abs(a-b) for a,b in zip(receipt["relative_velocity_frame_m_s"],expected))<2e-14)
 check("direct_and_jacobian_projection_agree",receipt["direct_projection_max_error_m_s"]<1e-14)
 check("normal_gap_finite_difference_agrees",receipt["normal_gap_derivative_error_m_s"]<3e-10)
 check("impulse_velocity_power_duality",receipt["power_duality_error_j"]<1e-14)
 check("internal_generalized_impulse_balances",max(abs(x) for x in receipt["net_generalized_impulse_n_s"])<2e-16)
 # Algebraic proper-rotation covariance of geometry-derived frame blocks and velocities.
 rotate=lambda p:[-p[1],p[0],p[2]];directions=[frame["normal"],frame["tangent_1"],frame["tangent_2"]];rotated_d=[rotate(d) for d in directions];vel=query["nodal_velocity_m_s"];rotated_v={n:rotate(v) for n,v in vel.items()};bary=receipt["barycentric_coordinates"];relative=[rotated_v["n0"][a]-sum(bary[j]*rotated_v[["n4","n5","n6"][j]][a] for j in range(3)) for a in range(3)];components=[sum(d[a]*relative[a] for a in range(3)) for d in rotated_d];check("proper_rotation_covariance",max(abs(a-b) for a,b in zip(components,receipt["relative_velocity_frame_m_s"]))<2e-14)
 check("deterministic_receipt",compile_nonlocal_contact_jacobian(gate2,gate3,mesh,sweep,query_path)["contact_jacobian_receipt_id"]==receipt["contact_jacobian_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm647-g4-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_nonlocal_contact_frame_jacobian.py"),"--gate2",str(gate2),"--gate3",str(gate3),"--mesh",str(mesh),"--sweep",str(sweep),"--query",str(query_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["contact_jacobian_receipt_id"]==receipt["contact_jacobian_receipt_id"])
  velocity=copy.deepcopy(query);velocity["nodal_velocity_m_s"]["n6"][0]=float("nan");expected_bad=copy.deepcopy(query);expected_bad["expected_relative_velocity_frame_m_s"][0]=-4.;sweep_bad=json.loads(sweep.read_text());sweep_bad["end_position_m"]["n4"][0]+=.01;authority=copy.deepcopy(query);authority["authority"]["physical_execution_authorized"]=True;gate_value=json.loads(gate3.read_text());gate_value["evidence_identity"]="0"*64;gate_path=root/"gate3.json";gate_path.write_bytes(canonical(gate_value));check("velocity_expected_sweep_authority_and_lineage_attacks_rejected",rejected(velocity) and rejected(expected_bad) and rejected(query,sweep_bad) and rejected(authority) and rejected(query,None,gate_path))
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round647.nonlocal-contact-frame-jacobian-evidence.v1","round":647,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"contact_jacobian_receipt_id":receipt["contact_jacobian_receipt_id"],"gate3_evidence_identity":receipt["gate3_evidence_identity"],"impact_time_s":receipt["impact_time_s"],"jacobian_shape":receipt["jacobian_shape"],"jacobian_nonzero_count":receipt["jacobian_nonzero_count"],"relative_velocity_frame_m_s":receipt["relative_velocity_frame_m_s"],"frame_orthogonality_max_error":receipt["frame_orthogonality_max_error"],"normal_gap_derivative_error_m_s":receipt["normal_gap_derivative_error_m_s"],"power_duality_error_j":receipt["power_duality_error_j"],"repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-647-nonlocal-contact-frame-jacobian-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
