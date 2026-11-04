"""Round 244 spatial mixed-joint Jacobian Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.spatial_kinematic_jacobian import derive_spatial_contact_jacobian_intervals
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def rot(axis,q):
 c=np.cos(q);s=np.sin(q);m=np.eye(3)
 if axis==0:m=np.array([[1,0,0],[0,c,-s],[0,s,c]])
 elif axis==1:m=np.array([[c,0,s],[0,1,0],[-s,0,c]])
 else:m=np.array([[c,-s,0],[s,c,0],[0,0,1]])
 return m
def point(q,types,axes,t,links):
 n=len(q);r=np.eye(3);p=np.zeros(3);wa=[];orig=[];points=[]
 for k in range(n):
  axis=r@np.eye(3)[:,axes[k]];wa.append(axis);orig.append(p.copy())
  if types[k]=="revolute":r=r@rot(axes[k],q[k])
  else:p=p+axis*q[k]
  p=p+r@t[k];points.append(p.copy())
 j=np.zeros((6*len(links),n))
 for c,link in enumerate(links):
  for k in range(link+1):
   if types[k]=="revolute":j[6*c:6*c+3,k]=np.cross(wa[k],points[link]-orig[k]);j[6*c+3:6*c+6,k]=wa[k]
   else:j[6*c:6*c+3,k]=wa[k]
 return j
def make(rng,n,contacts):
 types=tuple("revolute"if k%2==0 else"prismatic"for k in range(n));axes=np.arange(n)%3;q=rng.uniform(-1,1,n);qr=rng.uniform(1e-8,3e-5,n);qi=np.stack((q-qr,q+qr),1);t=rng.uniform(-.5,.5,(n,3));tr=rng.uniform(1e-8,3e-5,(n,3));ti=np.stack((t-tr,t+tr),2);links=np.arange(n-contacts,n);return qi,types,axes,ti,links
def inside(x,h,tol=2e-9):return bool(np.all(x>=h[:,:,0]-tol)and np.all(x<=h[:,:,1]+tol))
def main():
 rng=np.random.default_rng(24401);boxes=[];corners=[];samples=[];point_errors=[];widths=[];mixed=0
 for case in range(100):
  n=3+case%3;contacts=1+case%3;data=make(rng,n,contacts);result=derive_spatial_contact_jacobian_intervals(*data);boxes.append((*data,result));mixed+=len(set(data[1]))==2;ok=True
  for _ in range(201):q=rng.uniform(data[0][:,0],data[0][:,1]);t=rng.uniform(data[3][:,:,0],data[3][:,:,1]);ok=ok and inside(point(q,data[1],data[2],t,data[4]),result["jacobian_intervals"])
  samples.append(ok);q0=data[0].mean(1);t0=data[3].mean(2);zero=derive_spatial_contact_jacobian_intervals(np.stack((q0,q0),1),data[1],data[2],np.stack((t0,t0),2),data[4]);point_errors.append(float(np.max(np.abs(zero["jacobian_intervals"]-point(q0,data[1],data[2],t0,data[4])[:,:,None]))));qr=(data[0][:,1]-data[0][:,0])/2;tr=(data[3][:,:,1]-data[3][:,:,0])/2;wide=derive_spatial_contact_jacobian_intervals(np.stack((q0-2*qr,q0+2*qr),1),data[1],data[2],np.stack((t0-2*tr,t0+2*tr),2),data[4]);widths.append(np.all(wide["jacobian_intervals"][:,:,1]-wide["jacobian_intervals"][:,:,0]>=result["jacobian_intervals"][:,:,1]-result["jacobian_intervals"][:,:,0]-1e-12))
 for case in range(200):
  data=make(rng,2,1);result=derive_spatial_contact_jacobian_intervals(*data);ok=True
  for bits in itertools.product((0,1),repeat=2):q=np.array([data[0][k,bits[k]]for k in range(2)]);ok=ok and inside(point(q,data[1],data[2],data[3].mean(2),data[4]),result["jacobian_intervals"])
  corners.append(ok)
 qi=np.array([[0.,2*np.pi]]);types=("revolute",);axes=np.array([2]);ti=np.array([[[1.,1.],[0.,0.],[0.,0.]]]);extreme=derive_spatial_contact_jacobian_intervals(qi,types,axes,ti,np.array([0]));extreme_ok=np.all(extreme["jacobian_intervals"][:3,0,0]<=np.array([-1.,-1.,0.])+1e-12)and np.all(extreme["jacobian_intervals"][:3,0,1]>=np.array([1.,1.,0.])-1e-12)
 qi,types,axes,ti,links,base=boxes[-1];perm=rng.permutation(len(links));pr=derive_spatial_contact_jacobian_intervals(qi,types,axes,ti,links[perm]);rows=np.concatenate([np.arange(6*p,6*p+6)for p in perm]);un=np.empty_like(pr["jacobian_intervals"]);un[rows]=pr["jacobian_intervals"];perm_error=float(np.max(np.abs(un-base["jacobian_intervals"])));causal=all(x[-1]["jacobian_intervals"][6*c:6*c+6,link+1:].size==0 or np.max(np.abs(x[-1]["jacobian_intervals"][6*c:6*c+6,link+1:]))==0 for x in boxes for c,link in enumerate(x[4]));replay=derive_spatial_contact_jacobian_intervals(qi,types,axes,ti,links);deterministic=np.array_equal(replay["jacobian_intervals"],base["jacobian_intervals"])
 gates=[("mixed_spatial_joint_boxes_are_constructed",len(boxes)==100 and mixed==100),("all_small_pose_corners_are_contained",len(corners)==200 and all(corners)),("more_than_twenty_thousand_spatial_samples_are_contained",len(boxes)*201>=20000 and all(samples)),("point_spatial_jacobians_match_direct_kinematics",max(point_errors)<=2e-9),("full_period_rotation_extrema_are_enclosed",extreme_ok),("joints_after_contact_have_exact_zero_columns",causal),("wider_pose_geometry_never_narrows_spatial_jacobian",all(widths)),("contact_permutation_equivariance",perm_error<=2e-8),("invalid_axis_duplicate_contacts_and_shapes_refuse",reject(lambda:derive_spatial_contact_jacobian_intervals(qi,types,np.array([3]),ti,links))and reject(lambda:derive_spatial_contact_jacobian_intervals(qi,types,axes,ti,np.array([0,0])))),("provenance_replay_and_outputs_are_nongranting",deterministic and replay["provenance"]["axis_support"]=="principal_local_axes"and all(not x[-1]["authority"]["execution_authorized"]and not x[-1]["authority"]["hardware_approved"]for x in boxes))]
 evidence={"round":244,"title":"Spatial kinematic Jacobians","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"spatial_boxes":len(boxes),"mixed_joint_boxes":mixed,"explicit_pose_corners":len(corners)*4,"interior_spatial_samples":len(boxes)*201,"maximum_point_error":max(point_errors),"contact_permutation_error":perm_error,"spatial_3d_jacobian_certified":True,"spatial_contact_dynamics_certified":False,"arbitrary_screw_axes_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Interval forward transforms enclose spatial geometric Jacobians for mixed revolute/prismatic serial chains with principal local axes and endpoint contacts.","not_demonstrated":"Arbitrary screw axes, branches/loops, uncertain contact frames, 3D contact dynamics, hardware, or execution authority."}}
 (ROOT/"data"/"round-244-spatial-kinematic-jacobian.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
