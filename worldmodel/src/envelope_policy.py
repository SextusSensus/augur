"""Classify physical records against separate learning and deployment envelopes."""
from __future__ import annotations
import json,math
from collections import Counter,defaultdict
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .streaming_coverage import stream_top_level_array

CLASSES=("deployment_supported","extreme_outcome_training_only","recovery_training_only","invalid_command","invalid_workspace")
def speed(v):return math.hypot(float(v[0]),float(v[1]))
def classify(action,pre_velocity,post_velocity,positions,policy):
 values=[*action,*pre_velocity,*post_velocity,*[x for p in positions for x in p]]
 if not all(math.isfinite(float(x))for x in values):raise ContractValidationError("envelope classification received nonfinite value")
 tol=policy["numeric_tolerance"]
 if speed(action)>policy["command_speed_limit_m_s"]+tol:return"invalid_command"
 if max(abs(float(x))for p in positions for x in p)>policy["workspace_half_extent_m"]+tol:return"invalid_workspace"
 if speed(pre_velocity)>policy["deployment_object_speed_limit_m_s"]+tol:return"recovery_training_only"
 if speed(post_velocity)>policy["deployment_object_speed_limit_m_s"]+tol:return"extreme_outcome_training_only"
 return"deployment_supported"
def derive(round144:Path,roles_path:Path,round149:Path,policy:Mapping[str,Any]):
 if policy.get("clipping_allowed")is not False or policy.get("relabeling_allowed")is not False:raise ContractValidationError("clipping and relabeling must be false")
 roles_doc=json.loads(roles_path.read_text());roles={(x["iterations"],x["cone_friction"],x["friction"]):x["role"]for x in roles_doc["groups"]};counts=defaultdict(Counter);maxima=defaultdict(lambda:{"command_speed_m_s":0.,"pre_object_speed_m_s":0.,"post_object_speed_m_s":0.,"absolute_position_m":0.});total=0
 def add(role,source,action,pre,post,positions):
  nonlocal total
  category=classify(action,pre,post,positions,policy);key=f"{source}_{role}";counts[key][category]+=1;counts["all"][category]+=1;total+=1;m=maxima[key];m["command_speed_m_s"]=max(m["command_speed_m_s"],speed(action));m["pre_object_speed_m_s"]=max(m["pre_object_speed_m_s"],speed(pre));m["post_object_speed_m_s"]=max(m["post_object_speed_m_s"],speed(post));m["absolute_position_m"]=max(m["absolute_position_m"],max(abs(float(x))for p in positions for x in p))
 for row,_ in stream_top_level_array(round144):
  role=roles[(row["iterations"],row["cone_friction"],row["friction"])]
  for step in row["transition_trace"]:
   pre,post=step["pre_state"],step["post_state"];add(role,"observational",step["action_vector_m_s"],pre["object_velocity_m_s"],post["object_velocity_m_s"],[pre["robot_position_m"],pre["object_position_m"],post["robot_position_m"],post["object_position_m"]])
 for row,_ in stream_top_level_array(round149):
  k=row["source_key"];role=roles[(k["iterations"],k["cone_friction"],k["friction"])];request=row["initialization_request"];post=row["realized_transition"]["post_state"];add(role,"on_policy",row["action_vector_m_s"],request["object_velocity_m_s"],post["object_velocity_m_s"],[request["robot_position_m"],request["object_position_m"],post["robot_position_m"],post["object_position_m"]])
 if total!=260280:raise ContractValidationError("envelope policy did not classify the full corpus")
 return{"schema_version":"worldmodel-envelope-policy-manifest/1.0","records_classified":total,"classes":list(CLASSES),"counts":{k:dict(v)for k,v in sorted(counts.items())},"maxima":{k:v for k,v in sorted(maxima.items())},"policy":dict(policy),"invariants":{"values_modified":0,"values_clipped":0,"labels_rewritten":0,"original_roles_preserved":True,"runtime_authority_requires_deployment_supported_input":True,"out_of_envelope_runtime_disposition":"abstain_and_safe_controller"}}
__all__=["CLASSES","classify","derive"]
