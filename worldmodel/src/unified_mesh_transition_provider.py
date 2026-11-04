from __future__ import annotations
import hashlib,json,math,tempfile
from pathlib import Path
from typing import Any
from src.conforming_tetrahedral_mesh_contract import AUTHORITY,canonical
from src.monolithic_equality_contact_solve import MonolithicConstraintError,compile_monolithic_equality_contact_solve
from src.boundary_face_friction_quadrature import SurfaceFrictionQuadratureError,compile_boundary_face_friction_quadrature
from src.self_contact_topology_exclusion import SelfContactTopologyError,compile_self_contact_topology_exclusion
from src.mesh_uncertainty_convergence import MeshUncertaintyConvergenceError,compile_mesh_uncertainty_convergence

PROVIDER={"provider_id":"builtin.round646.multielement_constrained","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"}
INPUTS={"mesh":"conforming-tetrahedral-mesh.json","global_assembly":"global-assembly-request.json","rest_assembly":"rest-assembly-request.json","monolithic_constraint":"monolithic-constraint-request.json","surface_friction":"surface-friction-quadrature-request.json","self_contact":"self-contact-topology-query.json","uncertainty_convergence":"uncertainty-convergence-request.json"}
ACTION={"kind":"structured_predicted_nodal_velocity_and_surface_traction","velocity_source":"monolithic_constraint.predicted_velocity_m_s","surface_traction_source":"surface_friction.normal_impulse_density_n_s_m2"}
OUTPUT={"contract":"worldmodel.unified-nonvisual-mesh-transition.v1","include_sparse_operator_certificate":True,"include_constraint_certificate":True,"include_surface_certificate":True,"include_uncertainty_certificate":True}
MODALITIES={"structured_state_input":True,"structured_state_output":True,"image_input":False,"image_output":False,"video_input":False,"video_output":False}
class UnifiedMeshTransitionError(ValueError):pass
def _request(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));fields={"schema","request_id","provider","operation","inputs","action_interface","output","modalities","required_evidence","user_code_files","callbacks","network_access","authority"}
 if not isinstance(value,dict) or set(value)!=fields or value["schema"]!="worldmodel.unified-mesh-transition-request.v1" or value["request_id"]!="round646-unified-multielement-transition" or value["provider"]!=PROVIDER or value["operation"]!="predict_multielement_constrained_transition" or value["inputs"]!=INPUTS or value["action_interface"]!=ACTION or value["output"]!=OUTPUT or value["modalities"]!=MODALITIES or value["user_code_files"]!=[] or value["callbacks"]!=[] or value["network_access"]!="disabled" or value["authority"]!=AUTHORITY:raise UnifiedMeshTransitionError("unified mesh request differs")
 evidence=value["required_evidence"]
 if not isinstance(evidence,list) or len(evidence)!=8 or [x.get("gate") for x in evidence if isinstance(x,dict)]!=list(range(1,9)) or any(set(x)!={"gate","file","schema","evidence_identity"} for x in evidence):raise UnifiedMeshTransitionError("evidence manifest differs")
 return value
def compile_unified_mesh_transition(request_path:Path,evidence_root:Path)->dict[str,Any]:
 request=_request(request_path);base=request_path.resolve().parent;inputs={};input_hashes={}
 for key,filename in request["inputs"].items():
  if Path(filename).name!=filename:raise UnifiedMeshTransitionError("input path traversal differs")
  path=(base/filename).resolve()
  if path.parent!=base or not path.is_file():raise UnifiedMeshTransitionError(key+" input differs")
  value=json.loads(path.read_text(encoding="utf-8"));inputs[key]=(path,value);input_hashes[key]=hashlib.sha256(canonical(value)).hexdigest()
 gate_paths=[];identities=[];evidence_values=[]
 for expected in request["required_evidence"]:
  filename=expected["file"]
  if Path(filename).name!=filename:raise UnifiedMeshTransitionError("evidence path traversal differs")
  path=(evidence_root.resolve()/filename).resolve()
  if path.parent!=evidence_root.resolve() or not path.is_file():raise UnifiedMeshTransitionError("evidence file differs")
  value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
  if value.get("gate")!=expected["gate"] or value.get("schema")!=expected["schema"] or value.get("status")!="pass" or stored!=expected["evidence_identity"] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise UnifiedMeshTransitionError("evidence identity differs")
  gate_paths.append(path);identities.append(stored);evidence_values.append(value)
 with tempfile.TemporaryDirectory(prefix="wm646-provider-") as temporary:
  root=Path(temporary);canonical_inputs={}
  for key,(_,value) in inputs.items():canonical_inputs[key]=root/request["inputs"][key];canonical_inputs[key].write_bytes(canonical(value))
  try:
   monolithic=compile_monolithic_equality_contact_solve(gate_paths[0],gate_paths[2],gate_paths[3],canonical_inputs["mesh"],canonical_inputs["rest_assembly"],canonical_inputs["monolithic_constraint"])
   surface=compile_boundary_face_friction_quadrature(gate_paths[4],canonical_inputs["mesh"],canonical_inputs["surface_friction"])
   self_contact=compile_self_contact_topology_exclusion(gate_paths[5],canonical_inputs["mesh"],canonical_inputs["self_contact"])
   uncertainty=compile_mesh_uncertainty_convergence(gate_paths[0],gate_paths[2],gate_paths[3],gate_paths[6],canonical_inputs["mesh"],canonical_inputs["rest_assembly"],canonical_inputs["uncertainty_convergence"])
  except (MonolithicConstraintError,SurfaceFrictionQuadratureError,SelfContactTopologyError,MeshUncertaintyConvergenceError,OSError,ValueError) as exc:raise UnifiedMeshTransitionError(str(exc)) from exc
 if monolithic["monolithic_solve_receipt_id"]!=evidence_values[4]["monolithic_solve_receipt_id"] or surface["surface_quadrature_receipt_id"]!=evidence_values[5]["surface_quadrature_receipt_id"] or self_contact["self_contact_topology_receipt_id"]!=evidence_values[6]["self_contact_topology_receipt_id"] or uncertainty["uncertainty_convergence_receipt_id"]!=evidence_values[7]["uncertainty_convergence_receipt_id"]:raise UnifiedMeshTransitionError("composed gate receipt differs")
 mesh=inputs["mesh"][1];dt=float(inputs["monolithic_constraint"][1]["time_step_s"]);reference={n["node_id"]:n["reference_position_m"] for n in mesh["nodes"]};velocity=monolithic["solved_velocity_m_s"];next_positions={n:[reference[n][i]+dt*velocity[n][i] for i in range(3)] for n in reference}
 provider_receipt={"provider_id":PROVIDER["provider_id"],"provider_interface":PROVIDER["interface"],"operation":request["operation"],"request_id":request["request_id"],"gate8_evidence_identity":identities[-1],"monolithic_solve_receipt_id":monolithic["monolithic_solve_receipt_id"],"surface_quadrature_receipt_id":surface["surface_quadrature_receipt_id"],"uncertainty_convergence_receipt_id":uncertainty["uncertainty_convergence_receipt_id"]};provider_receipt["provider_receipt_id"]=hashlib.sha256(canonical(provider_receipt)).hexdigest()
 out={"schema":"worldmodel.unified-nonvisual-mesh-transition.v1","status":"unified_multielement_transition_verified","request_id":request["request_id"],"provider":PROVIDER,"provider_receipt":provider_receipt,"operation":request["operation"],"time_step_s":dt,"input_canonical_sha256":input_hashes,"evidence_identities":identities,"mesh_id":mesh["mesh_id"],"node_ids":list(reference),"next_mesh_state":{"time":{"tick":1,"seconds":dt},"position_m":next_positions,"velocity_m_s":velocity},"constraint_certificate":{"selected_active_contact_ids":monolithic["selected_active_contact_ids"],"equality_residual_m_s":monolithic["equality_residual_m_s"],"complementarity_residual_n_m":monolithic["complementarity_residual_n_m"],"stationarity_residual_n_s":monolithic["stationarity_residual_n_s"],"projection_energy_loss_j":monolithic["projection_energy_loss_j"]},"surface_certificate":{"face_node_ids":surface["face_node_ids"],"normal_impulse_n_s":surface["normal_impulse_n_s"],"tangential_impulse_n_s":surface["tangential_impulse_n_s"],"frictional_work_j":surface["frictional_work_j"],"declared_pressure_not_applied_to_velocity":True},"self_contact_certificate":{"raw_proximity_candidate_count":self_contact["raw_proximity_candidate_count"],"accepted_self_contact_pair_count":self_contact["accepted_self_contact_pair_count"],"one_ring_exclusion_verified":self_contact["one_ring_exclusion_verified"]},"uncertainty_certificate":{"scenario_count":uncertainty["uncertainty_scenario_count"],"maximum_energy_conservation_residual_j":uncertainty["maximum_energy_conservation_residual_j"],"minimum_observed_convergence_order":uncertainty["minimum_observed_convergence_order"],"terminal_displacement_norm_interval_m":uncertainty["terminal_displacement_norm_interval_m"]},"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"image_inputs_processed":0,"image_outputs_generated":0,"video_inputs_processed":0,"video_outputs_generated":0,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};out["unified_mesh_transition_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
