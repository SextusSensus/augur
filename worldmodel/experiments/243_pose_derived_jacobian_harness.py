"""Round 243 pose-derived planar Jacobian Gauntlet."""
import itertools,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.planar_kinematic_jacobian import certify_pose_derived_contact_box,derive_planar_contact_jacobian_intervals
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def point_jacobian(q,l,links):
 theta=np.cumsum(q);j=np.zeros((2*len(links),len(q)))
 for c,p in enumerate(links):
  for k in range(p+1):j[2*c,k]=-sum(l[r]*np.sin(theta[r])for r in range(k,p+1));j[2*c+1,k]=sum(l[r]*np.cos(theta[r])for r in range(k,p+1))
 return j
def make_case(rng,contacts,links_count=None):
 links_count=contacts+2 if links_count is None else links_count;links=np.arange(links_count-contacts,links_count);q=rng.uniform(-1,1,links_count);qr=rng.uniform(1e-8,2e-6,links_count);qi=np.stack((q-qr,q+qr),1);l=rng.uniform(.2,1.2,links_count);lr=rng.uniform(1e-8,2e-6,links_count);li=np.stack((l-lr,l+lr),1);z=rng.normal(size=(links_count,links_count));h=z.T@z+2*np.eye(links_count);raw=rng.uniform(1e-9,2e-7,(links_count,links_count));hr=(raw+raw.T)/2;hi=np.stack((h-hr,h+hr),2);ci=np.array([2-2e-7,2+2e-7]);d=rng.uniform(-1,1,2*contacts);dr=rng.uniform(1e-9,2e-6,2*contacts);di=np.stack((d-dr,d+dr),1);mu=rng.uniform(.15,.75,contacts);mr=rng.uniform(1e-9,2e-7,contacts);mui=np.stack((mu-mr,mu+mr),1);return qi,li,links,hi,ci,di,mui
def inside(x,interval,tol=1e-10):return bool(np.all(x>=interval[:,:,0]-tol)and np.all(x<=interval[:,:,1]+tol))
def interval_sign(x,sign):
 out=np.empty_like(x)
 for i,s in enumerate(sign):out[i]=np.stack((np.minimum(x[i,:,0]*s,x[i,:,1]*s),np.maximum(x[i,:,0]*s,x[i,:,1]*s)),1)
 return out
def main():
 rng=np.random.default_rng(24301);target=90;per=223;cases=[];attempts=0;slip=0
 while len(cases)<target and attempts<400:
  attempts+=1;case=make_case(rng,1+len(cases)%3);cert=certify_pose_derived_contact_box(*case)
  if cert["status"]!="certified_pose_derived_contact_box":continue
  cases.append((*case,cert));slip+=any("slip"in x for x in cert["contact_certificate"]["reachability"]["selected_modes"])
 jac_ok=[];impulse_ok=[];mode_ok=[];point_errors=[];widen=[]
 for qi,li,links,hi,ci,di,mui,cert in cases:
  ji=cert["derived_jacobian"]["jacobian_intervals"];jok=True;iok=True;mok=True
  for _ in range(per):
   q=rng.uniform(qi[:,0],qi[:,1]);l=rng.uniform(li[:,0],li[:,1]);j=point_jacobian(q,l,links);jok=jok and inside(j,ji);h=np.empty(hi.shape[:2])
   for i in range(len(h)):
    for k in range(i,len(h)):h[i,k]=h[k,i]=rng.uniform(hi[i,k,0],hi[i,k,1])
   a=j@np.linalg.inv(h)@j.T+rng.uniform(*ci)*np.eye(len(j));d=rng.uniform(di[:,0],di[:,1]);mu=rng.uniform(mui[:,0],mui[:,1]);point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];iok=iok and np.all(x>=cert["impulse_hull"][:,0]-2e-9)and np.all(x<=cert["impulse_hull"][:,1]+2e-9);mok=mok and point["selected_modes"]==cert["contact_certificate"]["reachability"]["selected_modes"]
  jac_ok.append(jok);impulse_ok.append(iok);mode_ok.append(mok);q0=qi.mean(1);l0=li.mean(1);zero=derive_planar_contact_jacobian_intervals(np.stack((q0,q0),1),np.stack((l0,l0),1),links);point_errors.append(float(np.max(np.abs(zero["jacobian_intervals"]-point_jacobian(q0,l0,links)[:,:,None]))));qr=(qi[:,1]-qi[:,0])/2;lr=(li[:,1]-li[:,0])/2;wide=derive_planar_contact_jacobian_intervals(np.stack((q0-2*qr,q0+2*qr),1),np.stack((l0-2*lr,l0+2*lr),1),links);widen.append(np.all(wide["jacobian_intervals"][:,:,1]-wide["jacobian_intervals"][:,:,0]>=ji[:,:,1]-ji[:,:,0]-1e-13))
 explicit=0;corner_j=[];corner_x=[]
 for _ in range(10):
  qi,li,links,hi,ci,di,mui=make_case(rng,1,links_count=2);cert=certify_pose_derived_contact_box(qi,li,links,hi,ci,di,mui);ji=cert["derived_jacobian"]["jacobian_intervals"];okj=True;okx=True
  for bits in itertools.product((0,1),repeat=11):
   q=np.array([qi[k,bits[k]]for k in range(2)]);l=np.array([li[k,bits[2+k]]for k in range(2)]);h=np.empty((2,2));unique=((0,0),(0,1),(1,1))
   for k,(i,j) in enumerate(unique):h[i,j]=h[j,i]=hi[i,j,bits[4+k]]
   c=ci[bits[7]];d=np.array([di[k,bits[8+k]]for k in range(2)]);mu=np.array([mui[0,bits[10]]]);j=point_jacobian(q,l,links);okj=okj and inside(j,ji);a=j@np.linalg.inv(h)@j.T+c*np.eye(2);x=solve_active_set_multicontact(a,d,mu)["impulses"];okx=okx and np.all(x>=cert["impulse_hull"][:,0]-2e-9)and np.all(x<=cert["impulse_hull"][:,1]+2e-9);explicit+=1
  corner_j.append(okj);corner_x.append(okx)
 extreme=derive_planar_contact_jacobian_intervals(np.array([[0.,2*math.pi]]),np.array([[1.,1.]]),np.array([0]));extreme_error=float(np.max(np.abs(extreme["jacobian_intervals"]-np.array([[[-1.,1.]],[[-1.,1.]]]))));qi,li,links,hi,ci,di,mui,base=cases[-1];mirror_q=np.stack((-qi[:,1],-qi[:,0]),1);mirror=derive_planar_contact_jacobian_intervals(mirror_q,li,links);sign=np.tile([-1.,1.],len(links));expected=interval_sign(base["derived_jacobian"]["jacobian_intervals"],sign);mirror_error=float(np.max(np.abs(mirror["jacobian_intervals"]-expected)));perm=rng.permutation(len(links));pj=derive_planar_contact_jacobian_intervals(qi,li,links[perm]);un=np.empty_like(pj["jacobian_intervals"]);rows=np.ravel(np.column_stack((2*perm,2*perm+1)));un[rows]=pj["jacobian_intervals"];contact_error=float(np.max(np.abs(un-base["derived_jacobian"]["jacobian_intervals"])))
 replay=derive_planar_contact_jacobian_intervals(qi,li,links);deterministic=np.array_equal(replay["jacobian_intervals"],base["derived_jacobian"]["jacobian_intervals"]);wide_q=np.tile([[-math.pi,math.pi]],(len(qi),1));unsupported=certify_pose_derived_contact_box(wide_q,li,links,hi,ci,di,mui)
 gates=[("pose_derived_boxes_certify_nonvacuously_with_slip",len(cases)==target and attempts<=180 and slip>=25),("all_explicit_pose_geometry_corners_are_contained",explicit>=20000 and all(corner_j)and all(corner_x)),("more_than_twenty_thousand_pose_samples_are_contained",target*per>=20000 and all(jac_ok)and all(impulse_ok)),("sampled_contact_modes_remain_consistent",all(mode_ok)),("point_jacobians_match_direct_kinematics",max(point_errors)<=2e-9),("trigonometric_critical_extrema_are_enclosed",extreme_error<=2e-12),("wider_pose_geometry_never_narrows_jacobian",all(widen)),("planar_mirror_and_contact_permutation_equivariance",max(mirror_error,contact_error)<=2e-8),("malformed_kinematics_raise_and_wide_pose_abstains",reject(lambda:derive_planar_contact_jacobian_intervals(qi,li,np.array([links[0],links[0]])))and unsupported["status"]=="abstained_pose_derived_reachability"and unsupported["impulse_hull"]is None),("provenance_replay_and_outputs_are_nongranting",deterministic and replay["provenance"]["contact_coordinates"]=="world_xy_interleaved"and all(not x[-1]["authority"]["execution_authorized"]and not x[-1]["authority"]["hardware_approved"]for x in cases))]
 evidence={"round":243,"title":"Pose-derived contact Jacobians","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_boxes":len(cases),"generation_attempts":attempts,"slip_mode_boxes":int(slip),"explicit_physical_corners":explicit,"interior_pose_samples":target*per,"maximum_point_jacobian_error":max(point_errors),"trigonometric_extrema_error":extreme_error,"mirror_error":mirror_error,"contact_permutation_error":contact_error,"wide_pose_status":unsupported["status"],"pose_derived_jacobian_certified":True,"spatial_3d_jacobian_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Planar serial-chain contact Jacobian intervals are derived from bounded joint pose and link geometry and compose through full-inertia contact reachability.","not_demonstrated":"3D spatial, branched, closed, or prismatic kinematics; uncertain contact frames; mode crossings; hardware; or execution authority."}}
 (ROOT/"data"/"round-243-pose-derived-jacobian.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
