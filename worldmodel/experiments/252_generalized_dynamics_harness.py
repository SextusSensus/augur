"""Round 252 causal generalized-dynamics Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.generalized_dynamics import initialize_generalized_state,advance_generalized_state
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True

def main():
 rng=np.random.default_rng(25201);zero=initialize_generalized_state([1.,-2.],[.5,3.]);z=advance_generalized_state(zero,np.diag([2.,4.]),np.zeros(2),np.zeros((0,2)),np.zeros(0),.2);zero_error=max(np.max(np.abs(z["velocity"]-np.array([.5,3.]))),np.max(np.abs(z["position"]-np.array([1.1,-1.4]))))
 h=np.diag([2.,5.]);tau=np.array([4.,-10.]);dt=.01;steps=100;s=initialize_generalized_state(np.zeros(2),np.array([.2,-.3]));a=np.linalg.solve(h,tau)
 for _ in range(steps):s=advance_generalized_state(s,h,tau,np.zeros((0,2)),np.zeros(0),dt)
 expected_v=np.array([.2,-.3])+steps*dt*a;expected_q=steps*dt*np.array([.2,-.3])+a*dt*dt*steps*(steps+1)/2;force_error=max(np.max(np.abs(s["velocity"]-expected_v)),np.max(np.abs(s["position"]-expected_q)))
 h=np.array([[2.,.3],[.3,1.5]]);j=np.array([[1.,2.],[-.5,1.]]);lam=np.array([.7,-.2]);v0=np.array([.4,-.1]);imp=advance_generalized_state(initialize_generalized_state([0.,0.],v0),h,np.zeros(2),j,lam,.1);impulse_error=np.max(np.abs(imp["velocity"]-(v0+np.linalg.solve(h,j.T@lam))))
 momentum=[];energy=[];outputs=[]
 for _ in range(500):
  n=int(rng.integers(1,10));m=int(rng.integers(0,13));b=rng.normal(size=(n,n));hh=b.T@b+.3*np.eye(n);q=rng.normal(size=n);v=rng.normal(size=n);tau=rng.normal(size=n);jj=rng.normal(size=(m,n));ll=rng.normal(size=m);dtt=float(rng.uniform(1e-4,.2));out=advance_generalized_state(initialize_generalized_state(q,v),hh,tau,jj,ll,dtt);outputs.append(out);momentum.append(np.max(np.abs(hh@(out["velocity"]-v)-(dtt*tau+jj.T@ll))));energy.append(out["transition"]["energy_identity_residual"])
 n=7;m=9;b=rng.normal(size=(n,n));h=b.T@b+np.eye(n);q=rng.normal(size=n);v=rng.normal(size=n);tau=rng.normal(size=n);j=rng.normal(size=(m,n));lam=rng.normal(size=m);dt=.03;base=advance_generalized_state(initialize_generalized_state(q,v),h,tau,j,lam,dt)
 u,_,vt=np.linalg.svd(rng.normal(size=(n,n)));r=u@vt;rot=advance_generalized_state(initialize_generalized_state(r@q,r@v),r@h@r.T,r@tau,j@r.T,lam,dt);rotation_error=max(np.max(np.abs(rot["position"]-r@base["position"])),np.max(np.abs(rot["velocity"]-r@base["velocity"])))
 perm=rng.permutation(m);po=advance_generalized_state(initialize_generalized_state(q,v),h,tau,j[perm],lam[perm],dt);permutation_error=max(np.max(np.abs(po["position"]-base["position"])),np.max(np.abs(po["velocity"]-base["velocity"])))
 qcopy=q.copy();vcopy=v.copy();hcopy=h.copy();tcopy=tau.copy();jcopy=j.copy();lcopy=lam.copy();replay=advance_generalized_state(initialize_generalized_state(q,v),h,tau,j,lam,dt);nonmutation=all(np.array_equal(x,y)for x,y in((q,qcopy),(v,vcopy),(h,hcopy),(tau,tcopy),(j,jcopy),(lam,lcopy)))
 bad=h.copy();bad[0,0]=-1.;invalid=reject(lambda:advance_generalized_state(initialize_generalized_state(q,v),bad,tau,j,lam,dt))and reject(lambda:advance_generalized_state(initialize_generalized_state(q,v),h,tau,j,lam,0.))and reject(lambda:advance_generalized_state(initialize_generalized_state(q,v),h,tau,j,np.ones(m+1),dt))
 gates=[("zero_input_constant_velocity_is_exact",zero_error<=2e-15),("constant_force_matches_semiimplicit_analytic_solution",force_error<=2e-12),("pure_contact_impulse_jump_is_exact",impulse_error<=2e-15),("full_spd_momentum_balance_holds",max(momentum)<=2e-12),("discrete_kinetic_identity_holds",max(energy)<=2e-11),("orthogonal_generalized_coordinate_equivariance",rotation_error<=2e-12),("contact_permutation_invariance",permutation_error<=2e-12),("deterministic_replay_and_input_nonmutation",np.array_equal(replay["position"],base["position"])and np.array_equal(replay["velocity"],base["velocity"])and nonmutation),("invalid_dt_shapes_and_nonspd_inertia_refuse",invalid),("all_transitions_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in outputs+[z,s,imp,base,rot,po]))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":252,"title":"Causal generalized dynamics transition","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_transitions":len(outputs),"maximum_dofs":9,"maximum_contact_rows":12,"maximum_momentum_residual":float(max(momentum)),"maximum_energy_identity_residual":float(max(energy)),"coordinate_rotation_error":float(rotation_error),"contact_permutation_error":float(permutation_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Euclidean generalized mechanical state advances causally under force and contact impulse with certified momentum and discrete energy accounting.","not_demonstrated":"SO(3)/SE(3) integration, collision detection, learned dynamics, action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-252-generalized-dynamics.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
