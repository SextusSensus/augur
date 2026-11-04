"""Round 253 Lie-group spatial-pose Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.lie_group_pose import so3_exp,initialize_spatial_pose,advance_spatial_pose
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def quat_oracle(x):
 theta=np.linalg.norm(x)
 if theta==0:return np.eye(3)
 axis=x/theta;s=np.sin(theta/2);qw=np.cos(theta/2);qx,qy,qz=axis*s
 return np.array([[1-2*(qy*qy+qz*qz),2*(qx*qy-qz*qw),2*(qx*qz+qy*qw)],[2*(qx*qy+qz*qw),1-2*(qx*qx+qz*qz),2*(qy*qz-qx*qw)],[2*(qx*qz-qy*qw),2*(qy*qz+qx*qw),1-2*(qx*qx+qy*qy)]])
def random_rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def main():
 rng=np.random.default_rng(25301);identity=initialize_spatial_pose([1.,2.,3.],np.eye(3));zero=advance_spatial_pose(identity,np.zeros(3),np.zeros(3),.5);zero_error=max(np.max(np.abs(zero["position"]-np.array([1.,2.,3.]))),np.max(np.abs(zero["rotation"]-np.eye(3))))
 trans=advance_spatial_pose(identity,np.array([2.,-4.,1.]),np.zeros(3),.25);translation_error=np.max(np.abs(trans["position"]-np.array([1.5,1.,3.25])))
 angle=.7;axis=advance_spatial_pose(initialize_spatial_pose(np.zeros(3),np.eye(3)),np.zeros(3),np.array([0.,0.,angle]),1.);expected=np.array([[np.cos(angle),-np.sin(angle),0.],[np.sin(angle),np.cos(angle),0.],[0.,0.,1.]]);axis_error=np.max(np.abs(axis["rotation"]-expected))
 p=rng.normal(size=3);r=random_rotation(rng);v=rng.normal(size=3);w=rng.normal(size=3);a=.13;b=.27;s1=advance_spatial_pose(initialize_spatial_pose(p,r),v,w,a);s2=advance_spatial_pose(s1,v,w,b);one=advance_spatial_pose(initialize_spatial_pose(p,r),v,w,a+b);semigroup=max(np.max(np.abs(s2["position"]-one["position"])),np.max(np.abs(s2["rotation"]-one["rotation"])))
 oracle=[]
 for scale in tuple(np.logspace(-14,-3,100))+tuple(np.linspace(.01,np.pi,400)):
  x=rng.normal(size=3);x*=scale/np.linalg.norm(x);oracle.append(np.max(np.abs(so3_exp(x)-quat_oracle(x))))
 state=initialize_spatial_pose(np.zeros(3),random_rotation(rng));long_w=np.array([.7,-.4,.2]);long_v=np.array([.1,.2,-.3])
 for _ in range(10000):state=advance_spatial_pose(state,long_v,long_w,1e-3)
 manifold=max(np.max(np.abs(state["rotation"].T@state["rotation"]-np.eye(3))),abs(np.linalg.det(state["rotation"])-1.));long_position=np.max(np.abs(state["position"]-10*long_v))
 p=rng.normal(size=3);r=random_rotation(rng);v=rng.normal(size=3);w=rng.normal(size=3);dt=.04;base=advance_spatial_pose(initialize_spatial_pose(p,r),v,w,dt);q=random_rotation(rng);world=advance_spatial_pose(initialize_spatial_pose(q@p,q@r),q@v,w,dt);world_error=max(np.max(np.abs(world["position"]-q@base["position"])),np.max(np.abs(world["rotation"]-q@base["rotation"])))
 s=random_rotation(rng);body=advance_spatial_pose(initialize_spatial_pose(p,r@s.T),v,s@w,dt);body_error=max(np.max(np.abs(body["position"]-base["position"])),np.max(np.abs(body["rotation"]-base["rotation"]@s.T)))
 pc=p.copy();rc=r.copy();vc=v.copy();wc=w.copy();replay=advance_spatial_pose(initialize_spatial_pose(p,r),v,w,dt);nonmutation=all(np.array_equal(x,y)for x,y in((p,pc),(r,rc),(v,vc),(w,wc)))
 reflection=np.diag([1.,1.,-1.]);invalid=reject(lambda:initialize_spatial_pose(np.zeros(3),reflection))and reject(lambda:initialize_spatial_pose(np.zeros(3),np.eye(3)*2))and reject(lambda:advance_spatial_pose(identity,np.zeros(3),np.zeros(3),0.))
 outputs=[zero,trans,axis,s1,s2,one,state,base,world,body,replay];gates=[("zero_twist_is_exact_identity",zero_error==0.),("analytic_translation_and_principal_axis_rotation",translation_error==0. and axis_error<=2e-16),("same_twist_semigroup_composition",semigroup<=2e-14),("quaternion_oracle_agrees_near_zero_through_pi",max(oracle)<=2e-15),("ten_thousand_steps_preserve_so3_and_translation",manifold<=2e-12 and long_position<=2e-13),("world_frame_equivariance",world_error<=2e-15),("body_basis_equivariance",body_error<=2e-15),("deterministic_replay_and_input_nonmutation",np.array_equal(replay["position"],base["position"])and np.array_equal(replay["rotation"],base["rotation"])and nonmutation),("invalid_rotations_reflections_and_dt_refuse",invalid),("all_pose_states_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in outputs))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":253,"title":"Lie-group spatial pose integration","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"oracle_cases":len(oracle),"long_rollout_steps":10000,"maximum_quaternion_oracle_error":float(max(oracle)),"long_rollout_manifold_residual":float(manifold),"long_rollout_translation_error":float(long_position),"world_frame_error":float(world_error),"body_basis_error":float(body_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Spatial pose advances on R3 x SO(3) with exponential-map geometry and frame-equivariant deterministic state transitions.","not_demonstrated":"Coupled spatial wrench/inertia dynamics, collision detection, learned dynamics, action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-253-lie-group-pose.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
