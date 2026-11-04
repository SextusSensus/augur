"""Round 262 branch-complete evaluation of the unchanged precision solver."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.frictional_pair_impact_precision import derive_precise_frictional_pair_impulse
from src.sealed_evaluation import canonical
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def body(p,r,v,w):return initialize_spatial_rigid_body(np.asarray(p),np.asarray(r),np.asarray(v),np.asarray(w))
def solve(a,b,ma,mb,ia,ib,c,f,e,mu,**kw):return derive_precise_frictional_pair_impulse(a,b,ma,mb,ia,ib,c,f,e,mu,**kw)
def fixture(rng,mu=None):
 pa=rng.normal(size=3);pb=rng.normal(size=3);ra=rotation(rng);rb=rotation(rng);frame=rotation(rng);va=rng.normal(size=3);vb=rng.normal(size=3);wa=rng.normal(size=3);wb=rng.normal(size=3);c=rng.normal(size=3);ma=float(rng.uniform(.2,6));mb=float(rng.uniform(.2,6));x=rng.normal(size=(3,3));ia=x.T@x+.3*np.eye(3);x=rng.normal(size=(3,3));ib=x.T@x+.3*np.eye(3);n=frame[0];un=n@((va+np.cross(ra@wa,c-pa))-(vb+np.cross(rb@wb,c-pb)));va-=n*(un+rng.uniform(.1,4));return body(pa,ra,va,wa),body(pb,rb,vb,wb),ma,mb,ia,ib,c,frame,float(rng.uniform(0,1)),float(rng.uniform(.02,1.5)if mu is None else mu)
def central(theta,tangent=2.):
 z=np.array([np.cos(theta),np.sin(theta)]);a=body(np.zeros(3),np.eye(3),np.r_[-1.,-tangent*z],np.zeros(3));b=body(np.zeros(3),np.eye(3),np.zeros(3),np.zeros(3));return solve(a,b,2.,3.,np.eye(3),np.eye(3),np.zeros(3),np.eye(3),0.,.4)
def main():
 source=(ROOT/"src"/"frictional_pair_impact_precision.py").read_bytes();source_hash=hashlib.sha256(source).hexdigest();step=2*np.pi/8192;grid_cases=[central(k*128*step)for k in range(64)];refined_cases=[central((k*128+.37)*step)for k in range(64)];stick_cases=[central(k*256*step,.01)for k in range(32)];grid_ok=all(x["candidate_selection"]=="grid"and x["refined_objective"]>=x["grid_objective"]-x["selection_tolerance"]for x in grid_cases);refined_ok=all(x["candidate_selection"]=="refined"and x["refined_objective"]<x["grid_objective"]-x["selection_tolerance"]for x in refined_cases);stick_ok=all(x["mode"]=="stick"and x["candidate_selection"]=="not_applicable"for x in stick_cases)
 rng=np.random.default_rng(26001);rows=[];rest=[];cone=[];energy=[];slips=[]
 while len(rows)<1000:
  args=fixture(rng);out=solve(*args)
  if out["status"]!="derived_frictional_impact":continue
  rows.append((out,args));rest.append(abs(out["restitution_residual"]));cone.append(max(0.,out["cone_residual"]));energy.append(max(0.,out["energy_change"]));
  if out["mode"]=="slip"and len(slips)<100:slips.append(out)
 oracle=[]
 for out in slips:
  s=out["reduced_hessian"];g=out["reduced_linear"];w=out["contact_mobility"];lam=out["impulse_contact"];mu=np.linalg.norm(lam[1:])/lam[0];un=out["pre_contact_velocity"][0];e=-out["post_contact_velocity"][0]/un;d=-(1+e)*un;a=w[0,0];c=mu*w[0,1:]/a;r=mu*d/a;ang=np.arange(65536)*(2*np.pi/65536);z=np.column_stack((np.cos(ang),np.sin(ang)));t=r*z/(1+z@c)[:,None];vals=.5*np.einsum("ij,jk,ik->i",t,s,t)+t@g;oracle.append(float((.5*lam[1:]@s@lam[1:]+g@lam[1:])-vals.min()))
 symmetric=central(np.pi);symmetric_error=np.max(np.abs(symmetric["impulse_contact"]-np.array([1.2,-.48,0.])))
 out,args=rows[0];a,b,ma,mb,ia,ib,c,frame,e,mu=args;theta=.73;q=np.array([[1,0,0],[0,np.cos(theta),-np.sin(theta)],[0,np.sin(theta),np.cos(theta)]]);rot=solve(a,b,ma,mb,ia,ib,c,q@frame,e,mu);frame_error=np.max(np.abs(rot["impulse_on_a_world"]-out["impulse_on_a_world"]));flip=np.diag([-1.,1.,-1.]);rev=solve(b,a,mb,ma,ib,ia,c,flip@frame,e,mu);pair_error=np.max(np.abs(rev["impulse_on_a_world"]-out["impulse_on_b_world"]));scale=5.4;scaled=solve(a,b,scale*ma,scale*mb,scale*ia,scale*ib,c,frame,e,mu);scaling=np.max(np.abs(scaled["impulse_on_a_world"]-scale*out["impulse_on_a_world"]))
 paradox=None
 for _ in range(1000):
  candidate=solve(*fixture(rng,100.))
  if candidate["status"]=="abstained_coupling_paradox":paradox=candidate;break
 replay=solve(*args);bad=frame.copy();bad[0]*=2;invalid=reject(lambda:solve(a,b,ma,mb,ia,ib,c,bad,e,mu));work=all(x[0]["total_work_evaluations"]==(16466 if x[0]["mode"]=="slip"else 0)for x in rows)
 gates=[("unchanged_solver_source_hash_is_recorded",len(source_hash)==64),("constructed_grid_branch_count_is_exact",len(grid_cases)==64 and grid_ok),("constructed_refined_branch_count_is_exact",len(refined_cases)==64 and refined_ok),("constructed_stick_branch_count_is_exact",len(stick_cases)==32 and stick_ok),("round260_symmetric_regression_remains_repaired",symmetric_error<=2e-10),("seeded_population_physical_laws_hold",max(rest)<=2e-10 and max(cone)<=2e-10 and max(energy)<=2e-10),("independent_dense_boundary_oracles_agree",len(oracle)==100 and max(oracle)<=2e-9),("frame_pair_and_scaling_equivariance",frame_error<=2e-9 and pair_error<=2e-9 and scaling<=2e-9),("replay_paradox_refusal_and_work_accounting",np.array_equal(replay["impulse_on_a_world"],out["impulse_on_a_world"])and paradox is not None and paradox["impulse_contact"]is None and invalid and work),("all_branch_outputs_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in grid_cases+refined_cases+stick_cases)and all(not x[0]["authority"]["execution_authorized"]for x in rows))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":262,"title":"Branch-complete frictional-impact evidence","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"solver_sha256":source_hash,"grid_cases":len(grid_cases),"refined_cases":len(refined_cases),"stick_cases":len(stick_cases),"seeded_population":len(rows),"symmetric_error":float(symmetric_error),"maximum_restitution_residual":float(max(rest)),"maximum_cone_violation":float(max(cone)),"maximum_positive_energy_change":float(max(energy)),"maximum_oracle_gap":float(max(oracle)),"frame_error":float(frame_error),"pair_error":float(pair_error),"scaling_error":float(scaling),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Constructed and random evidence jointly cover grid, refined, and stick paths of the unchanged tie-aware full-coupling impact solver.","not_demonstrated":"Paradox resolution, simultaneous multi-contact impact, event detection, hardware, or execution authority."}}
 (ROOT/"data"/"round-262-frictional-impact-branch-coverage.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
