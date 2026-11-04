"""Validation and materialization of the Round 671 typed task/goal ontology."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical
class TaskGoalOntologyError(ValueError):pass
FIELDS={"task_id","source_candidate_id","family","verb_sequence","entities","goal_evidence","goal_variables","observability","state_semantics","action_semantics","action_family","termination","physical_success_evaluation_allowed","decision_evaluation_allowed","fallback"}
OBS_FIELDS={"robot_state","object_state","contact_state","goal_state","success"}
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def materialize(gate1:dict[str,Any],ontology:dict[str,Any])->dict[str,Any]:
 if not _receipt(gate1,"evidence_identity") or gate1.get("status")!="pass" or ontology.get("gate1_evidence_identity")!=gate1.get("evidence_identity"):raise TaskGoalOntologyError("Gate 1 lineage differs")
 if ontology.get("schema")!="worldmodel.round671.task-goal-ontology.v1" or ontology.get("status")!="frozen-before-mapping-or-training":raise TaskGoalOntologyError("ontology differs")
 vocab=ontology.get("vocabulary",{});contracts=ontology.get("task_contracts")
 if not isinstance(contracts,list) or len(contracts)!=7:raise TaskGoalOntologyError("task population differs")
 source_class={row["id"]:row["classification"] for row in json.loads((Path(__file__).parents[1]/"specs/round671_gate1_multitask_asset_audit_policy.json").read_text())["candidates"]}
 seen=set();families=set();goal_counts={name:0 for name in vocab["goal_evidence"]};physical=decision=prediction_only=0
 for row in contracts:
  if set(row)!=FIELDS or not isinstance(row["task_id"],str) or row["task_id"] in seen or row["source_candidate_id"] not in source_class:raise TaskGoalOntologyError("task fields or identity differ")
  seen.add(row["task_id"]);families.add(row["family"])
  if not isinstance(row["verb_sequence"],list) or not row["verb_sequence"] or not isinstance(row["entities"],list) or not row["entities"]:raise TaskGoalOntologyError("task sequence or entities differ")
  if row["goal_evidence"] not in vocab["goal_evidence"] or row["termination"] not in vocab["termination"] or row["fallback"] not in vocab["fallback"]:raise TaskGoalOntologyError("task vocabulary differs")
  obs=row["observability"]
  if not isinstance(obs,dict) or set(obs)!=OBS_FIELDS or any(value not in vocab["observability"] for value in obs.values()):raise TaskGoalOntologyError("observability differs")
  if obs["goal_state"]!="observed" and row["goal_variables"]:raise TaskGoalOntologyError("unobserved goal variables are claimed")
  if row["goal_evidence"]=="observed_metric" and (obs["goal_state"]!="observed" or obs["success"]!="observed" or not row["goal_variables"]):raise TaskGoalOntologyError("metric goal lacks observations")
  if row["decision_evaluation_allowed"] and (not row["physical_success_evaluation_allowed"] or obs["success"]!="observed" or obs["goal_state"]!="observed"):raise TaskGoalOntologyError("decision outcome is not observable")
  if source_class[row["source_candidate_id"]]=="benchmark_only" and row["decision_evaluation_allowed"]:raise TaskGoalOntologyError("benchmark-only source promoted to decision training")
  goal_counts[row["goal_evidence"]]+=1;physical+=int(row["physical_success_evaluation_allowed"]);decision+=int(row["decision_evaluation_allowed"]);prediction_only+=int(row["fallback"]=="prediction_only")
 droid=ontology.get("droid_instruction_policy",{});boundary=ontology.get("shared_model_boundary",{})
 if droid!={"exact_task_string_is_task_instance_id":True,"semantic_parser_or_language_model_used":False,"empty_instruction_disposition":"stress_only_unknown_task","multi_step_instruction_may_not_be_collapsed_to_single_verb":True}:raise TaskGoalOntologyError("DROID instruction boundary differs")
 if not all(boundary.get(k) is True for k in ("task_token_required","body_token_required","native_coordinate_descriptor_required","availability_mask_required","unobserved_physical_goal_may_not_be_imputed","prediction_loss_may_use_only_observed_target_coordinates","decision_loss_requires_observed_action_outcomes")):raise TaskGoalOntologyError("shared model boundary differs")
 if ontology.get("training_allowed") or ontology.get("target_opening_allowed") or ontology.get("visual_processing_allowed") or ontology.get("hardware_dispatch_performed") or ontology.get("deployment_approved") or ontology.get("physical_execution_authorized"):raise TaskGoalOntologyError("ontology authority exceeds Gate 2")
 result={"schema":"worldmodel.round671.task-goal-ontology-certificate.v1","round":671,"gate":2,"status":"pass","gate1_evidence_identity":gate1["evidence_identity"],"task_contract_count":len(contracts),"distinct_task_family_count":len(families),"goal_evidence_counts":goal_counts,"physical_success_evaluable_task_count":physical,"decision_evaluable_task_count":decision,"prediction_only_task_count":prediction_only,"source_candidate_count":len(set(row["source_candidate_id"] for row in contracts)),"droid_exact_instruction_count":47,"unobserved_goals_imputed":False,"semantic_language_parser_used":False,"split_materialized":False,"targets_opened":False,"model_inference_performed":False,"training_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["task_goal_ontology_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def execute(gate1_path:Path,ontology_path:Path,output_path:Path):result=materialize(json.loads(gate1_path.read_text()),json.loads(ontology_path.read_text()));output_path.write_bytes(canonical(result));return result
__all__=["TaskGoalOntologyError","execute","materialize"]
