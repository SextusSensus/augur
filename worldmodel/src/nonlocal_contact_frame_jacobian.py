from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle,_add,_cross,_dot,_norm,_scale,_sub
from src.swept_nonlocal_vertex_face_ccd import compile_swept_nonlocal_ccd
GATE3=("worldmodel.round647.swept-nonlocal-vertex-face-ccd-evidence.v1","cfa9935102c9fffcad38599f457f7d414612806c1d13015f4a10bc6636655bb4","8720261c01bd3ecb6bc51e0f694bd7cca4eec7985cf76f81df60902a9b981019")
class NonlocalContactJacobianError(ValueError):pass
def _finite3(value):return isinstance(value,list) and len(value)==3 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in value)
def _interpolate(start,end,t):return {n:[start[n][i]+t*(end[n][i]-start[n][i]) for i in range(3)] for n in start}
def compile_nonlocal_contact_jacobian(gate2_path:Path,gate3_path:Path,mesh_path:Path,sweep_path:Path,query_path:Path)->dict[str,Any]:
 evidence=json.loads(gate3_path.read_text(encoding="utf-8"));unsigned=dict(evidence);stored=unsigned.pop("evidence_identity",None)
 if evidence.get("schema")!=GATE3[0] or evidence.get("status")!="pass" or stored!=GATE3[1] or evidence.get("swept_ccd_receipt_id")!=GATE3[2] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:raise NonlocalContactJacobianError("Gate 3 evidence differs")
 try:sweep_receipt=compile_swept_nonlocal_ccd(gate2_path,mesh_path,sweep_path)
 except (OSError,ValueError) as exc:raise NonlocalContactJacobianError(str(exc)) from exc
 if sweep_receipt.get("swept_ccd_receipt_id")!=GATE3[2]:raise NonlocalContactJacobianError("Gate 3 sweep receipt differs")
 # Independently reconstruct the exact impact geometry after receipt verification.
 mesh=json.loads(mesh_path.read_text(encoding="utf-8"));sweep=json.loads(sweep_path.read_text(encoding="utf-8"));query=json.loads(query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate3_evidence_identity","gate3_receipt_id","nodal_velocity_m_s","frame_impulse_n_s","expected_relative_velocity_frame_m_s","authority"}
 if not isinstance(query,dict) or set(query)!=fields or query["schema"]!="worldmodel.nonlocal-contact-jacobian-query.v1" or query["query_id"]!="round647-impact-contact-jacobian" or query["gate3_evidence_identity"]!=GATE3[1] or query["gate3_receipt_id"]!=GATE3[2] or query["authority"]!=AUTHORITY or not _finite3(query["frame_impulse_n_s"]) or not _finite3(query["expected_relative_velocity_frame_m_s"]):raise NonlocalContactJacobianError("query differs")
 # Bind the full frozen sweep contract, not only copied impact values.
 if sweep.get("schema")!="worldmodel.swept-nonlocal-vertex-face-query.v1" or sweep.get("query_id")!="round647-swept-nonlocal-ccd" or sweep.get("gate2_evidence_identity")!="162f817ea05de9c6186383d389162a8c4e97c67f82d808803f86f7e8322b79ad" or sweep.get("expected_outcome")!="collision" or sweep.get("pair")!={"pair_id":"n0-terminal-face","vertex_node_id":"n0","face_node_ids":["n4","n5","n6"]} or sweep.get("authority")!=AUTHORITY:raise NonlocalContactJacobianError("sweep differs")
 node_order=[n["node_id"] for n in mesh["nodes"]];velocities=query["nodal_velocity_m_s"]
 if set(velocities)!=set(node_order) or any(not _finite3(v) for v in velocities.values()):raise NonlocalContactJacobianError("velocity differs")
 alpha=sweep_receipt["time_of_impact"]["fraction"]
 if abs(alpha-0.90272059936781)>1e-12:raise NonlocalContactJacobianError("impact time differs")
 position=_interpolate(sweep["start_position_m"],sweep["end_position_m"],alpha);face=sweep["pair"]["face_node_ids"];vertex=sweep["pair"]["vertex_node_id"];witness,bary,region=closest_point_triangle(position[vertex],*[position[n] for n in face]);separation=_sub(position[vertex],witness);distance=_norm(separation)
 if region!="face" or abs(distance-sweep["contact_thickness_m"])>2e-14 or min(bary)<=0:raise NonlocalContactJacobianError("impact witness differs")
 normal=_scale(separation,1/distance);edge=_sub(position[face[1]],position[face[0]]);tangent1=_scale(edge,1/_norm(edge));tangent2=_cross(normal,tangent1);tangent2=_scale(tangent2,1/_norm(tangent2));frame=[normal,tangent1,tangent2]
 orthogonality=max(abs(_dot(frame[i],frame[j])-(1. if i==j else 0.)) for i in range(3) for j in range(3));handedness=_dot(_cross(tangent1,tangent2),normal)
 columns=3*len(node_order);jacobian=[[0. for _ in range(columns)] for _ in range(3)]
 for row,direction in enumerate(frame):
  vi=node_order.index(vertex)*3
  for axis in range(3):jacobian[row][vi+axis]=direction[axis]
  for weight,node in zip(bary,face):
   base=node_order.index(node)*3
   for axis in range(3):jacobian[row][base+axis]=-weight*direction[axis]
 flat_velocity=[x for n in node_order for x in velocities[n]];components=[_dot(row,flat_velocity) for row in jacobian];face_velocity=[sum(bary[j]*velocities[face[j]][i] for j in range(3)) for i in range(3)];relative=_sub(velocities[vertex],face_velocity);direct=[_dot(direction,relative) for direction in frame];projection_error=max(abs(a-b) for a,b in zip(components,direct))
 if max(abs(a-b) for a,b in zip(components,query["expected_relative_velocity_frame_m_s"]))>2e-13:raise NonlocalContactJacobianError("expected relative velocity differs")
 impulse=query["frame_impulse_n_s"];generalized=[sum(jacobian[row][col]*impulse[row] for row in range(3)) for col in range(columns)];frame_power=_dot(impulse,components);nodal_power=_dot(generalized,flat_velocity);power_error=abs(frame_power-nodal_power);net=[sum(generalized[3*i+a] for i in range(len(node_order))) for a in range(3)]
 epsilon=1e-7
 def gap(t):
  moved={n:[position[n][i]+t*velocities[n][i] for i in range(3)] for n in node_order};q,_,_=closest_point_triangle(moved[vertex],*[moved[n] for n in face]);return _norm(_sub(moved[vertex],q))
 finite_difference=(gap(epsilon)-gap(-epsilon))/(2*epsilon);normal_derivative_error=abs(finite_difference-components[0])
 receipt={"schema":"worldmodel.nonlocal-contact-frame-jacobian.v1","status":"two_sided_contact_jacobian_verified","gate3_evidence_identity":stored,"gate3_receipt_id":GATE3[2],"query_id":query["query_id"],"impact_time_s":evidence["time_of_impact_s"],"node_order":node_order,"pair":sweep["pair"],"contact_position_m":witness,"contact_distance_m":distance,"barycentric_coordinates":bary,"contact_frame":{"normal":normal,"tangent_1":tangent1,"tangent_2":tangent2},"frame_orthogonality_max_error":orthogonality,"frame_handedness":handedness,"jacobian_shape":[3,columns],"contact_jacobian":jacobian,"jacobian_nonzero_count":sum(abs(x)>0 for row in jacobian for x in row),"relative_velocity_world_m_s":relative,"relative_velocity_frame_m_s":components,"direct_projection_max_error_m_s":projection_error,"normal_gap_derivative_finite_difference_m_s":finite_difference,"normal_gap_derivative_error_m_s":normal_derivative_error,"frame_impulse_n_s":impulse,"generalized_nodal_impulse_n_s":{n:generalized[3*i:3*i+3] for i,n in enumerate(node_order)},"net_generalized_impulse_n_s":net,"power_duality_error_j":power_error,"repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["contact_jacobian_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
