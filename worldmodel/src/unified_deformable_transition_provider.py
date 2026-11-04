from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.coupled_constrained_uncertainty import CoupledConstrainedUncertaintyError,compile_coupled_constrained_uncertainty
from src.deformable_physical_state_contract import AUTHORITY,canonical
from src.holonomic_closed_chain import V_KEYS

PROVIDER={"provider_id":"builtin.round645.deformable_closed_chain","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"}
INPUTS={"deformable_state":"tetrahedral-state.json","contact":"contact-plane.json","closed_chain_state":"closed-chain-state.json","uncertainty":"coupled-constraint-uncertainty.json"}
ACTION={"kind":"structured_nodal_forces_and_initial_velocity","force_source":"deformable_state.external_forces","velocity_source":"deformable_state.nodes.velocity_m_s"}
OUTPUT={"contract":"worldmodel.unified-nonvisual-physical-transition.v1","include_constraint_certificates":True,"include_uncertainty_certificate":True}
MODALITIES={"structured_state_input":True,"structured_state_output":True,"image_input":False,"image_output":False,"video_input":False,"video_output":False}

class UnifiedDeformableTransitionError(ValueError):pass

def _load_request(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));fields={"schema","request_id","provider","operation","inputs","action_interface","time_step_s","output","modalities","required_evidence","user_code_files","callbacks","network_access","authority"}
 if not isinstance(value,dict) or set(value)!=fields or value["schema"]!="worldmodel.unified-nonvisual-transition-request.v1" or not isinstance(value["request_id"],str) or not value["request_id"] or value["provider"]!=PROVIDER or value["operation"]!="predict_coupled_physical_transition" or value["inputs"]!=INPUTS or value["action_interface"]!=ACTION or value["output"]!=OUTPUT or value["modalities"]!=MODALITIES or value["user_code_files"]!=[] or value["callbacks"]!=[] or value["network_access"]!="disabled" or value["authority"]!=AUTHORITY:raise UnifiedDeformableTransitionError("unified request boundary differs")
 if not isinstance(value["time_step_s"],(int,float)) or isinstance(value["time_step_s"],bool) or not math.isfinite(value["time_step_s"]) or value["time_step_s"]<=0:raise UnifiedDeformableTransitionError("time step differs")
 evidence=value["required_evidence"]
 if not isinstance(evidence,list) or len(evidence)!=8 or [x.get("gate") for x in evidence if isinstance(x,dict)]!=list(range(1,9)) or any(set(x)!={"gate","file","schema","evidence_identity"} for x in evidence):raise UnifiedDeformableTransitionError("evidence manifest differs")
 return value

def compile_unified_deformable_transition(request_path:Path,evidence_root:Path)->dict[str,Any]:
 request=_load_request(request_path);base=request_path.resolve().parent;input_path_map={}
 for key,filename in request["inputs"].items():
  if Path(filename).name!=filename:raise UnifiedDeformableTransitionError("input path traversal differs")
  path=(base/filename).resolve()
  if path.parent!=base or not path.is_file():raise UnifiedDeformableTransitionError(key+" input differs")
  input_path_map[key]=path
 gate_paths=[];identities=[]
 for expected in request["required_evidence"]:
  filename=expected["file"]
  if Path(filename).name!=filename:raise UnifiedDeformableTransitionError("evidence path traversal differs")
  path=(evidence_root.resolve()/filename).resolve()
  if path.parent!=evidence_root.resolve() or not path.is_file():raise UnifiedDeformableTransitionError("evidence file differs")
  value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
  if value.get("gate")!=expected["gate"] or value.get("schema")!=expected["schema"] or value.get("status")!="pass" or stored!=expected["evidence_identity"] or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:raise UnifiedDeformableTransitionError("evidence identity differs")
  gate_paths.append(path);identities.append(stored)
 input_paths=[input_path_map[key] for key in ("deformable_state","contact","closed_chain_state","uncertainty")]
 try:coupled=compile_coupled_constrained_uncertainty(*gate_paths[:7],*input_paths,float(request["time_step_s"]))
 except (CoupledConstrainedUncertaintyError,OSError,ValueError) as exc:raise UnifiedDeformableTransitionError(str(exc)) from exc
 chain=json.loads(input_paths[2].read_text(encoding="utf-8"));mechanism_velocity=coupled["nominal_solved_velocity"][-4:]
 for key,value in zip(V_KEYS,mechanism_velocity):chain["generalized_velocities"][key]=value
 provider_receipt={"provider_id":PROVIDER["provider_id"],"provider_interface":PROVIDER["interface"],"operation":request["operation"],"request_id":request["request_id"],"gate8_evidence_identity":identities[-1],"coupled_constraint_receipt_id":coupled["coupled_constraint_receipt_id"]};provider_receipt["provider_receipt_id"]=hashlib.sha256(canonical(provider_receipt)).hexdigest()
 out={"schema":"worldmodel.unified-nonvisual-physical-transition.v1","status":"unified_structured_transition_verified","request_id":request["request_id"],"provider":PROVIDER,"provider_receipt":provider_receipt,"operation":request["operation"],"time_step_s":float(request["time_step_s"]),"input_sha256":{key:hashlib.sha256(input_path_map[key].read_bytes()).hexdigest() for key in INPUTS},"evidence_identities":identities,"initial_deformable_state_id":json.loads(input_paths[0].read_text(encoding="utf-8"))["state_id"],"next_deformable_velocity_state":coupled["coupled_deformable_velocity_state"],"next_closed_chain_velocity_state":chain,"constraint_certificate":{"scenario_count":coupled["scenario_count"],"worst_constraint_residual_m_s":coupled["worst_constraint_residual_m_s"],"worst_stationarity_residual_n_s":coupled["worst_stationarity_residual_n_s"],"worst_schur_condition_number":coupled["worst_schur_condition_number"],"minimum_projection_energy_loss_j":coupled["minimum_projection_energy_loss_j"],"constraint_conservation_verified":coupled["constraint_conservation_verified"]},"contact_step_receipt_id":coupled["contact_step_receipt_id"],"closed_chain_receipt_id":coupled["closed_chain_receipt_id"],"coupled_constraint_receipt_id":coupled["coupled_constraint_receipt_id"],"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"image_inputs_processed":0,"image_outputs_generated":0,"video_inputs_processed":0,"video_outputs_generated":0,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY}
 out["unified_transition_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
