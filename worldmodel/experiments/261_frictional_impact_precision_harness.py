"""Round 261 tie-aware frictional-impact precision Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.frictional_pair_impact_precision import derive_precise_frictional_pair_impulse
from src.pair_collision_impulse import derive_frictionless_pair_impulse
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
def main():
 rng=np.random.default_rng(26001);rows=[];rest=[];cone=[];energy=[];selection=set();slips=[];nonworse=[]
 while len(rows)<1000:
  args=fixture(rng);out=solve(*args)
  if out["status"]!="derived_frictional_impact":continue
  rows.append((out,args));rest.append(abs(out["restitution_residual"]));cone.append(max(0.,out["cone_residual"]));energy.append(max(0.,out["energy_change"]));selection.add(out["candidate_selection"])
  if out["mode"]=="slip":nonworse.append((.5*out["impulse_contact"][1:]@out["reduced_hessian"]@out["impulse_contact"][1:]+out["reduced_linear"]@out["impulse_contact"][1:])-min(out["grid_objective"],out["refined_objective"]));
  if out["mode"]=="slip"and len(slips)<100:slips.append(out)
 oracle=[]
 for out in slips:
  s=out["reduced_hessian"];g=out["reduced_linear"];w=out["contact_mobility"];lam=out["impulse_contact"];mu=np.linalg.norm(lam[1:])/lam[0];un=out["pre_contact_velocity"][0];e=-out["post_contact_velocity"][0]/un;d=-(1+e)*un;a=w[0,0];c=mu*w[0,1:]/a;r=mu*d/a;ang=np.arange(65536)*(2*np.pi/65536);z=np.column_stack((np.cos(ang),np.sin(ang)));t=r*z/(1+z@c)[:,None];vals=.5*np.einsum("ij,jk,ik->i",t,s,t)+t@g;actual=.5*lam[1:]@s@lam[1:]+g@lam[1:];oracle.append(float(actual-vals.min()))
 args=fixture(rng,0.);fr=solve(*args);a,b,ma,mb,ia,ib,c,frame,e,_=args;ref=derive_frictionless_pair_impulse(a,b,ma,mb,ia,ib,c,frame[0],e);fr_error=np.max(np.abs(fr["impulse_on_a_world"]-ref["impulse_on_a_world"]))
 a=body(np.zeros(3),np.eye(3),[-1.,2.,0.],np.zeros(3));b=body(np.zeros(3),np.eye(3),np.zeros(3),np.zeros(3));frame=np.eye(3);central=solve(a,b,2.,3.,np.eye(3),np.eye(3),np.zeros(3),frame,0.,.4);block_error=np.max(np.abs(central["impulse_contact"]-np.array([1.2,-.48,0.])))
 out,args=rows[0];a,b,ma,mb,ia,ib,c,frame,e,mu=args;theta=.73;q=np.array([[1,0,0],[0,np.cos(theta),-np.sin(theta)],[0,np.sin(theta),np.cos(theta)]]);rot=solve(a,b,ma,mb,ia,ib,c,q@frame,e,mu);frame_error=np.max(np.abs(rot["impulse_on_a_world"]-out["impulse_on_a_world"]));flip=np.diag([-1.,1.,-1.]);rev=solve(b,a,mb,ma,ib,ia,c,flip@frame,e,mu);reversal=np.max(np.abs(rev["impulse_on_a_world"]-out["impulse_on_b_world"]));scale=5.4;scaled=solve(a,b,scale*ma,scale*mb,scale*ia,scale*ib,c,frame,e,mu);scaling=np.max(np.abs(scaled["impulse_on_a_world"]-scale*out["impulse_on_a_world"]))
 paradox=None
 for _ in range(1000):
  candidate=solve(*fixture(rng,100.))
  if candidate["status"]=="abstained_coupling_paradox":paradox=candidate;break
 replay=solve(*args);bad=frame.copy();bad[0]*=2;invalid=reject(lambda:solve(a,b,ma,mb,ia,ib,c,bad,e,mu));work=all(x[0]["total_work_evaluations"]==(16466 if x[0]["mode"]=="slip"else 0)for x in rows)
 gates=[("round260_frictionless_and_symmetric_reductions_repaired",fr_error<=2e-12 and block_error<=2e-10),("unchanged_full_coupling_physical_laws_hold",max(rest)<=2e-10 and max(cone)<=2e-10 and max(energy)<=2e-10),("independent_dense_boundary_oracle_agreement",len(oracle)==100 and max(oracle)<=2e-9),("selected_candidate_never_meaningfully_worsens_inputs",max(nonworse)<=2e-13),("grid_and_refined_selection_paths_are_observed",{"grid","refined"}.issubset(selection)and central["candidate_selection"]=="grid"),("frame_pair_and_scaling_equivariance",frame_error<=2e-9 and reversal<=2e-9 and scaling<=2e-9),("paradox_abstention_is_preserved",paradox is not None and paradox["impulse_contact"]is None),("selection_provenance_is_complete",all(x[0]["candidate_selection"]in("grid","refined","not_applicable")for x in rows)and all("selection_tolerance"in x[0]for x in rows if x[0]["mode"]=="slip")),("replay_refusal_and_total_work_accounting",np.array_equal(replay["impulse_on_a_world"],out["impulse_on_a_world"])and invalid and work),("all_precision_outputs_are_nongranting",all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows)and not paradox["authority"]["execution_authorized"])]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":261,"title":"Frictional-impact candidate precision","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"supported_impacts":len(rows),"selection_paths":sorted(selection),"symmetric_reduction_error":float(block_error),"maximum_restitution_residual":float(max(rest)),"maximum_cone_violation":float(max(cone)),"maximum_positive_energy_change":float(max(energy)),"maximum_oracle_gap":float(max(oracle)),"maximum_candidate_worsening":float(max(nonworse)),"frame_error":float(frame_error),"pair_reversal_error":float(reversal),"scaling_error":float(scaling),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Tie-aware grid/refinement selection repairs symmetric precision while preserving full-coupling frictional-impact physics and oracle agreement.","not_demonstrated":"Paradox resolution, simultaneous multi-contact impact, event detection, hardware, or execution authority."}}
 (ROOT/"data"/"round-261-frictional-impact-precision.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
