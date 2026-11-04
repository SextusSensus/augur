from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.boundary_face_friction_quadrature import SurfaceFrictionQuadratureError,compile_boundary_face_friction_quadrature

def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate5=ROOT/"data/round-646-monolithic-equality-contact-solve-evidence.json";mesh=ROOT/"examples/round646_multielement_mechanics/conforming-tetrahedral-mesh.json";base=json.loads((ROOT/"examples/round646_multielement_mechanics/surface-friction-quadrature-request.json").read_text())
 with tempfile.TemporaryDirectory(prefix="wm646-g6-") as temporary:
  root=Path(temporary);request_path=root/"request.json"
  def write(v):request_path.write_bytes(canonical(v))
  def run(v,g5=gate5):write(v);return compile_boundary_face_friction_quadrature(g5,mesh,request_path)
  def rejected(v,g5=gate5):
   try:run(v,g5)
   except (SurfaceFrictionQuadratureError,OSError,ValueError):return True
   return False
  receipt=run(base);points=receipt["quadrature_points"]
  check("gate5_monolithic_lineage_bound",receipt["gate5_evidence_identity"]=="8b62b5c81c5ed19fefb116c961239555abace5f078f10e7e524f7e84c1192a46")
  check("oriented_boundary_face_verified",receipt["face_node_ids"]==["n0","n2","n1"] and receipt["incident_element_id"]=="e0")
  check("surface_area_normal_and_zero_gap_verified",receipt["face_area_m2"]==.5 and receipt["outward_surface_normal"]==[0.,0.,-1.] and receipt["contact_normal"]==[0.,0.,1.] and receipt["maximum_initial_gap_m"]==0.)
  check("degree2_quadrature_weights_partition_unity",len(points)==3 and abs(receipt["quadrature_weight_sum_m2"]-.5)<1e-15 and receipt["partition_of_unity_residual"]<1e-15)
  check("degree2_surface_moments_exact",receipt["degree2_moment_max_error"]<1e-15)
  check("linear_velocity_interpolation_verified",all(np.max(np.abs(np.asarray(q["relative_velocity_m_s"])-np.asarray([.4,-.3,-.1])))<1e-15 for q in points))
  check("positive_normal_surface_impulse_verified",np.max(np.abs(np.asarray(receipt["normal_impulse_n_s"])-np.asarray([0.,0.,6.])))<1e-14 and all(abs(q["normal_velocity_m_s"]+.1)<1e-15 for q in points))
  check("coulomb_cone_and_maximum_dissipation_verified",receipt["coulomb_maximum_dissipation_verified"] and receipt["maximum_coulomb_cone_residual_n_s_m2"]<1e-12 and all(q["regime"]=="sliding" for q in points))
  check("sliding_traction_opposes_velocity",all(np.dot(q["tangential_impulse_density_n_s_m2"],q["relative_velocity_m_s"])<0 for q in points))
  zero=copy.deepcopy(base)
  for n in zero["nodal_relative_velocity_m_s"]:zero["nodal_relative_velocity_m_s"][n]=[0.,0.,-.1]
  stuck=run(zero);frictionless=copy.deepcopy(base);frictionless["friction_coefficient"]=0.;free=run(frictionless);check("sliding_zero_slip_and_frictionless_regimes",all(q["regime"]=="stick_zero_slip" for q in stuck["quadrature_points"]) and stuck["tangential_impulse_n_s"]==[0.,0.,0.] and all(q["regime"]=="frictionless" for q in free["quadrature_points"]) and free["tangential_impulse_n_s"]==[0.,0.,0.])
  receipt=run(base);check("integrated_surface_impulse_verified",np.max(np.abs(np.asarray(receipt["tangential_impulse_n_s"])-np.asarray([-2.4,1.8,0.])))<1e-14 and np.max(np.abs(np.asarray(receipt["total_surface_impulse_n_s"])-np.asarray([-2.4,1.8,6.])))<1e-14)
  check("conservative_shape_function_nodal_transfer",all(np.max(np.abs(np.asarray(receipt["nodal_impulses_n_s"][n])-np.asarray([-.8,.6,2.])))<1e-14 for n in ("n0","n2","n1")))
  check("surface_resultant_and_moment_balance",receipt["surface_impulse_balance_residual_n_s"]<1e-14 and receipt["surface_moment_balance_residual_n_s_m"]<1e-14 and np.max(np.abs(np.asarray(receipt["surface_impulse_moment_n_s_m"])-np.asarray([2.,-2.,1.4])))<1e-14)
  check("frictional_work_and_rotation_covariance",abs(receipt["frictional_work_j"]+1.5)<1e-14 and receipt["rotation_covariance_max_error"]<1e-14)
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_boundary_face_friction_quadrature.py"),"--gate5-evidence",str(gate5),"--mesh",str(mesh),"--request",str(request_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["surface_quadrature_receipt_id"]==receipt["surface_quadrature_receipt_id"] and run(base)["surface_quadrature_receipt_id"]==receipt["surface_quadrature_receipt_id"])
  fake=root/"gate5.json";fv=json.loads(gate5.read_text());fv["evidence_identity"]="0"*64;fake.write_bytes(canonical(fv));a=rejected(base,fake);changed=copy.deepcopy(base);changed["face_node_ids"]=["n1","n2","n3"];changed["nodal_relative_velocity_m_s"]={n:[.4,-.3,-.1] for n in changed["face_node_ids"]};b=rejected(changed);changed=copy.deepcopy(base);changed["normal_impulse_density_n_s_m2"]=-1.;c=rejected(changed);changed=copy.deepcopy(base);changed["friction_coefficient"]=11.;d=rejected(changed);changed=copy.deepcopy(base);changed["authority"]["hardware_dispatch_permitted"]=True;e=rejected(changed);check("lineage_interior_pressure_friction_authority_attacks_rejected",a and b and c and d and e)
  write(base);passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round646.boundary-face-friction-quadrature-evidence.v1","round":646,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"surface_quadrature_receipt_id":receipt["surface_quadrature_receipt_id"],"gate5_evidence_identity":receipt["gate5_evidence_identity"],"face_area_m2":receipt["face_area_m2"],"quadrature_point_count":len(points),"normal_impulse_n_s":receipt["normal_impulse_n_s"],"tangential_impulse_n_s":receipt["tangential_impulse_n_s"],"frictional_work_j":receipt["frictional_work_j"],"degree2_moment_max_error":receipt["degree2_moment_max_error"],"surface_impulse_balance_residual_n_s":receipt["surface_impulse_balance_residual_n_s"],"surface_moment_balance_residual_n_s_m":receipt["surface_moment_balance_residual_n_s_m"],"rotation_covariance_max_error":receipt["rotation_covariance_max_error"],"surface_quadrature_verified":True,"coulomb_maximum_dissipation_verified":True,"conservative_nodal_transfer_verified":True,"repository_fixture_only":True,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-boundary-face-friction-quadrature-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())
