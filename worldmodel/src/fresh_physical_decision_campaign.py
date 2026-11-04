from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical
ROUND666_SEAL_ID="c4a179c0f120769269dd8731448b9510397b27ef5df8a477d53cbfa91bda2d55"
class FreshPhysicalDecisionCampaignError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionCampaignError("campaign JSON root differs")
 return value
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def compile_fresh_physical_decision_campaign(seal_path:Path,blind_path:Path,policy_path:Path)->dict[str,Any]:
 seal=_load(seal_path);blind=_load(blind_path);policy=_load(policy_path)
 if not(seal.get("schema")=="worldmodel.round666.completion-seal-evidence.v1" and seal.get("status")=="pass" and seal.get("evidence_identity")==ROUND666_SEAL_ID and _self_valid(seal)):raise FreshPhysicalDecisionCampaignError("Round 666 seal differs")
 if not(blind.get("blind_evaluation_receipt_id")==policy["round666_blind_evaluation_receipt_id"] and blind.get("scientific_verdict")=="negative_result_no_learned_claim" and blind.get("acceptance_criteria_passed")==8 and not blind.get("learned_claim_authorized")):raise FreshPhysicalDecisionCampaignError("Round 666 negative result differs")
 if not(policy["retroactive_round666_acceptance_forbidden"] and policy["same_campaign_retry_forbidden"] and policy["role_assignment_frozen_before_collection"] and policy["fresh_episode_total"]==sum(policy["fresh_roles"].values())==400 and policy["seed_namespace"]["last"]-policy["seed_namespace"]["first"]+1==400):raise FreshPhysicalDecisionCampaignError("fresh campaign boundary differs")
 if not(policy["decision_task"]["selection_fixed_before_simulator_outcome_calls"] and policy["all_acceptance_criteria_required"] and len(policy["required_properties"])==6):raise FreshPhysicalDecisionCampaignError("decision hypothesis differs")
 result={"schema":"worldmodel.round667.fresh-physical-decision-campaign.v1","status":"new_hypothesis_roles_and_decision_task_frozen","round666_seal_evidence_identity":ROUND666_SEAL_ID,"round666_negative_result_preserved":True,"hypothesis":policy["hypothesis"],"required_model_families":policy["required_model_families"],"fresh_roles":policy["fresh_roles"],"fresh_episode_total":policy["fresh_episode_total"],"seed_namespace":policy["seed_namespace"],"prediction_horizons":policy["prediction_horizons"],"decision_task":policy["decision_task"],"required_properties":policy["required_properties"],"all_acceptance_criteria_required":True,"round667_data_collected":False,"round667_training_executed":False,"round667_protected_targets_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["fresh_campaign_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FreshPhysicalDecisionCampaignError","compile_fresh_physical_decision_campaign"]
