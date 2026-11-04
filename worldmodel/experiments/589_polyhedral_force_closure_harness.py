"""Round 589 force-closure, wrench-resistance, invariance, and counterexample harness."""
from __future__ import annotations
import json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.polyhedral_force_closure import certify_polyhedral_force_closure as certify
def geometry():
 p=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float);p/=np.linalg.norm(p,axis=1)[:,None];n=-p;t=[]
 for x in n:
  axis=np.array([1.,0,0]) if abs(x[0])<.9 else np.array([0.,1,0]);y=np.cross(x,axis);t.append(y/np.linalg.norm(y))
 return p,n,np.asarray(t)
def call(points,normals,tangents,mu=None,caps=None,com=None,length=1.,external=None,sides=8):return certify(np.zeros(3) if com is None else com,points,normals,tangents,[.8]*len(points) if mu is None else mu,[20.]*len(points) if caps is None else caps,length,[[0,0,-10,0,0,0],[3,2,-8,.5,-.2,.1]] if external is None else external,sides)
def rejected(callable_)->bool:
 try:callable_()
 except ContractValidationError:return True
 return False
def main()->int:
 p,n,t=geometry();nominal=call(p,n,t);repeat=call(p,n,t);deterministic=nominal==repeat;theta=.73;axis=np.array([.2,.5,.7]);axis/=np.linalg.norm(axis);k=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]]);r=np.eye(3)+math.sin(theta)*k+(1-math.cos(theta))*(k@k);ext=np.asarray([[0,0,-10,0,0,0],[3,2,-8,.5,-.2,.1]],float);rot_ext=np.c_[ext[:,:3]@r.T,ext[:,3:]@r.T];rotated=call(p@r.T,n@r.T,t@r.T,external=rot_ext);shift=np.array([4.,-2.,3.]);translated=call(p+shift,n,t,com=shift);scaled_ext=ext.copy();scaled_ext[:,3:]*=3;scaled=call(3*p,n,t,length=3,external=scaled_ext);order=np.array([2,0,3,1]);permuted=call(p[order],n[order],t[order]);base=np.r_[nominal["positive_span_margin"],[x["maximum_contact_cap_utilization"] for x in nominal["external_wrench_scenarios"]]];invariance=all(np.allclose(base,np.r_[x["positive_span_margin"],[s["maximum_contact_cap_utilization"] for s in x["external_wrench_scenarios"]]],rtol=0,atol=1e-9) for x in (rotated,translated,scaled,permuted))
  # Counterexamples separate geometric closure from available-force resistance.
 frictionless=call(p,n,t,mu=[0]*4);two=call(p[:2],n[:2],t[:2],mu=[.8]*2,caps=[20]*2);weak=call(p,n,t,caps=[1]*4,external=[[0,0,-100,0,0,0]]);high_torque=call(p,n,t,caps=[5]*4,external=[[0,0,0,100,0,0]]);counterexamples=not frictionless["force_closure"] and not two["force_closure"] and weak["force_closure"] and not weak["grasp_stable"] and not weak["external_wrench_scenarios"][0]["resisted"] and not high_torque["grasp_stable"]
 controls={"normal_length":rejected(lambda:call(p,n*2,t)),"tangent_length":rejected(lambda:call(p,n,t*2)),"frame_nonorthogonal":rejected(lambda:call(p,n,n)),"negative_friction":rejected(lambda:call(p,n,t,mu=[-.1]*4)),"zero_cap":rejected(lambda:call(p,n,t,caps=[0]*4)),"zero_length":rejected(lambda:call(p,n,t,length=0)),"odd_cone":rejected(lambda:call(p,n,t,sides=7)),"nan_point":rejected(lambda:call(np.where(np.arange(p.size).reshape(p.shape)==0,np.nan,p),n,t)),"wrong_wrench":rejected(lambda:call(p,n,t,external=[[0,0,0]]))};authority=nominal["authority"]=={"attachment_authorized":False,"hardware_approved":False,"execution_authorized":False};passed=nominal["force_closure"] and nominal["grasp_stable"] and nominal["wrench_rank"]==6 and nominal["positive_span_margin"]>0 and all(s["resisted"] for s in nominal["external_wrench_scenarios"]) and deterministic and invariance and counterexamples and all(controls.values()) and authority and not nominal["discretization"]["exact_coulomb_cone"]
 print(json.dumps({"passed":passed,"certificate_id":nominal["certificate_id"],"wrench_rank":nominal["wrench_rank"],"positive_span_margin":nominal["positive_span_margin"],"maximum_utilizations":[s["maximum_contact_cap_utilization"] for s in nominal["external_wrench_scenarios"]],"deterministic":deterministic,"rigid_and_scale_invariance":invariance,"counterexamples":{"frictionless":not frictionless["force_closure"],"two_contact_rank_deficient":not two["force_closure"],"insufficient_caps":not weak["grasp_stable"],"high_torque":not high_torque["grasp_stable"]},"controls":controls,"polyhedral_not_exact_circular":True,"attachment_authorized":False},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
