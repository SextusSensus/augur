from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from src.variable_scene_reasoning_contract import canonical

GATE1_ID="486d6dadd0dc38feb1eab3d8300d36474f5ef222aaa903d7f3f037f098745d26"
POLICY_SHA256="cdbfbe2fe895fef05e7741969293a8b0c567ed688d41658f5f7005659e9577a7"
class VirtualXarmPushSemanticLineageError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise VirtualXarmPushSemanticLineageError("semantic-lineage JSON differs") from error
 if not isinstance(value,dict):raise VirtualXarmPushSemanticLineageError("semantic-lineage JSON root differs")
 return value
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()

def audit_virtual_xarm_push_semantic_lineage(gate1_path:Path,policy_path:Path,cache_root:Path)->dict[str,Any]:
 gate1=_load(gate1_path)
 if not(gate1.get("schema")=="worldmodel.round664.virtual-xarm-push-source-evidence.v1" and gate1.get("status")=="pass" and gate1.get("evidence_identity")==GATE1_ID and _self_valid(gate1)):raise VirtualXarmPushSemanticLineageError("Gate 1 evidence differs")
 if hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA256:raise VirtualXarmPushSemanticLineageError("frozen semantic-lineage policy differs")
 policy=_load(policy_path)
 if not(policy.get("schema")=="worldmodel.round664.virtual-xarm-push-semantic-lineage-policy.v1" and policy.get("status")=="frozen-before-semantic-verdict" and policy.get("gate1_evidence_identity")==GATE1_ID):raise VirtualXarmPushSemanticLineageError("semantic-lineage policy differs")
 info=_load(cache_root/"meta/info.json");frame=pd.read_parquet(cache_root/"data/chunk-000/file-000.parquet")
 state_names=info["features"]["observation.state"]["names"]["motors"];action_names=info["features"]["action"]["names"]["motors"]
 states=np.stack(frame["observation.state"]);actions=np.stack(frame["action"])
 published=policy["published_interface"];candidate=policy["candidate_environment"]
 if not(states.shape==(20000,4) and actions.shape==(20000,3) and np.isfinite(states).all() and np.isfinite(actions).all() and state_names==published["state_names"] and action_names==published["action_names"]):raise VirtualXarmPushSemanticLineageError("published interface differs")
 if not(candidate["push_returned_state_dimension"]==3 and candidate["base_robot_state_dimension"]==4 and candidate["base_action_dimension"]==4):raise VirtualXarmPushSemanticLineageError("candidate environment record differs")
 unresolved=list(policy["required_semantics"])
 result={"schema":"worldmodel.round664.virtual-xarm-push-semantic-lineage-certificate.v1","status":"audit_verified_semantic_lineage_insufficient_training_blocked","gate1_evidence_identity":GATE1_ID,"virtual_xarm_push_source_receipt_id":gate1["virtual_xarm_push_source_receipt_id"],"publisher_revision":policy["publisher_revision"],"raw_archive":policy["raw_archive"],"converter":policy["converter"],"candidate_environment":candidate,"frame_count":len(frame),"episode_count":int(frame["episode_index"].nunique()),"state_dimension":states.shape[1],"action_dimension":actions.shape[1],"publisher_state_names":state_names,"publisher_action_names":action_names,"all_values_finite":True,"converter_preserves_raw_state_action_values":True,"authoritative_generation_wrapper_identified":False,"candidate_environment_predates_raw_archive":False,"candidate_interface_matches_published_interface":False,"dimensional_resemblance_accepted_as_semantics":False,"unresolved_required_semantics":unresolved,"semantic_qualification_completed":False,"semantic_training_eligible":False,"round_continuation_authorized":False,"blocking_reason":"raw_buffer_has_no_semantic_manifest_and_no_authoritative_generation_wrapper_links_its_4D_state_3D_action_interface_to_a_simulator;_the_later_candidate_environment_exposes_incompatible_3D_state_4D_action_interfaces","visual_processing_performed":False,"episode_roles_assigned":False,"prediction_targets_materialized":False,"test_targets_opened":False,"inference_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 result["virtual_xarm_push_semantic_lineage_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

__all__=["VirtualXarmPushSemanticLineageError","audit_virtual_xarm_push_semantic_lineage"]
