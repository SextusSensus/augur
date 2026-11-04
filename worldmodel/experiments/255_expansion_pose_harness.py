"""Round 255 expansion-backed Lie-group pose Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.expansion_lie_group_pose import initialize_expansion_spatial_pose,advance_expansion_spatial_pose
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def random_rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def main():
 rng=np.random.default_rng(25501);v=np.array([.1,.2,-.3]);w=np.array([.7,-.4,.2]);state=initialize_expansion_spatial_pose(np.zeros(3),random_rotation(rng))
 for _ in range(10000):state=advance_expansion_spatial_pose(state,v,w,1e-3)
 repair_error=np.max(np.abs(state["position"]-10*v));manifold=max(np.max(np.abs(state["rotation"].T@state["rotation"]-np.eye(3))),abs(np.linalg.det(state["rotation"])-1.))
 initial=np.array([.3,-.2,.1]);mixed=initialize_expansion_spatial_pose(initial,np.eye(3));increments=[[],[],[]];kahan=initial.copy();correction=np.zeros(3)
 for k in range(100000):
  inc=np.array([1. if k%3==0 else(-1. if k%3==2 else 1e-10),(-1.)**k*10**(-(k%12)),np.sin(k*.01)*1e-6])
  for i in range(3):increments[i].append(float(inc[i]))
  y=inc-correction;t=kahan+y;correction=(t-kahan)-y;kahan=t;mixed=advance_expansion_spatial_pose(mixed,inc,np.zeros(3),1.)
 oracle=np.array([initial[i]+math.fsum(increments[i])for i in range(3)]);mixed_error=np.max(np.abs(mixed["position"]-oracle));kahan_error=np.max(np.abs(kahan-oracle));lengths=[len(x)for x in mixed["position_expansion"]]
 adversarial=initialize_expansion_spatial_pose(np.zeros(3),np.eye(3));adv=[[],[],[]]
 for k in range(50000):
  exponent=int(rng.integers(-200,201));x=float(np.ldexp(rng.choice((-1.,1.)),exponent));inc=np.array([x,-x if k%2 else x,np.ldexp(rng.choice((-1.,1.)),int(rng.integers(-100,101)))])
  for i in range(3):adv[i].append(float(inc[i]))
  adversarial=advance_expansion_spatial_pose(adversarial,inc,np.zeros(3),1.)
 adv_oracle=np.array([math.fsum(x)for x in adv]);adversarial_exact=np.array_equal(adversarial["position"],adv_oracle);max_length=max(max(len(x)for x in adversarial["position_expansion"]),max(lengths))
 ident=initialize_expansion_spatial_pose([1.,2.,3.],np.eye(3));zero=advance_expansion_spatial_pose(ident,np.zeros(3),np.zeros(3),.5);analytic=advance_expansion_spatial_pose(ident,np.array([2.,-4.,1.]),np.array([0.,0.,.7]),.25);basic=np.array_equal(zero["position"],np.array([1.,2.,3.]))and np.array_equal(analytic["position"],np.array([1.5,1.,3.25]))
 p=rng.normal(size=3);r=random_rotation(rng);vv=rng.normal(size=3);ww=rng.normal(size=3);base=advance_expansion_spatial_pose(initialize_expansion_spatial_pose(p,r),vv,ww,.04);q=random_rotation(rng);world=advance_expansion_spatial_pose(initialize_expansion_spatial_pose(q@p,q@r),q@vv,ww,.04);world_error=max(np.max(np.abs(world["position"]-q@base["position"])),np.max(np.abs(world["rotation"]-q@base["rotation"])))
 s=random_rotation(rng);body=advance_expansion_spatial_pose(initialize_expansion_spatial_pose(p,r@s.T),vv,s@ww,.04);body_error=max(np.max(np.abs(body["position"]-base["position"])),np.max(np.abs(body["rotation"]-base["rotation"]@s.T)))
 pc=p.copy();rc=r.copy();vc=vv.copy();wc=ww.copy();replay=advance_expansion_spatial_pose(initialize_expansion_spatial_pose(p,r),vv,ww,.04);nonmutation=all(np.array_equal(x,y)for x,y in((p,pc),(r,rc),(vv,vc),(ww,wc)))
 bad=initialize_expansion_spatial_pose(np.zeros(3),np.eye(3));bad["position_expansion"][0]=[];invalid=reject(lambda:advance_expansion_spatial_pose(bad,np.zeros(3),np.zeros(3),.1))and reject(lambda:advance_expansion_spatial_pose(ident,np.zeros(3),np.zeros(3),0.))
 outputs=[state,mixed,adversarial,zero,analytic,base,world,body,replay];gates=[("round253_constant_translation_meets_unchanged_threshold",repair_error<=2e-13),("round254_mixed_scale_meets_unchanged_threshold",mixed_error<=2e-13),("expansion_strictly_improves_kahan_mixed_scale",mixed_error<kahan_error),("adversarial_dynamic_range_matches_fsum_exactly",adversarial_exact),("expansion_state_remains_bounded",max_length<=64),("so3_manifold_and_analytic_reductions_hold",manifold<=2e-12 and basic),("world_and_body_frame_equivariance",world_error<=2e-13 and body_error<=2e-15),("deterministic_replay_and_input_nonmutation",np.array_equal(replay["position"],base["position"])and np.array_equal(replay["rotation"],base["rotation"])and nonmutation),("expansion_provenance_and_malformed_refusal",all("position_expansion"in x and"expansion_lengths"in x["transition"]for x in outputs)and invalid),("all_expansion_states_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in outputs))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":255,"title":"Expansion-backed Lie-group pose","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"round253_translation_error":float(repair_error),"round254_mixed_scale_error":float(mixed_error),"kahan_mixed_scale_error":float(kahan_error),"adversarial_steps":50000,"adversarial_fsum_exact":bool(adversarial_exact),"maximum_expansion_length":int(max_length),"manifold_residual":float(manifold),"world_frame_error":float(world_error),"body_basis_error":float(body_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A bounded streaming floating expansion repairs both prior translation failures while preserving Lie-group orientation geometry.","not_demonstrated":"Spatial wrench/inertia dynamics, collision detection, learned dynamics, action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-255-expansion-pose.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
