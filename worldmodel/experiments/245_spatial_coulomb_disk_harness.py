"""Round 245 spatial Coulomb-disk Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.spatial_coulomb_contact import solve_spatial_coulomb_contact
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def main():
 rng=np.random.default_rng(24501);separation=[];stick=[];slip=[];kkt=[];objectives=[];zero=[];rotation=[];scalar=[];replay=[]
 for case in range(1000):
  b=rng.normal(size=(2,2));att=b.T@b+.3*np.eye(2);ann=rng.uniform(.2,3.);a=np.zeros((3,3));a[0,0]=ann;a[1:,1:]=att;dn=rng.uniform(-2,2);dt=rng.normal(size=2)*rng.uniform(0,8);mu=rng.uniform(0,1.2);out=solve_spatial_coulomb_contact(a,np.r_[dn,dt],mu);objectives.append(out["objective"]);kkt.append(out["kkt_residual"])
  if dn<=0:separation.append(np.max(np.abs(out["impulse"])))
  elif out["mode"]=="stick":stick.append(max(abs(out["contact_velocity"][1]),abs(out["contact_velocity"][2])))
  elif out["mode"]=="slip":slip.append(abs(np.linalg.norm(out["tangential_impulse"])-mu*out["normal_impulse"]))
  z=solve_spatial_coulomb_contact(a,np.r_[max(dn,.1),dt],0.);zero.append(np.linalg.norm(z["tangential_impulse"]));theta=rng.uniform(-np.pi,np.pi);q=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]]);ar=np.zeros((3,3));ar[0,0]=ann;ar[1:,1:]=q@att@q.T;rr=solve_spatial_coulomb_contact(ar,np.r_[dn,q@dt],mu);rotation.append(float(np.max(np.abs(rr["impulse"]-np.r_[out["normal_impulse"],q@out["tangential_impulse"]]))));diag=np.diag([ann,rng.uniform(.2,3.),1.]);sd=np.array([max(dn,.1),rng.uniform(-5,5),0.]);so=solve_spatial_coulomb_contact(diag,sd,mu);expected=np.clip(sd[1]/diag[1,1],-mu*so["normal_impulse"],mu*so["normal_impulse"]);scalar.append(abs(so["tangential_impulse"][0]-expected));again=solve_spatial_coulomb_contact(a,np.r_[dn,dt],mu);replay.append(np.array_equal(out["impulse"],again["impulse"]))
 coupled=np.eye(3);coupled[0,1]=coupled[1,0]=.1;gates=[("global_separation_is_exact_zero",max(separation)==0.),("stick_has_zero_tangent_velocity",len(stick)>=20 and max(stick)<=2e-10),("slip_saturates_circular_friction_disk",len(slip)>=100 and max(slip)<=2e-10),("tangential_kkt_residual_is_bounded",max(kkt)<=2e-10),("zero_friction_has_zero_tangent_impulse",max(zero)==0.),("accepted_contacts_are_passive",max(objectives)<=1e-10),("tangent_plane_rotation_equivariance",max(rotation)<=2e-9),("scalar_tangent_reduction_matches_clipping",max(scalar)<=2e-10),("replay_is_deterministic_and_coupling_refuses",all(replay)and reject(lambda:solve_spatial_coulomb_contact(coupled,np.ones(3),.5))),("invalid_inputs_and_outputs_are_nongranting",reject(lambda:solve_spatial_coulomb_contact(np.zeros((3,3)),np.ones(3),.5))and not out["authority"]["execution_authorized"]and not out["authority"]["hardware_approved"])]
 evidence={"round":245,"title":"Spatial Coulomb-disk contact","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_cases":1000,"separation_cases":len(separation),"stick_cases":len(stick),"slip_cases":len(slip),"maximum_kkt_residual":max(kkt),"maximum_slip_radius_error":max(slip),"maximum_rotation_error":max(rotation),"maximum_scalar_reduction_error":max(scalar),"maximum_objective":max(objectives),"spatial_contact_dynamics_certified":True,"normal_tangent_coupling_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A normal-first single 3D point contact solves maximum-dissipation friction in a circular two-tangent Coulomb disk for block-orthogonal effective operators.","not_demonstrated":"Normal-tangent coupling, multiple spatial contacts, rolling/torsional friction, persistence, hardware, or execution authority."}}
 (ROOT/"data"/"round-245-spatial-coulomb-disk.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
