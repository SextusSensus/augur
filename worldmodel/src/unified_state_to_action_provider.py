from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from src.canonical_embodiment_action_mapping import compile_embodiment_action_mapping
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical

GATE8="c9a1c456dcaaeb7e2aaa28be37ae837c8876807ad08f55e6ce0f127926ce9bde";PROVIDER="worldmodel.builtin.nonvisual-state-to-action.v1"
class UnifiedStateToActionError(ValueError):pass
def _confined(root:Path,name:str)->Path:
 root=root.resolve();p=(root/name).resolve()
 try:p.relative_to(root)
 except ValueError:raise UnifiedStateToActionError("path escapes configured root")
 if not p.is_file():raise UnifiedStateToActionError("required input missing")
 return p
def _verify(path:Path,schema:str,gate:int)->dict[str,Any]:
 v=json.loads(path.read_text());u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!=schema or v.get("round")!=650 or v.get("gate")!=gate or v.get("status")!="pass" or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise UnifiedStateToActionError("evidence differs")
 return v
def compile_unified_state_to_action(request_path:Path,examples_root:Path,evidence_root:Path)->dict[str,Any]:
 req=json.loads(request_path.read_text());fields={"schema","request_id","provider_id","gate_8_evidence_identity","evidence_files","inputs","selected_embodiment_id","output","user_code_files","callbacks","network_access","modalities","authority"}
 expected_inputs=("world_request","action","event_query","transition_query","attribution_query","evaluation_query","minimax_query","replan_query","mapping_query");expected_evidence=tuple(f"gate{i}" for i in range(1,9))
 if not isinstance(req,dict) or set(req)!=fields or req["schema"]!="worldmodel.unified-state-to-action-request.v1" or req["request_id"]!="round650-zero-code-embodied-reasoning" or req["provider_id"]!=PROVIDER or req["gate_8_evidence_identity"]!=GATE8 or set(req["inputs"])!=set(expected_inputs) or set(req["evidence_files"])!=set(expected_evidence) or req["selected_embodiment_id"]!="yaw90-mounted-si" or req["output"]!={"include_reasoning_trace":True,"include_alternative_action_mappings":True} or req["user_code_files"]!=[] or req["callbacks"]!=[] or req["network_access"] is not False or req["modalities"]!={"image_input":False,"image_output":False,"video_input":False,"video_output":False} or req["authority"]!=AUTHORITY:raise UnifiedStateToActionError("request boundary differs")
 ip={k:_confined(examples_root,v) for k,v in req["inputs"].items()};ep={k:_confined(evidence_root,v) for k,v in req["evidence_files"].items()};schemas=("worldmodel.round650.multibody-actuator-action-injection-evidence.v1","worldmodel.round650.action-conditioned-multibody-event-timing-evidence.v1","worldmodel.round650.action-conditioned-coupled-transition-evidence.v1","worldmodel.round650.matched-action-causal-effect-attribution-evidence.v1","worldmodel.round650.physical-goal-cost-constraint-evaluation-evidence.v1","worldmodel.round650.robust-physical-action-minimax-evidence.v1","worldmodel.round650.fresh-state-receding-horizon-evidence.v1","worldmodel.round650.canonical-embodiment-action-mapping-evidence.v1");evidence=[]
 for i,s in enumerate(schemas,1):evidence.append(_verify(ep[f"gate{i}"],s,i))
 if evidence[-1]["evidence_identity"]!=GATE8:raise UnifiedStateToActionError("Gate 8 identity differs")
 mapped=compile_embodiment_action_mapping(ep["gate7"],ep["gate6"],ep["gate5"],ep["gate4"],ep["gate3"],ep["gate2"],ep["gate1"],ip["world_request"],examples_root,evidence_root,ip["action"],ip["event_query"],ip["transition_query"],ip["attribution_query"],ip["evaluation_query"],ip["minimax_query"],ip["replan_query"],ip["mapping_query"])
 if mapped["embodiment_action_mapping_receipt_id"]!=evidence[-1]["embodiment_action_mapping_receipt_id"]:raise UnifiedStateToActionError("Gate 8 replay differs")
 selected=[x for x in mapped["mapping_records"] if x["embodiment_id"]==req["selected_embodiment_id"] and x["branch_id"]==mapped["selected_branch_id"]]
 if len(selected)!=1:raise UnifiedStateToActionError("selected mapping differs")
 trace=[{"stage":1,"name":"action_injection","evidence_identity":evidence[0]["evidence_identity"]},{"stage":2,"name":"action_conditioned_event_timing","evidence_identity":evidence[1]["evidence_identity"]},{"stage":3,"name":"coupled_state_transition","evidence_identity":evidence[2]["evidence_identity"]},{"stage":4,"name":"causal_effect_attribution","evidence_identity":evidence[3]["evidence_identity"]},{"stage":5,"name":"goal_cost_constraints","evidence_identity":evidence[4]["evidence_identity"]},{"stage":6,"name":"robust_minimax_abstention","evidence_identity":evidence[5]["evidence_identity"]},{"stage":7,"name":"fresh_state_feedback","evidence_identity":evidence[6]["evidence_identity"]},{"stage":8,"name":"embodiment_mapping","evidence_identity":evidence[7]["evidence_identity"]}]
 r={"schema":"worldmodel.unified-state-to-action-receipt.v1","status":"zero_code_nonvisual_state_to_action_verified","request_id":req["request_id"],"provider_id":PROVIDER,"gate_evidence_identities":[x["evidence_identity"] for x in evidence],"evidence_files_verified":8,"structured_inputs_loaded":9,"reasoning_trace":trace,"prior_robust_branch_id":evidence[5]["selected_branch_id"],"fresh_state_replanned_branch_id":evidence[6]["replanned_branch_id"],"plan_revised_from_fresh_state":evidence[6]["plan_revised"],"selected_embodiment_id":req["selected_embodiment_id"],"action_proposal":selected[0],"alternative_action_mappings":mapped["mapping_records"],"action_proposal_only":True,"action_dispatched":False,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"image_inputs_processed":0,"image_outputs_generated":0,"video_inputs_processed":0,"video_outputs_generated":0,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};r["unified_state_to_action_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
