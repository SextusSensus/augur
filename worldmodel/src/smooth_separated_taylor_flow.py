from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.validated_interval_dependency_kernel import AffineForm,ValidatedIntervalKernelError
GATE2_IDENTITY="cb4fdbb5847339e3c73a30f5086ede01f96b2436b4f3e82006c0edb0b859c13d"
class SmoothSeparatedTaylorFlowError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text());
 if not isinstance(v,dict):raise SmoothSeparatedTaylorFlowError("JSON root differs")
 return v
def _verified_gate2(p:Path):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round653.validated-interval-dependency-kernel-evidence.v1" or v.get("gate")!=2 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE2_IDENTITY or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise SmoothSeparatedTaylorFlowError("Gate 2 evidence differs")
 return v
def compile_smooth_separated_taylor_flow(gate2_path:Path,policy_path:Path)->dict[str,Any]:
 _verified_gate2(gate2_path);q=_load(policy_path);axes={"rigid_center_x_offset_m":[-2e-7,2e-7],"rigid_center_y_offset_m":[-2e-7,2e-7],"rigid_center_z_offset_m":[-5e-9,5e-9],"rigid_normal_velocity_offset_m_s":[-2e-4,2e-4],"actuator_gain":[.98,1.02]};expected={"schema":"worldmodel.smooth-separated-taylor-flow-policy.v1","policy_id":"round653-rigid-sphere-separated-polynomial-control","gate_2_evidence_identity":GATE2_IDENTITY,"step_duration_s":.001,"nominal_state":{"center_m":[.501003,.499998,.5],"linear_velocity_m_s":[2.,1.,-1.]},"rigid_body":{"mass_kg":2.,"radius_m":.1},"constant_world_force_n":[10.,-5.,3.],"uncertainty_axes":axes,"normal_velocity_direction":[0.,0.,-1.],"separation_guards":[{"guard_id":"environment-plane","unit_normal":[0.,0.,-1.],"plane_offset_m":-1.,"minimum_gap_m":.3},{"guard_id":"interbody-control-plane","unit_normal":[1/math.sqrt(3)]*3,"plane_offset_m":0.,"minimum_gap_m":.7}],"flow":"constant_force_second_order_position_first_order_velocity_exact_polynomial","modalities":{"image_input":False,"image_output":False,"video_input":False,"video_output":False},"authority":AUTHORITY}
 if q!=expected:raise SmoothSeparatedTaylorFlowError("smooth flow policy differs")
 h=q["step_duration_s"];mass=q["rigid_body"]["mass_kg"];gain=AffineForm.symbol("actuator_gain",*axes["actuator_gain"]);offsets=[AffineForm.symbol(n,*axes[n]) for n in list(axes)[:3]];normal=AffineForm.symbol("rigid_normal_velocity_offset_m_s",*axes["rigid_normal_velocity_offset_m_s"]);direction=q["normal_velocity_direction"]
 p=[];v=[]
 for i in range(3):
  pi=AffineForm.constant(q["nominal_state"]["center_m"][i]).add(offsets[i]);vi=AffineForm.constant(q["nominal_state"]["linear_velocity_m_s"][i]).add(normal.scale(direction[i]));acc=gain.scale(q["constant_world_force_n"][i]/mass);vnext=vi.add(acc.scale(h));pnext=pi.add(vi.scale(h)).add(acc.scale(.5*h*h));p.append(pnext);v.append(vnext)
 guards=[]
 for g in q["separation_guards"]:
  gap=AffineForm.constant(-g["plane_offset_m"]-q["rigid_body"]["radius_m"])
  for n,pi in zip(g["unit_normal"],p):gap=gap.add(pi.scale(n))
  interval=gap.interval();guards.append({"guard_id":g["guard_id"],"gap_interval_m":interval.as_list(),"minimum_required_gap_m":g["minimum_gap_m"],"strictly_separated":interval.lower>g["minimum_gap_m"],"gap_affine_coefficients":dict(gap.coefficients),"gap_remainder_interval_m":gap.remainder.as_list()})
 state={"center_interval_m":[x.interval().as_list() for x in p],"linear_velocity_interval_m_s":[x.interval().as_list() for x in v],"center_affine_coefficients":[dict(x.coefficients) for x in p],"linear_velocity_affine_coefficients":[dict(x.coefficients) for x in v],"center_remainder_interval_m":[x.remainder.as_list() for x in p],"linear_velocity_remainder_interval_m_s":[x.remainder.as_list() for x in v]}
 result={"schema":"worldmodel.smooth-separated-taylor-flow-certificate.v1","status":"continuous_smooth_flow_enclosed","gate_2_evidence_identity":GATE2_IDENTITY,"policy_id":q["policy_id"],"step_duration_s":h,"uncertainty_dimension":5,"flow_polynomial_order":2,"analytical_truncation_remainder_zero":True,"state_enclosure":state,"separation_guard_certificates":guards,"every_guard_strictly_separated":all(x["strictly_separated"] for x in guards),"named_symbols_preserved":sorted({n for x in p+v for n,_ in x.coefficients}),"continuous_box_flow_enclosed":True,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["smooth_separated_taylor_flow_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
