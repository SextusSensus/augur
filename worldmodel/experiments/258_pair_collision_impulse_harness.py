"""Round 258 state-derived frictionless pair-impact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.pair_collision_impulse import derive_frictionless_pair_impulse
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def body(p,r,v,w):return initialize_spatial_rigid_body(np.asarray(p),np.asarray(r),np.asarray(v),np.asarray(w))
def solve(a,b,ma,mb,ia,ib,c,n,e):return derive_frictionless_pair_impulse(a,b,ma,mb,ia,ib,c,n,e)
def main():
 rng=np.random.default_rng(25801);a=body(np.zeros(3),np.eye(3),[-1.,0.,0.],np.zeros(3));b=body(np.zeros(3),np.eye(3),[1.,0.,0.],np.zeros(3));analytic=solve(a,b,2.,3.,np.eye(3),np.eye(3),np.zeros(3),[1.,0.,0.],.4);expected=2.8/(1/2+1/3);analytic_error=max(abs(analytic["normal_impulse_magnitude"]-expected),abs(analytic["post_normal_velocity"]-.8))
 restitution=[];energy=[];newton=[];separation=[];outputs=[];impacts=0
 for _ in range(1000):
  pa=rng.normal(size=3);pb=rng.normal(size=3);ra=rotation(rng);rb=rotation(rng);va=rng.normal(size=3);vb=rng.normal(size=3);wa=rng.normal(size=3);wb=rng.normal(size=3);ba=body(pa,ra,va,wa);bb=body(pb,rb,vb,wb);ma=float(rng.uniform(.2,8));mb=float(rng.uniform(.2,8));x=rng.normal(size=(3,3));ia=x.T@x+.3*np.eye(3);x=rng.normal(size=(3,3));ib=x.T@x+.3*np.eye(3);c=rng.normal(size=3);n=rng.normal(size=3);e=float(rng.uniform(0,1));out=solve(ba,bb,ma,mb,ia,ib,c,n,e);outputs.append(out);newton.append(max(np.max(np.abs(out["impulse_on_a_world"]+out["impulse_on_b_world"])),out["newton_third_law_residual"]))
  if out["mode"]=="impact":impacts+=1;restitution.append(abs(out["post_normal_velocity"]+e*out["pre_normal_velocity"]));energy.append(max(0.,out["kinetic_energy_change"]))
  else:separation.append(max(np.max(np.abs(out["impulse_on_a_world"])),abs(out["post_normal_velocity"]-out["pre_normal_velocity"]),abs(out["kinetic_energy_change"])))
 pa=rng.normal(size=3);pb=rng.normal(size=3);ra=rotation(rng);rb=rotation(rng);va=rng.normal(size=3);vb=rng.normal(size=3);wa=rng.normal(size=3);wb=rng.normal(size=3);ba=body(pa,ra,va,wa);bb=body(pb,rb,vb,wb);x=rng.normal(size=(3,3));ia=x.T@x+np.eye(3);x=rng.normal(size=(3,3));ib=x.T@x+np.eye(3);ma=2.;mb=3.;c=rng.normal(size=3);n=rng.normal(size=3);e=.6;base=solve(ba,bb,ma,mb,ia,ib,c,n,e);rev=solve(bb,ba,mb,ma,ib,ia,c,-n,e);reversal=max(abs(base["pre_normal_velocity"]-rev["pre_normal_velocity"]),np.max(np.abs(base["impulse_on_b_world"]-rev["impulse_on_a_world"])))
 q=rotation(rng);world=solve(body(q@pa,q@ra,q@va,wa),body(q@pb,q@rb,q@vb,wb),ma,mb,ia,ib,q@c,q@n,e);world_error=max(abs(world["normal_impulse_magnitude"]-base["normal_impulse_magnitude"]),np.max(np.abs(world["impulse_on_a_world"]-q@base["impulse_on_a_world"])))
 sa=rotation(rng);sb=rotation(rng);body_basis=solve(body(pa,ra@sa.T,va,sa@wa),body(pb,rb@sb.T,vb,sb@wb),ma,mb,sa@ia@sa.T,sb@ib@sb.T,c,n,e);basis_error=max(abs(body_basis["normal_impulse_magnitude"]-base["normal_impulse_magnitude"]),np.max(np.abs(body_basis["angular_impulse_a_body"]-sa@base["angular_impulse_a_body"])),np.max(np.abs(body_basis["angular_impulse_b_body"]-sb@base["angular_impulse_b_body"])))
 shift=rng.normal(size=3);translated=solve(body(pa+shift,ra,va,wa),body(pb+shift,rb,vb,wb),ma,mb,ia,ib,c+shift,n,e);translation_error=max(abs(translated["normal_impulse_magnitude"]-base["normal_impulse_magnitude"]),np.max(np.abs(translated["angular_impulse_a_body"]-base["angular_impulse_a_body"])))
 scale=7.3;scaled=solve(ba,bb,scale*ma,scale*mb,scale*ia,scale*ib,c,n,e);scaling_error=max(abs(scaled["normal_impulse_magnitude"]-scale*base["normal_impulse_magnitude"]),abs(scaled["kinetic_energy_change"]-scale*base["kinetic_energy_change"]))
 replay=solve(ba,bb,ma,mb,ia,ib,c,n,e);invalid=reject(lambda:solve(ba,bb,ma,mb,ia,ib,c,np.zeros(3),e))and reject(lambda:solve(ba,bb,ma,mb,ia,ib,c,n,1.1))and reject(lambda:solve(ba,bb,0.,mb,ia,ib,c,n,e))
 gates=[("central_spherical_impact_matches_analytic_solution",analytic_error<=2e-15),("random_full_inertia_restitution_identity",impacts>=400 and max(restitution)<=2e-12),("impact_energy_is_passive",max(energy)<=2e-12),("separating_contacts_return_exact_zero",len(separation)>=400 and max(separation)==0.),("newton_third_law_is_exact",max(newton)==0.),("pair_reversal_world_and_body_frame_equivariance",reversal<=2e-13 and world_error<=2e-13 and basis_error<=2e-13),("world_origin_translation_invariance",translation_error<=2e-13),("common_mass_inertia_scaling",scaling_error<=2e-12),("deterministic_replay_nonmutation_and_invalid_refusal",np.array_equal(replay["impulse_on_a_world"],base["impulse_on_a_world"])and invalid),("all_collision_outputs_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in outputs+[analytic,base,rev,world,body_basis,translated,scaled,replay]))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":258,"title":"State-derived frictionless pair collision impulse","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_cases":len(outputs),"impact_cases":impacts,"separation_cases":len(separation),"maximum_restitution_residual":float(max(restitution)),"maximum_positive_energy_change":float(max(energy)),"pair_reversal_error":float(reversal),"world_frame_error":float(world_error),"body_basis_error":float(basis_error),"translation_error":float(translation_error),"scaling_error":float(scaling_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Frictionless point-impact impulses are derived from two spatial body states, full inertias, contact geometry, and restitution with passive Newton-third-law results.","not_demonstrated":"Collision event detection, frictional impact, persistent contact constraint solving, learned action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-258-pair-collision-impulse.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
