"""Round 257 Newton-third-law multi-body wrench Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.multibody_internal_wrenches import advance_multibody_internal_wrenches
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body,advance_spatial_rigid_body
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 bodies=[];m=[];ii=[]
 for _ in range(n):bodies.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)));m.append(rng.uniform(.5,5));b=rng.normal(size=(3,3));ii.append(b.T@b+.7*np.eye(3))
 return bodies,np.asarray(m),np.asarray(ii)
def compare(a,b):return max(max(np.max(np.abs(x["pose"]["position"]-y["pose"]["position"])),np.max(np.abs(x["pose"]["rotation"]-y["pose"]["rotation"])),np.max(np.abs(x["linear_velocity_world"]-y["linear_velocity_world"])),np.max(np.abs(x["angular_velocity_body"]-y["angular_velocity_body"])))for x,y in zip(a,b))
def main():
 rng=np.random.default_rng(25701);linear=[];torque=[];momentum=[];energy=[];pair=[];outputs=[]
 for _ in range(200):
  n=int(rng.integers(2,7));bodies,m,ii=population(rng,n);inter=[]
  for _ in range(int(rng.integers(1,11))):
   a,bb=rng.choice(n,2,replace=False);inter.append({"body_a":int(a),"body_b":int(bb),"point_world":rng.normal(size=3),"impulse_on_a_world":rng.normal(size=3)*.2})
  before=sum(m[i]*bodies[i]["linear_velocity_world"]for i in range(n));out=advance_multibody_internal_wrenches(bodies,m,ii,inter,.005);outputs.append(out);after=sum(m[i]*out["bodies"][i]["linear_velocity_world"]for i in range(n));linear.append(np.max(np.abs(out["net_internal_linear_impulse"])));torque.append(np.max(np.abs(out["net_internal_world_torque_impulse"])));momentum.append(np.max(np.abs(after-before)));energy.append(out["energy_identity_residual"]);pair.extend(max(np.max(np.abs(x["net_linear_impulse"])),np.max(np.abs(x["net_world_torque_impulse"])))for x in out["pair_audits"])
 bodies,m,ii=population(rng,2);c=bodies[0]["pose"]["position"].copy();bodies[1]=initialize_spatial_rigid_body(c,bodies[1]["pose"]["rotation"],bodies[1]["linear_velocity_world"],bodies[1]["angular_velocity_body"]);p=np.array([.4,-.2,.7]);central=advance_multibody_internal_wrenches(bodies,m,ii,[{"body_a":0,"body_b":1,"point_world":c,"impulse_on_a_world":p}],.01);central_error=np.max(np.abs(central["angular_impulses_body"]))
 bodies,m,ii=population(rng,3);isolated=advance_multibody_internal_wrenches(bodies,m,ii,[],.01);refs=[advance_spatial_rigid_body(bodies[i],m[i],ii[i],np.zeros(3),np.zeros(3),np.zeros(3),np.zeros(3),.01)["state"]for i in range(3)];isolated_error=compare(isolated["bodies"],refs)
 bodies,m,ii=population(rng,4);inter=[{"body_a":0,"body_b":2,"point_world":rng.normal(size=3),"impulse_on_a_world":rng.normal(size=3)},{"body_a":1,"body_b":3,"point_world":rng.normal(size=3),"impulse_on_a_world":rng.normal(size=3)}];base=advance_multibody_internal_wrenches(bodies,m,ii,inter,.01)
 reversed_inter=[{"body_a":x["body_b"],"body_b":x["body_a"],"point_world":x["point_world"],"impulse_on_a_world":-x["impulse_on_a_world"]}for x in inter];reversed_out=advance_multibody_internal_wrenches(bodies,m,ii,reversed_inter,.01);reversal=compare(base["bodies"],reversed_out["bodies"])
 perm=np.array([2,0,3,1]);inverse=np.empty(4,int);inverse[perm]=np.arange(4);pb=[bodies[i]for i in perm];pm=m[perm];pi=ii[perm];pinter=[{"body_a":int(inverse[x["body_a"]]),"body_b":int(inverse[x["body_b"]]),"point_world":x["point_world"],"impulse_on_a_world":x["impulse_on_a_world"]}for x in inter];po=advance_multibody_internal_wrenches(pb,pm,pi,pinter,.01);un=[None]*4
 for j,i in enumerate(perm):un[i]=po["bodies"][j]
 permutation=compare(base["bodies"],un);contact_order=compare(base["bodies"],advance_multibody_internal_wrenches(bodies,m,ii,list(reversed(inter)),.01)["bodies"])
 shift=[dict(x)for x in inter];alpha=3.7;shift[0]=dict(shift[0]);shift[0]["point_world"]=shift[0]["point_world"]+alpha*shift[0]["impulse_on_a_world"];shift_out=advance_multibody_internal_wrenches(bodies,m,ii,shift,.01);shift_error=max(np.max(np.abs(shift_out["angular_impulses_body"]-base["angular_impulses_body"])),compare(shift_out["bodies"],base["bodies"]))
 replay=advance_multibody_internal_wrenches(bodies,m,ii,inter,.01);nonmutation=all(np.array_equal(inter[i]["impulse_on_a_world"],replay["pair_audits"][i]["net_linear_impulse"]+inter[i]["impulse_on_a_world"])for i in range(len(inter)))
 bad_inter=[{"body_a":0,"body_b":0,"point_world":np.zeros(3),"impulse_on_a_world":np.ones(3)}];invalid=reject(lambda:advance_multibody_internal_wrenches(bodies,m,ii,bad_inter,.01))and reject(lambda:advance_multibody_internal_wrenches(bodies,m,ii,[{"body_a":0,"body_b":9,"point_world":np.zeros(3),"impulse_on_a_world":np.ones(3)}],.01))
 budget=advance_multibody_internal_wrenches(bodies,m,ii,inter,.01,tolerance=1e-30,max_iterations=1)
 gates=[("pairwise_and_total_internal_wrenches_cancel",max(pair)<=2e-15 and max(linear)<=2e-15 and max(torque)<=2e-14),("total_linear_momentum_is_conserved",max(momentum)<=2e-14),("central_impulse_has_zero_angular_impulse",central_error==0.),("empty_interactions_reduce_to_round256",isolated_error==0.),("pair_orientation_reversal_is_invariant",reversal==0.),("body_and_interaction_permutation_equivariance",permutation<=2e-13 and contact_order<=2e-13),("point_shift_along_impulse_is_invariant",shift_error<=2e-13),("summed_child_energy_work_identity_holds",max(energy)<=2e-11),("replay_nonmutation_invalid_and_atomic_budget_refusal",compare(base["bodies"],replay["bodies"])==0. and nonmutation and invalid and budget["status"]=="abstained_child_transition"and budget["bodies"]is None),("all_multibody_outputs_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in outputs+[central,isolated,base,reversed_out,po,shift_out,replay]))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":257,"title":"Multi-body internal wrench pairs","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_populations":len(outputs),"maximum_bodies":6,"maximum_pair_wrench_residual":float(max(pair)),"maximum_total_linear_impulse":float(max(linear)),"maximum_total_torque_impulse":float(max(torque)),"maximum_momentum_drift":float(max(momentum)),"maximum_energy_identity_residual":float(max(energy)),"body_permutation_error":float(permutation),"interaction_order_error":float(contact_order),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Pairwise internal point impulses compose free spatial bodies atomically while satisfying Newton-third-law linear and angular wrench cancellation.","not_demonstrated":"Constraint or collision impulse discovery, articulated joints, learned action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-257-multibody-internal-wrenches.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
