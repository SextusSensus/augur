"""Round 254 compensated Lie-group pose Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.compensated_lie_group_pose import initialize_compensated_spatial_pose,advance_compensated_spatial_pose
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def random_rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def main():
 rng=np.random.default_rng(25401);v=np.array([.1,.2,-.3]);w=np.array([.7,-.4,.2]);dt=1e-3;state=initialize_compensated_spatial_pose(np.zeros(3),random_rotation(rng));naive=np.zeros(3)
 for _ in range(10000):state=advance_compensated_spatial_pose(state,v,w,dt);naive+=dt*v
 target=10*v;repair_error=np.max(np.abs(state["position"]-target));naive_error=np.max(np.abs(naive-target));manifold=max(np.max(np.abs(state["rotation"].T@state["rotation"]-np.eye(3))),abs(np.linalg.det(state["rotation"])-1.))
 mixed=initialize_compensated_spatial_pose(np.array([.3,-.2,.1]),np.eye(3));increments=[[],[],[]];naive_m=mixed["position"].copy()
 for k in range(100000):
  inc=np.array([1. if k%3==0 else(-1. if k%3==2 else 1e-10),(-1.)**k*10**(-(k%12)),np.sin(k*.01)*1e-6]);increments[0].append(float(inc[0]));increments[1].append(float(inc[1]));increments[2].append(float(inc[2]));mixed=advance_compensated_spatial_pose(mixed,inc,np.zeros(3),1.);naive_m+=inc
 oracle=np.array([x+math.fsum(increments[i])for i,x in enumerate((.3,-.2,.1))]);mixed_error=np.max(np.abs(mixed["position"]-oracle));mixed_naive=np.max(np.abs(naive_m-oracle))
 ident=initialize_compensated_spatial_pose([1.,2.,3.],np.eye(3));zero=advance_compensated_spatial_pose(ident,np.zeros(3),np.zeros(3),.5);analytic=advance_compensated_spatial_pose(ident,np.array([2.,-4.,1.]),np.array([0.,0.,.7]),.25);basic=zero["position"].tolist()==[1.,2.,3.]and np.max(np.abs(analytic["position"]-np.array([1.5,1.,3.25])))==0.
 p=rng.normal(size=3);r=random_rotation(rng);vv=rng.normal(size=3);ww=rng.normal(size=3);a=.13;b=.27;s1=advance_compensated_spatial_pose(initialize_compensated_spatial_pose(p,r),vv,ww,a);s2=advance_compensated_spatial_pose(s1,vv,ww,b);one=advance_compensated_spatial_pose(initialize_compensated_spatial_pose(p,r),vv,ww,a+b);composition=max(np.max(np.abs(s2["position"]-one["position"])),np.max(np.abs(s2["rotation"]-one["rotation"])))
 q=random_rotation(rng);base=advance_compensated_spatial_pose(initialize_compensated_spatial_pose(p,r),vv,ww,.04);world=advance_compensated_spatial_pose(initialize_compensated_spatial_pose(q@p,q@r),q@vv,ww,.04);world_error=max(np.max(np.abs(world["position"]-q@base["position"])),np.max(np.abs(world["rotation"]-q@base["rotation"])))
 s=random_rotation(rng);body=advance_compensated_spatial_pose(initialize_compensated_spatial_pose(p,r@s.T),vv,s@ww,.04);body_error=max(np.max(np.abs(body["position"]-base["position"])),np.max(np.abs(body["rotation"]-base["rotation"]@s.T)))
 pc=p.copy();rc=r.copy();vc=vv.copy();wc=ww.copy();replay=advance_compensated_spatial_pose(initialize_compensated_spatial_pose(p,r),vv,ww,.04);nonmutation=all(np.array_equal(x,y)for x,y in((p,pc),(r,rc),(vv,vc),(ww,wc)))
 bad=initialize_compensated_spatial_pose(np.zeros(3),np.eye(3));bad["position_compensation"]=np.zeros(2);invalid=reject(lambda:advance_compensated_spatial_pose(bad,np.zeros(3),np.zeros(3),.1))and reject(lambda:advance_compensated_spatial_pose(ident,np.zeros(3),np.zeros(3),0.))
 outputs=[state,mixed,zero,analytic,s1,s2,one,base,world,body,replay];gates=[("round253_translation_case_meets_unchanged_threshold",repair_error<=2e-13),("compensation_strictly_improves_round253_naive_accumulation",repair_error<naive_error),("mixed_scale_100000_step_fsum_oracle",mixed_error<=2e-13 and mixed_error<mixed_naive),("long_rollout_preserves_so3",manifold<=2e-12),("zero_and_analytic_reductions_hold",basic),("same_twist_physical_pose_composition",composition<=2e-14),("world_and_body_frame_equivariance",world_error<=2e-13 and body_error<=2e-15),("deterministic_replay_and_input_nonmutation",np.array_equal(replay["position"],base["position"])and np.array_equal(replay["rotation"],base["rotation"])and nonmutation),("compensation_is_explicit_and_malformed_state_refuses",all("position_compensation"in x and"compensation_norm"in x["transition"]for x in outputs)and invalid),("all_compensated_states_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in outputs))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":254,"title":"Compensated Lie-group pose state","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"repair_rollout_steps":10000,"repair_translation_error":float(repair_error),"naive_translation_error":float(naive_error),"mixed_scale_steps":100000,"mixed_scale_error":float(mixed_error),"mixed_scale_naive_error":float(mixed_naive),"manifold_residual":float(manifold),"world_frame_error":float(world_error),"body_basis_error":float(body_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Explicit compensated Cartesian state repairs long-horizon translation while retaining SO(3) exponential-map pose geometry.","not_demonstrated":"Spatial wrench/inertia dynamics, collision detection, learned dynamics, action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-254-compensated-pose.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
