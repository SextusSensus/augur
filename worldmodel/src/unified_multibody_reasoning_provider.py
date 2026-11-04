from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from scipy.linalg import expm
from src.multibody_contact_lifecycle_audit import compile_multibody_contact_lifecycle
from src.multibody_event_driven_transition import compile_multibody_event_transition
from src.multibody_monolithic_coulomb_response import compile_multibody_monolithic_coulomb
from src.multibody_coupled_delassus import compile_multibody_coupled_delassus
from src.multibody_contact_frame_jacobian import compile_multibody_contact_jacobian
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
GATE8="b51bc33a6ef46f1bc5d085544a60f1feca031876c8e343389e001f98ee97764c";PROVIDER="worldmodel.builtin.nonvisual-multibody-reasoning.v1"
class UnifiedMultibodyProviderError(ValueError):pass
def _confined(root:Path,name:str)->Path:
 root=root.resolve();path=(root/name).resolve()
 try:path.relative_to(root)
 except ValueError:raise UnifiedMultibodyProviderError("path escapes configured root")
 if not path.is_file():raise UnifiedMultibodyProviderError("required input missing")
 return path
def _verified(path:Path,schema:str,gate:int,identity:str)->dict[str,Any]:
 v=json.loads(path.read_text(encoding="utf-8"));u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!=schema or v.get("round") not in (648,649) or v.get("gate")!=gate or v.get("status")!="pass" or stored!=identity or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise UnifiedMultibodyProviderError("evidence differs")
 return v
def compile_unified_multibody_reasoning(request_path:Path,examples_root:Path,evidence_root:Path)->dict[str,Any]:
 req=json.loads(request_path.read_text(encoding="utf-8"));fields={"schema","request_id","provider_id","gate_8_evidence_identity","evidence_files","inputs","uncertainty","refinement","output","user_code_files","callbacks","network_access","modalities","authority"}
 if not isinstance(req,dict) or set(req)!=fields or req["schema"]!="worldmodel.unified-multibody-reasoning-request.v1" or req["request_id"]!="round649-zero-code-multibody-next-state" or req["provider_id"]!=PROVIDER or req["gate_8_evidence_identity"]!=GATE8 or req["output"]!={"include_full_next_state":True,"include_certificates":True} or req["user_code_files"]!=[] or req["callbacks"]!=[] or req["network_access"] is not False or req["modalities"]!={"image_input":False,"image_output":False,"video_input":False,"video_output":False} or req["authority"]!=AUTHORITY:raise UnifiedMultibodyProviderError("request boundary differs")
 expected_inputs=("mesh","scene","candidate_query","event_query","jacobian_query","delassus_query","response_query","transition_query","lifecycle_query");expected_evidence=("gate1","gate2","gate3","gate4","gate5","gate6","gate7","gate8","predecessor")
 if set(req["inputs"])!=set(expected_inputs) or set(req["evidence_files"])!=set(expected_evidence):raise UnifiedMultibodyProviderError("input manifest differs")
 ip={k:_confined(examples_root,v) for k,v in req["inputs"].items()};ep={k:_confined(evidence_root,v) for k,v in req["evidence_files"].items()}
 schemas=["worldmodel.round649.multibody-contact-graph-scene-contract-evidence.v1","worldmodel.round649.multibody-contact-candidate-witness-evidence.v1","worldmodel.round649.multibody-continuous-event-order-evidence.v1","worldmodel.round649.multibody-contact-frame-jacobian-evidence.v1","worldmodel.round649.multibody-coupled-delassus-evidence.v1","worldmodel.round649.multibody-monolithic-coulomb-response-evidence.v1","worldmodel.round649.multibody-event-driven-transition-evidence.v1","worldmodel.round649.multibody-contact-lifecycle-audit-evidence.v1"]
 identities=[]
 for i,schema in enumerate(schemas,1):v=json.loads(ep[f"gate{i}"].read_text(encoding="utf-8"));identities.append(v.get("evidence_identity"));_verified(ep[f"gate{i}"],schema,i,v.get("evidence_identity"))
 if identities[-1]!=GATE8:raise UnifiedMultibodyProviderError("Gate 8 identity differs")
 pred=json.loads(ep["predecessor"].read_text(encoding="utf-8"));_verified(ep["predecessor"],"worldmodel.round648.packaging-regression-seal-evidence.v1",10,pred.get("evidence_identity"))
 args=[ep[f"gate{i}"] for i in range(7,0,-1)]+[ep["predecessor"]]+[ip[n] for n in expected_inputs]
 lifecycle=compile_multibody_contact_lifecycle(*args)
 transition=compile_multibody_event_transition(*args[1:-1])
 response=compile_multibody_monolithic_coulomb(*args[2:-2])
 operator=compile_multibody_coupled_delassus(*args[3:-3])
 kinematics=compile_multibody_contact_jacobian(*args[4:-4])
 uncertainty=req["uncertainty"]
 if uncertainty!={"sphere_radius_interval_m":[.099,.101],"rigid_mass_interval_kg":[1.9,2.1],"rigid_principal_inertia_interval_kg_m2":[.0075,.0085],"minimum_corner_delassus_eigenvalue_kg_inverse":.0008,"minimum_corner_cross_block_frobenius_kg_inverse":1.}:raise UnifiedMultibodyProviderError("uncertainty contract differs")
 scene=json.loads(ip["scene"].read_text(encoding="utf-8"));duration=scene["duration_s"];c0=np.array(scene["bodies"][1]["start_center_m"]);c1=np.array(scene["bodies"][1]["end_center_m"]);d0=.3;d1=.05;event_inter=[];event_env=[]
 for radius in uncertainty["sphere_radius_interval_m"]:
  event_inter.append(duration*(d0-radius)/(d0-d1));g0=-c0[2]-scene["environment"]["start_offset_m"]-radius;g1=-c1[2]-scene["environment"]["end_offset_m"]-radius;event_env.append(duration*g0/(g0-g1))
 event_inter_interval=[min(event_inter),max(event_inter)];event_env_interval=[min(event_env),max(event_env)]
 if event_env_interval[1]>=event_inter_interval[0]:raise UnifiedMultibodyProviderError("uncertain event order differs")
 H=np.array(operator["effective_metric"]);J=np.array(kinematics["stacked_jacobian"]);corners=[]
 for mass in uncertainty["rigid_mass_interval_kg"]:
  for inertia in uncertainty["rigid_principal_inertia_interval_kg_m2"]:
   local=H.copy();local[21:24,21:24]=np.eye(3)*mass;local[24:27,24:27]=np.eye(3)*inertia;W=J@np.linalg.inv(local)@J.T;corners.append({"mass_kg":mass,"principal_inertia_kg_m2":inertia,"minimum_delassus_eigenvalue_kg_inverse":float(np.linalg.eigvalsh(W)[0]),"cross_block_frobenius_kg_inverse":float(np.linalg.norm(W[:3,3:]))})
 if min(x["minimum_delassus_eigenvalue_kg_inverse"] for x in corners)<uncertainty["minimum_corner_delassus_eigenvalue_kg_inverse"] or min(x["cross_block_frobenius_kg_inverse"] for x in corners)<uncertainty["minimum_corner_cross_block_frobenius_kg_inverse"]:raise UnifiedMultibodyProviderError("uncertain operator differs")
 mesh=json.loads(ip["mesh"].read_text(encoding="utf-8"));nodes=sorted(mesh["nodes"],key=lambda x:x["node_id"]);masses=np.array([x["mass_kg"] for x in nodes]);M=np.diag(np.repeat(masses,3));K=np.array(H[:21,:21]-M)/(.001**2);v0=np.array(response["generalized_velocity_change"][:21]);T=transition["postevent_duration_s"];state_matrix=np.block([[np.zeros((21,21)),np.eye(21)],[-np.linalg.solve(M,K),np.zeros((21,21))]]);exact=expm(state_matrix*T)@np.concatenate((np.zeros(21),v0));schedule=req["refinement"]["substep_counts"]
 if req["refinement"]!={"substep_counts":[1,2,4,8],"minimum_observed_convergence_rate":.9}:raise UnifiedMultibodyProviderError("refinement contract differs")
 levels=[]
 for count in schedule:
  dt=T/count;x=np.zeros(21);v=v0.copy();A=M+dt*dt*K
  for _ in range(count):v=np.linalg.solve(A,M@v-dt*K@x);x=x+dt*v
  error=float(np.linalg.norm(x-exact[:21])+T*np.linalg.norm(v-exact[21:]));levels.append({"substep_count":count,"step_s":dt,"exact_reference_error_m":error})
 rates=[math.log(levels[i]["exact_reference_error_m"]/levels[i+1]["exact_reference_error_m"],2) for i in range(len(levels)-1)]
 if any(levels[i+1]["exact_reference_error_m"]>=levels[i]["exact_reference_error_m"] for i in range(len(levels)-1)) or min(rates)<req["refinement"]["minimum_observed_convergence_rate"]:raise UnifiedMultibodyProviderError(f"refinement differs: {levels}, {rates}")
 uncertainty_certificate={"sphere_radius_event_intervals_s":{"environment":event_env_interval,"interbody":event_inter_interval},"strict_environment_first_for_all_radius_corners":True,"rigid_mass_inertia_corners":corners}
 refinement_certificate={"levels":levels,"observed_convergence_rates":rates,"minimum_observed_convergence_rate":min(rates),"exact_reference":"matrix_exponential_linear_elastic_flow"}
 next_state={"time_s":.01,"deformable_position_m":transition["terminal_deformable_position_m"],"deformable_velocity_m_s":transition["terminal_deformable_velocity_m_s"],"rigid_center_m":transition["terminal_rigid_center_m"],"rigid_linear_velocity_m_s":transition["terminal_rigid_linear_velocity_m_s"],"rigid_angular_velocity_rad_s":transition["terminal_rigid_angular_velocity_rad_s"],"rigid_orientation_quaternion_wxyz":transition["terminal_rigid_orientation_quaternion_wxyz"],"active_contacts":lifecycle["terminal_active_contacts"],"released_contacts":lifecycle["terminal_released_contacts"]}
 receipt={"schema":"worldmodel.unified-multibody-reasoning-receipt.v1","status":"zero_code_nonvisual_multibody_reasoning_verified","request_id":req["request_id"],"provider_id":PROVIDER,"predecessor_evidence_identity":pred["evidence_identity"],"gate_evidence_identities":identities,"evidence_files_verified":8,"structured_inputs_loaded":9,"next_state":next_state,"certificates":{"event_order_receipt_id":json.loads(ep["gate3"].read_text())["continuous_event_order_receipt_id"],"contact_response_receipt_id":response["multibody_coulomb_response_receipt_id"],"transition_receipt_id":transition["multibody_transition_receipt_id"],"lifecycle_receipt_id":lifecycle["multibody_lifecycle_receipt_id"],"uncertainty":uncertainty_certificate,"refinement":refinement_certificate},"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"image_inputs_processed":0,"image_outputs_generated":0,"video_inputs_processed":0,"video_outputs_generated":0,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["unified_multibody_reasoning_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
