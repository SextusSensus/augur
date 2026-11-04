from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical,_volume
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle,_add,_cross,_dot,_norm,_scale,_sub
GATE2=("worldmodel.round647.nonlocal-vertex-triangle-closest-point-evidence.v1","162f817ea05de9c6186383d389162a8c4e97c67f82d808803f86f7e8322b79ad","689e769b6b85250276332d32a990a823f9d2c58e67232fde07b394cc8df5aa34")
class SweptNonlocalCCDError(ValueError):pass
def _positions(value,node_ids):
 if not isinstance(value,dict) or set(value)!=set(node_ids):raise SweptNonlocalCCDError("position keys differ")
 for p in value.values():
  if not isinstance(p,list) or len(p)!=3 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in p):raise SweptNonlocalCCDError("position values differ")
 return value
def _interpolate(start,end,t):return {n:[start[n][i]+t*(end[n][i]-start[n][i]) for i in range(3)] for n in start}
def compile_swept_nonlocal_ccd(gate2_path:Path,mesh_path:Path,query_path:Path)->dict[str,Any]:
 evidence=json.loads(gate2_path.read_text(encoding="utf-8"));unsigned=dict(evidence);stored=unsigned.pop("evidence_identity",None)
 if evidence.get("schema")!=GATE2[0] or evidence.get("status")!="pass" or stored!=GATE2[1] or evidence.get("closest_point_receipt_id")!=GATE2[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:raise SweptNonlocalCCDError("Gate 2 evidence differs")
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));query=json.loads(query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate2_evidence_identity","gate2_receipt_id","pair","motion_model","duration_s","contact_thickness_m","start_position_m","end_position_m","expected_outcome","authority"}
 if not isinstance(query,dict) or set(query)!=fields or query["schema"]!="worldmodel.swept-nonlocal-vertex-face-query.v1" or query["query_id"]!="round647-swept-nonlocal-ccd" or query["gate2_evidence_identity"]!=GATE2[1] or query["gate2_receipt_id"]!=GATE2[2] or query["pair"]!={"pair_id":"n0-terminal-face","vertex_node_id":"n0","face_node_ids":["n4","n5","n6"]} or query["motion_model"]!="linear_nodal" or query["expected_outcome"] not in {"collision","no_collision"} or query["authority"]!=AUTHORITY:raise SweptNonlocalCCDError("query differs")
 duration=query["duration_s"];thickness=query["contact_thickness_m"]
 if not isinstance(duration,(int,float)) or isinstance(duration,bool) or not math.isfinite(duration) or duration<=0 or duration>.1 or not isinstance(thickness,(int,float)) or isinstance(thickness,bool) or not math.isfinite(thickness) or thickness<=0 or thickness>.1:raise SweptNonlocalCCDError("time or thickness differs")
 node_ids=[n["node_id"] for n in mesh["nodes"]];start=_positions(query["start_position_m"],node_ids);end=_positions(query["end_position_m"],node_ids);face=query["pair"]["face_node_ids"];vertex=query["pair"]["vertex_node_id"]
 translations={n:_sub(end[n],start[n]) for n in face}
 if max(_norm(_sub(translations[n],translations[face[0]])) for n in face)>1e-12:raise SweptNonlocalCCDError("face motion is not rigid translation")
 start_w,start_b,start_region=closest_point_triangle(start[vertex],*[start[n] for n in face]);end_w,end_b,end_region=closest_point_triangle(end[vertex],*[end[n] for n in face]);start_sep=_sub(start[vertex],start_w);end_sep=_sub(end[vertex],end_w);start_distance=_norm(start_sep);end_distance=_norm(end_sep)
 if start_region!="face" or end_region!="face" or min(start_b+end_b)<=0 or max(abs(a-b) for a,b in zip(start_b,end_b))>1e-12 or _norm(_cross(start_sep,end_sep))>1e-12 or _dot(start_sep,end_sep)<=0:raise SweptNonlocalCCDError("affine interior witness differs")
 endpoint_volumes={};minimum_volume=math.inf
 for element in mesh["elements"]:
  ids=element["node_ids"];v0=_volume([start[n] for n in ids]);v1=_volume([end[n] for n in ids]);vm=_volume([_interpolate(start,end,.5)[n] for n in ids])
  if min(v0,v1,vm)<=1e-10 or abs(vm-.5*(v0+v1))>1e-12:raise SweptNonlocalCCDError("swept orientation or affine volume differs")
  endpoint_volumes[element["element_id"]]=[v0,v1];minimum_volume=min(minimum_volume,v0,v1)
 start_gap=start_distance-thickness;end_gap=end_distance-thickness;closing=(start_distance-end_distance)/duration
 collision=start_gap>0 and end_gap<=0 and closing>0
 if collision:
  alpha=start_gap/(start_distance-end_distance);epsilon=1e-12;lower=max(0.,alpha-epsilon);upper=min(1.,alpha+epsilon);lower_gap=start_gap+lower*(end_gap-start_gap);upper_gap=start_gap+upper*(end_gap-start_gap)
  if not (lower_gap>0 and upper_gap<0):raise SweptNonlocalCCDError("TOI bracket differs")
  outcome="collision";toi={"fraction":alpha,"time_s":alpha*duration,"lower_fraction":lower,"upper_fraction":upper,"lower_time_s":lower*duration,"upper_time_s":upper*duration,"bracket_width_s":(upper-lower)*duration,"lower_gap_m":lower_gap,"upper_gap_m":upper_gap}
 else:outcome="no_collision";toi=None
 if outcome!=query["expected_outcome"]:raise SweptNonlocalCCDError("expected outcome differs")
 receipt={"schema":"worldmodel.swept-nonlocal-vertex-face-ccd.v1","status":"earliest_contact_certified" if collision else "no_contact_certified","gate2_evidence_identity":stored,"gate2_receipt_id":GATE2[2],"query_id":query["query_id"],"pair":query["pair"],"motion_model":"linear_nodal_rigid_face_translation","duration_s":duration,"contact_thickness_m":thickness,"start_distance_m":start_distance,"end_distance_m":end_distance,"start_gap_m":start_gap,"end_gap_m":end_gap,"relative_normal_closing_speed_m_s":closing,"start_barycentric_coordinates":start_b,"end_barycentric_coordinates":end_b,"distance_is_affine_and_monotone":True,"no_earlier_contact_certificate":collision,"time_of_impact":toi,"swept_element_endpoint_volume_m3":endpoint_volumes,"minimum_swept_element_volume_m3":minimum_volume,"repository_fixture_only":True,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["swept_ccd_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
