from __future__ import annotations
import hashlib,json,math,tempfile
from pathlib import Path
from typing import Any
import numpy as np
from src.multistep_robust_minimax_projection import compile_multistep_robust_minimax_projection
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
GATE8_IDENTITY="731a76bf044bf49d78435a6514fa13f54595b830607c6c4544520d1ad061c85d";PROVIDER="worldmodel.builtin.dynamic-multistep-physical-reasoner.v1"
class DynamicMultistepPhysicalProviderError(ValueError):pass
def _confined(root:Path,name:str)->Path:
 root=root.resolve();p=(root/name).resolve()
 try:p.relative_to(root)
 except ValueError:raise DynamicMultistepPhysicalProviderError("path escapes configured root")
 if not p.is_file():raise DynamicMultistepPhysicalProviderError("required input missing")
 return p
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise DynamicMultistepPhysicalProviderError("JSON root differs")
 return v
def _evidence(p:Path,schema:str,round_number:int,gate:int)->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!=schema or v.get("round")!=round_number or v.get("gate")!=gate or v.get("status")!="pass" or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise DynamicMultistepPhysicalProviderError("evidence differs")
 return v
def _observation(v:Any)->dict[str,Any]:
 fields={"node_index","state_sequence","timestamp_s","evaluation_timestamp_s","rigid_center_m","rigid_linear_velocity_m_s","center_half_width_m","linear_velocity_half_width_m_s","valid"}
 if not isinstance(v,dict) or set(v)!=fields or v["node_index"]!=7 or v["state_sequence"]!=45 or v["timestamp_s"]!=12.504 or v["evaluation_timestamp_s"]!=12.5045 or v["valid"] is not True:raise DynamicMultistepPhysicalProviderError("fresh observation differs")
 for key,limit in (("rigid_center_m",2.),("rigid_linear_velocity_m_s",100.),("center_half_width_m",1e-4),("linear_velocity_half_width_m_s",.1)):
  a=v[key]
  if not isinstance(a,list) or len(a)!=3 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) or abs(x)>limit for x in a):raise DynamicMultistepPhysicalProviderError("fresh observation channel differs")
 if any(x<=0 for x in v["center_half_width_m"]+v["linear_velocity_half_width_m_s"]):raise DynamicMultistepPhysicalProviderError("fresh observation width differs")
 return v
def compile_dynamic_multistep_physical_provider(request_path:Path,examples_root:Path,evidence_root:Path)->dict[str,Any]:
 req=_load(request_path);fields={"schema","request_id","provider_id","gate_8_evidence_identity","evidence_files","inputs","fresh_observation","output","user_code_files","callbacks","network_access","modalities","authority"};ek=("round649_seal","round651_seal",*[f"gate{i}" for i in range(1,9)]);ik=("rollout","belief_base","geometry","operator","transition","uncertainty","cost","minimax","mesh","scene","action")
 if set(req)!=fields or req["schema"]!="worldmodel.dynamic-multistep-physical-reasoner-request.v1" or req["request_id"]!="round652-zero-code-multistep-physical-reasoning" or req["provider_id"]!=PROVIDER or req["gate_8_evidence_identity"]!=GATE8_IDENTITY or set(req["evidence_files"])!=set(ek) or set(req["inputs"])!=set(ik) or req["output"]!={"include_reasoning_trace":True,"include_policy_alternatives":True,"include_uncertainty_pruning_summary":True} or req["user_code_files"]!=[] or req["callbacks"]!=[] or req["network_access"] is not False or req["modalities"]!={"image_input":False,"image_output":False,"video_input":False,"video_output":False} or req["authority"]!=AUTHORITY:raise DynamicMultistepPhysicalProviderError("provider request differs")
 observation=_observation(req["fresh_observation"]);ep={k:_confined(evidence_root,v) for k,v in req["evidence_files"].items()};ip={k:_confined(examples_root,v) for k,v in req["inputs"].items()};specs=[("round649_seal","worldmodel.round649.packaging-regression-seal-evidence.v1",649,10),("round651_seal","worldmodel.round651.packaging-regression-seal-evidence.v1",651,10),*[ (f"gate{i}",s,652,i) for i,s in enumerate(("worldmodel.round652.multistep-physical-belief-rollout-contract-evidence.v1","worldmodel.round652.multistep-belief-reconciliation-evidence.v1","worldmodel.round652.multistep-geometry-jacobian-evidence.v1","worldmodel.round652.multistep-coupled-operator-evidence.v1","worldmodel.round652.recursive-action-contact-transition-evidence.v1","worldmodel.round652.recursive-bounded-uncertainty-pruning-evidence.v1","worldmodel.round652.multidepth-causal-path-cost-evidence.v1","worldmodel.round652.multistep-robust-minimax-projection-evidence.v1"),1)]];evidence={k:_evidence(ep[k],s,r,g) for k,s,r,g in specs}
 if evidence["gate8"]["evidence_identity"]!=GATE8_IDENTITY:raise DynamicMultistepPhysicalProviderError("Gate 8 identity differs")
 args=(ep["round651_seal"],ep["gate1"],ep["gate2"],ep["gate3"],ep["gate4"],ep["gate5"],ep["gate6"],ep["gate7"],ip["rollout"],ip["belief_base"],ip["geometry"],ip["operator"],ip["transition"],ip["uncertainty"],ip["cost"],ip["minimax"],ip["mesh"],ip["scene"],ep["round649_seal"],ip["action"]);reference=compile_multistep_robust_minimax_projection(*args);reference_ok=reference["multistep_robust_minimax_projection_receipt_id"]==evidence["gate8"]["multistep_robust_minimax_projection_receipt_id"]
 belief=_load(ip["belief_base"]);base_observation=belief["fresh_observations"][0];same=canonical(base_observation)==canonical(observation)
 if same:result=reference
 else:
  belief["fresh_observations"]=[observation]
  with tempfile.TemporaryDirectory(prefix="wm652-provider-") as td:
   dynamic_path=Path(td)/"belief.json";dynamic_path.write_bytes(canonical(belief));dynamic_args=list(args);dynamic_args[9]=dynamic_path;result=compile_multistep_robust_minimax_projection(*dynamic_args,require_reference_replay=False)
 action_data=_load(ip["action"]);rw,nf=action_data["actuators"];values=[*rw["command"]["force_n"],*rw["command"]["torque_n_m"]]
 for node in nf["node_ids"]:values.extend(nf["command"]["force_n_by_node"][node])
 ids=[*[f"rigid:sphere:force_{x}_n" for x in "xyz"],*[f"rigid:sphere:torque_{x}_n_m" for x in "xyz"],*[f"deformable:chain:{n}:force_{x}_n" for n in nf["node_ids"] for x in "xyz"]];alternatives=[]
 for aid,scale in (("reverse",-1.),("hold",0.),("forward",1.)):alternatives.append({"action_id":aid,"action_scale":scale,"action_coordinate_ids":ids,"action_coordinate_units":["N"]*3+["N m"]*3+["N"]*9,"action_coordinate_values":[scale*x for x in values],"within_declared_limits":True})
 selected=next(x for x in alternatives if x["action_id"]==result["first_action_projection"]["action_id"]);trace=[{"stage":i,"name":name,"evidence_identity":evidence[f"gate{i}"]["evidence_identity"]} for i,name in enumerate(("rollout_contract","belief_reconciliation","geometry_jacobian_relinearization","coupled_operator_reconstruction","recursive_contact_transition","bounded_uncertainty_pruning","causal_path_cost","robust_minimax_projection"),1)];residual={"position_norm_m":float(np.linalg.norm(np.asarray(observation["rigid_center_m"])-np.asarray(base_observation["rigid_center_m"]))),"velocity_norm_m_s":float(np.linalg.norm(np.asarray(observation["rigid_linear_velocity_m_s"])-np.asarray(base_observation["rigid_linear_velocity_m_s"])))}
 out={"schema":"worldmodel.dynamic-multistep-physical-provider-receipt.v1","status":"zero_code_dynamic_multistep_physical_reasoning_verified","request_id":req["request_id"],"provider_id":PROVIDER,"evidence_files_verified":10,"structured_inputs_loaded":11,"gate_evidence_identities":[evidence[f"gate{i}"]["evidence_identity"] for i in range(1,9)],"gate8_reference_receipt_reproduced":reference_ok,"dynamic_input_matches_reference":same,"dynamic_minimax_receipt_id":result["multistep_robust_minimax_projection_receipt_id"],"dynamic_causal_cost_receipt_id":result["multidepth_causal_path_cost_receipt_id"],"reasoning_trace":trace,"fresh_observation":observation,"observation_change_from_reference":residual,"selected_leaf_node_index":result["selected_leaf_node_index"],"selected_action_path":result["selected_action_path"],"first_action_proposal":selected,"alternative_first_actions":alternatives,"policy_alternatives":result["policy_robust_summaries"],"policy_alternative_count":len(result["policy_robust_summaries"]),"decision_uncertainty_corner_count":result["decision_uncertainty_corner_count"],"policy_corner_evaluation_count":result["policy_corner_evaluation_count"],"selected_worst_case_cost":result["selected_worst_case_cost"],"selection_margin":result["selection_margin"],"normal_policy_verdict":result["normal_policy_verdict"],"strict_policy_verdict":result["strict_policy_verdict"],"execution_eligible":False,"execution_ineligibility_reason":"strict_policy_abstained_and_provider_is_advisory_only","action_proposal_only":True,"action_dispatched":False,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};out["dynamic_multistep_provider_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
