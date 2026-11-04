"""Round 260 full-coupling frictional pair-impact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.frictional_pair_impact import derive_frictional_pair_impulse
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
def solve(a,b,ma,mb,ia,ib,c,f,e,mu,**kw):return derive_frictional_pair_impulse(a,b,ma,mb,ia,ib,c,f,e,mu,**kw)
def fixture(rng,mu=None):
 pa=rng.normal(size=3);pb=rng.normal(size=3);ra=rotation(rng);rb=rotation(rng);frame=rotation(rng);va=rng.normal(size=3);vb=rng.normal(size=3);wa=rng.normal(size=3);wb=rng.normal(size=3);c=rng.normal(size=3);ma=float(rng.uniform(.2,6));mb=float(rng.uniform(.2,6));x=rng.normal(size=(3,3));ia=x.T@x+.3*np.eye(3);x=rng.normal(size=(3,3));ib=x.T@x+.3*np.eye(3);n=frame[0];rva=c-pa;rvb=c-pb;un=n@((va+np.cross(ra@wa,rva))-(vb+np.cross(rb@wb,rvb)));va-=n*(un+rng.uniform(.1,4));return body(pa,ra,va,wa),body(pb,rb,vb,wb),ma,mb,ia,ib,c,frame,float(rng.uniform(0,1)),float(rng.uniform(.02,1.5)if mu is None else mu)
def main():
 rng=np.random.default_rng(26001);outputs=[];rest=[];cone=[];energy=[];modes=set();couplings=[];slips=[]
 while len(outputs)<1000:
  args=fixture(rng);out=solve(*args)
  if out["status"]!="derived_frictional_impact":continue
  outputs.append((out,args));modes.add(out["mode"]);rest.append(abs(out["restitution_residual"]));cone.append(max(0.,out["cone_residual"]));energy.append(max(0.,out["energy_change"]));couplings.append(out["coupling_norm"])
  if out["mode"]=="slip"and len(slips)<100:slips.append(out)
 oracle_gaps=[]
 for out in slips:
  s=out["reduced_hessian"];g=out["reduced_linear"];lam=out["impulse_contact"];w=out["contact_mobility"];mu=np.linalg.norm(lam[1:])/lam[0];un=out["pre_contact_velocity"][0];e=-out["post_contact_velocity"][0]/un;d=-(1+e)*un;a=w[0,0];c=mu*w[0,1:]/a;r=mu*d/a;ang=np.arange(65536)*(2*np.pi/65536);z=np.column_stack((np.cos(ang),np.sin(ang)));t=r*z/(1+z@c)[:,None];vals=.5*np.einsum("ij,jk,ik->i",t,s,t)+t@g;actual=.5*lam[1:]@s@lam[1:]+g@lam[1:];oracle_gaps.append(float(actual-vals.min()))
 args=fixture(rng,0.);frictionless=solve(*args);a,b,ma,mb,ia,ib,c,frame,e,_=args;ref=derive_frictionless_pair_impulse(a,b,ma,mb,ia,ib,c,frame[0],e);frictionless_error=np.max(np.abs(frictionless["impulse_on_a_world"]-ref["impulse_on_a_world"]))
 a=body(np.zeros(3),np.eye(3),[-1.,2.,0.],np.zeros(3));b=body(np.zeros(3),np.eye(3),np.zeros(3),np.zeros(3));frame=np.eye(3);central=solve(a,b,2.,3.,np.eye(3),np.eye(3),np.zeros(3),frame,0.,.4);k=1/2+1/3;ln=1/k;expected_t=-np.array([2.,0.])/k;radius=.4*ln
 if np.linalg.norm(expected_t)>radius:expected_t*=radius/np.linalg.norm(expected_t)
 block_error=np.max(np.abs(central["impulse_contact"]-np.r_[ln,expected_t]))
 out,args=outputs[0];a,b,ma,mb,ia,ib,c,frame,e,mu=args;theta=.73;ct,st=np.cos(theta),np.sin(theta);q=np.array([[1,0,0],[0,ct,-st],[0,st,ct]]);rotated=solve(a,b,ma,mb,ia,ib,c,q@frame,e,mu);frame_error=np.max(np.abs(rotated["impulse_on_a_world"]-out["impulse_on_a_world"]))
 flip=np.diag([-1.,1.,-1.]);rev=solve(b,a,mb,ma,ib,ia,c,flip@frame,e,mu);reversal=np.max(np.abs(rev["impulse_on_a_world"]-out["impulse_on_b_world"]))
 worldq=rotation(rng);origin=rng.normal(size=3);aa=body(worldq@a["pose"]["position"]+origin,worldq@a["pose"]["rotation"],worldq@a["linear_velocity_world"],a["angular_velocity_body"]);bb=body(worldq@b["pose"]["position"]+origin,worldq@b["pose"]["rotation"],worldq@b["linear_velocity_world"],b["angular_velocity_body"]);world=solve(aa,bb,ma,mb,ia,ib,worldq@c+origin,frame@worldq.T,e,mu);world_error=np.max(np.abs(world["impulse_on_a_world"]-worldq@out["impulse_on_a_world"]))
 scale=5.4;scaled=solve(a,b,scale*ma,scale*mb,scale*ia,scale*ib,c,frame,e,mu);scaling=np.max(np.abs(scaled["impulse_on_a_world"]-scale*out["impulse_on_a_world"]))
 paradox=None
 for _ in range(1000):
  pargs=fixture(rng,100.) ;candidate=solve(*pargs)
  if candidate["status"]=="abstained_coupling_paradox":paradox=candidate;break
 separate_args=list(fixture(rng));sa=separate_args[0];n=separate_args[7][0];sa=body(sa["pose"]["position"],sa["pose"]["rotation"],sa["linear_velocity_world"]+10*n,sa["angular_velocity_body"]);separate_args[0]=sa;separate=solve(*separate_args)
 replay=solve(*args);bad_frame=frame.copy();bad_frame[0]*=2;invalid=reject(lambda:solve(a,b,ma,mb,ia,ib,c,bad_frame,e,mu))and reject(lambda:solve(a,b,ma,mb,ia,ib,c,frame,e,-1.))
 exact_work=all(x[0]["work_evaluations"]==(8274 if x[0]["mode"]=="slip"else 0)for x in outputs)
 gates=[("frictionless_and_block_orthogonal_reductions",frictionless_error<=2e-12 and block_error<=2e-10),("full_coupling_restitution_and_coulomb_feasibility",max(rest)<=2e-10 and max(cone)<=2e-10),("impact_energy_is_passive",max(energy)<=2e-10),("independent_dense_boundary_objective_agreement",len(oracle_gaps)==100 and max(oracle_gaps)<=2e-9),("stick_slip_and_separation_are_observed",{"stick","slip"}.issubset(modes)and separate["mode"]=="separate"),("contact_frame_pair_and_world_equivariance",frame_error<=2e-9 and reversal<=2e-9 and world_error<=2e-9),("common_mass_inertia_scaling",scaling<=2e-9),("paradox_condition_abstains_without_impulse",paradox is not None and paradox["impulse_contact"]is None and paradox["impulse_on_a_world"]is None),("replay_refusal_and_exact_work_accounting",np.array_equal(replay["impulse_on_a_world"],out["impulse_on_a_world"])and invalid and exact_work),("all_frictional_outputs_are_nongranting",all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in outputs)and not paradox["authority"]["execution_authorized"])]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":260,"title":"Full-coupling frictional pair impact","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"supported_impacts":len(outputs),"observed_modes":sorted(modes),"maximum_coupling_norm":float(max(couplings)),"maximum_restitution_residual":float(max(rest)),"maximum_cone_violation":float(max(cone)),"maximum_positive_energy_change":float(max(energy)),"maximum_oracle_objective_gap":float(max(oracle_gaps)),"frame_error":float(frame_error),"pair_reversal_error":float(reversal),"world_frame_error":float(world_error),"scaling_error":float(scaling),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A single full-mobility pair impact supports coupled normal/tangent restitution and Coulomb stick/slip under a bounded shifted-cone condition.","not_demonstrated":"Paradoxical coupling resolution, simultaneous multi-contact impact, event detection, hardware, or execution authority."}}
 (ROOT/"data"/"round-260-frictional-pair-impact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
