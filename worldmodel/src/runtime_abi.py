"""Checkpoint-neutral, file-based causal rollout and action-proposal runtime ABI."""
from __future__ import annotations
import hashlib,json,math,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .streaming_coverage import sha
REQUEST_SCHEMA="worldmodel-runtime-request/1.0";RESPONSE_SCHEMA="worldmodel-runtime-response/1.0";DECISION_SCHEMA="worldmodel-runtime-decision/1.0"
def _load(path,label):
 try:return json.loads(Path(path).read_text(encoding="utf-8"))
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError(f"{label} is unreadable")from exc
def _finite(x):return isinstance(x,(int,float))and not isinstance(x,bool)and math.isfinite(x)
def _vec(x):return isinstance(x,list)and len(x)==2 and all(_finite(v)for v in x)
def _exact(value,fields,label):
 if not isinstance(value,Mapping)or set(value)!=set(fields):raise ContractValidationError(f"{label} fields differ")
def _identity(payload,key):return hashlib.sha256(canonical({k:v for k,v in payload.items()if k!=key})).hexdigest()[:16]
def validate_request(request):
 _exact(request,{"schema_version","observation","goal","embodiment","candidate_actions","runtime_policy","request_id"},"runtime request")
 if request["schema_version"]!=REQUEST_SCHEMA or request["request_id"]!=_identity(request,"request_id"):raise ContractValidationError("runtime request identity mismatch")
 obs=request["observation"];_exact(obs,{"observation_id","timestamp_s","environment_kind","frame","units","robot_position_m","object_position_m","object_velocity_m_s","contact_occurred","normal_impulse_n_s","confidence","missing_fields"},"runtime observation")
 if not isinstance(obs["observation_id"],str)or not obs["observation_id"]or not _finite(obs["timestamp_s"])or obs["environment_kind"]not in("physical","virtual")or obs["frame"]!="world"or obs["units"]!={"position":"m","velocity":"m/s","impulse":"N*s","time":"s"}or not all(_vec(obs[k])for k in("robot_position_m","object_position_m","object_velocity_m_s"))or not isinstance(obs["contact_occurred"],bool)or not _finite(obs["normal_impulse_n_s"])or obs["normal_impulse_n_s"]<0 or not _finite(obs["confidence"])or not 0<=obs["confidence"]<=1 or not isinstance(obs["missing_fields"],list)or any(not isinstance(x,str)or not x for x in obs["missing_fields"]):raise ContractValidationError("runtime observation is invalid")
 goal=request["goal"];_exact(goal,{"object_target_position_m","tolerance_m"},"runtime goal")
 if not _vec(goal["object_target_position_m"])or not _finite(goal["tolerance_m"])or goal["tolerance_m"]<=0:raise ContractValidationError("runtime goal is invalid")
 emb=request["embodiment"]
 if emb.get("schema_version")!="worldmodel-recursive-embodiment-manifest/1.0"or emb.get("state_interface",{}).get("frame")!="world"or emb.get("state_interface",{}).get("position_unit")!="m"or emb.get("state_interface",{}).get("velocity_unit")!="m/s"or emb.get("action_interface",{}).get("control_mode")!="cartesian_velocity"or emb.get("action_interface",{}).get("frame")!="world"or emb.get("action_interface",{}).get("velocity_unit")!="m/s"or emb.get("action_interface",{}).get("duration_unit")!="s"or emb.get("action_interface",{}).get("control_hz")!=5.0 or emb.get("adapter",{}).get("contains_planning_logic")is not False or emb.get("adapter",{}).get("contains_world_dynamics")is not False:raise ContractValidationError("runtime embodiment contract is incompatible")
 limit=float(emb.get("limits",{}).get("workspace_half_extent_m",-1));max_obj=float(emb.get("limits",{}).get("maximum_object_speed_m_s",-1));max_action=float(emb.get("action_interface",{}).get("maximum_speed_m_s",-1))
 if limit<=0 or max_obj<=0 or max_action<=0 or any(abs(x)>limit for k in("robot_position_m","object_position_m")for x in obs[k])or math.hypot(*obs["object_velocity_m_s"])>max_obj:raise ContractValidationError("runtime observation exceeds embodiment limits")
 actions=request["candidate_actions"]
 if not isinstance(actions,list)or not actions:raise ContractValidationError("runtime candidate actions are empty")
 ids=set()
 for action in actions:
  if not isinstance(action,Mapping):raise ContractValidationError("runtime action must be an object")
  _exact(action,{"action_id","velocity_m_s","duration_s"},"runtime action");aid=action["action_id"]
  if not isinstance(aid,str)or not aid or aid in ids or not _vec(action["velocity_m_s"])or math.hypot(*action["velocity_m_s"])>max_action or action["duration_s"]!=.2:raise ContractValidationError("runtime action is invalid")
  ids.add(aid)
 policy=request["runtime_policy"];expected={"rollout_depth":9,"minimum_model_confidence":.8,"maximum_position_std_m":.05,"physics_residual_tolerance_m":.02,"uncertainty_cost_weight":2.,"action_effort_weight":.1,"out_of_support_disposition":"abstain","requires_independent_safety_controller":True}
 if policy!=expected:raise ContractValidationError("runtime policy differs from frozen ABI")
 return json.loads(json.dumps(request))
def prepare(observation_path:Path,goal_path:Path,embodiment_path:Path,actions_path:Path,output:Path):
 output=output.resolve()
 if output.exists():raise ContractValidationError("runtime request output exists; overwrite disabled")
 payload={"schema_version":REQUEST_SCHEMA,"observation":_load(observation_path,"runtime observation"),"goal":_load(goal_path,"runtime goal"),"embodiment":_load(embodiment_path,"runtime embodiment"),"candidate_actions":_load(actions_path,"runtime actions"),"runtime_policy":{"rollout_depth":9,"minimum_model_confidence":.8,"maximum_position_std_m":.05,"physics_residual_tolerance_m":.02,"uncertainty_cost_weight":2.,"action_effort_weight":.1,"out_of_support_disposition":"abstain","requires_independent_safety_controller":True}};payload["request_id"]=_identity(payload,"request_id");validate_request(payload);output.write_bytes(canonical(payload));return{"request_id":payload["request_id"],"output":str(output),"candidate_actions":len(payload["candidate_actions"]),"status":{"model_executed":False,"training_started":False,"command_executed":False}}
def _response(request,response):
 _exact(response,{"schema_version","request_id","adapter","status","predictions","abstention_reasons","response_id"},"runtime response")
 if response["schema_version"]!=RESPONSE_SCHEMA or response["request_id"]!=request["request_id"]or response["response_id"]!=_identity(response,"response_id"):raise ContractValidationError("runtime response identity or request binding mismatch")
 adapter=response["adapter"];_exact(adapter,{"adapter_id","adapter_version","framework","checkpoint_sha256","training_run_sha256"},"model adapter")
 if not all(isinstance(adapter[k],str)and adapter[k]for k in("adapter_id","adapter_version","framework"))or any(not isinstance(adapter[k],str)or len(adapter[k])!=64 or any(c not in "0123456789abcdef" for c in adapter[k]) for k in("checkpoint_sha256","training_run_sha256")):raise ContractValidationError("model adapter identity is invalid")
 if response["status"]=="abstain":
  if response["predictions"]!=[]or not isinstance(response["abstention_reasons"],list)or not response["abstention_reasons"]:raise ContractValidationError("adapter abstention contract differs")
  return response
 if response["status"]!="predictions_ready"or response["abstention_reasons"]!=[]:raise ContractValidationError("runtime response status differs")
 predictions=response["predictions"]
 if not isinstance(predictions,list)or any(not isinstance(p,Mapping)for p in predictions)or{p.get("action_id")for p in predictions}!={a["action_id"]for a in request["candidate_actions"]}or len(predictions)!=len(request["candidate_actions"]):raise ContractValidationError("response actions do not exactly cover request")
 for p in predictions:
  _exact(p,{"action_id","model_confidence","support","hard_constraint_violations","rollout"},"action prediction")
  if not _finite(p["model_confidence"])or not 0<=p["model_confidence"]<=1 or not isinstance(p["support"],bool)or not isinstance(p["hard_constraint_violations"],list):raise ContractValidationError("action prediction authority fields are invalid")
  rollout=p["rollout"]
  if not isinstance(rollout,list)or len(rollout)!=request["runtime_policy"]["rollout_depth"]:raise ContractValidationError("rollout depth differs")
  prior=request["observation"]["object_position_m"]
  for depth,step in enumerate(rollout,1):
   _exact(step,{"depth","object_position_m","object_velocity_m_s","contact_probability","normal_impulse_n_s","position_std_m"},"rollout step")
   if step["depth"]!=depth or not _vec(step["object_position_m"])or not _vec(step["object_velocity_m_s"])or not _finite(step["contact_probability"])or not 0<=step["contact_probability"]<=1 or not _finite(step["normal_impulse_n_s"])or step["normal_impulse_n_s"]<0 or not _finite(step["position_std_m"])or step["position_std_m"]<0:raise ContractValidationError("rollout step is invalid")
   expected=[prior[i]+step["object_velocity_m_s"][i]*.2 for i in range(2)];residual=math.hypot(*(step["object_position_m"][i]-expected[i]for i in range(2)))
   if residual>request["runtime_policy"]["physics_residual_tolerance_m"]+1e-15 or(step["contact_probability"]<.5 and step["normal_impulse_n_s"]!=0):raise ContractValidationError("rollout violates frozen kinematic or contact physics")
   prior=step["object_position_m"]
 return response
def derive_decision(request,response):
 request=validate_request(request);response=_response(request,response);policy=request["runtime_policy"]
 if response["status"]=="abstain":status="abstained_adapter";selected=None;reasons=list(response["abstention_reasons"]);ranking=[]
 else:
  ranking=[];goal=request["goal"]["object_target_position_m"]
  action_map={a["action_id"]:a for a in request["candidate_actions"]}
  for pred in response["predictions"]:
   terminal=pred["rollout"][-1];goal_distance=math.dist(terminal["object_position_m"],goal);max_std=max(x["position_std_m"]for x in pred["rollout"]);admissible=pred["support"]and pred["model_confidence"]>=policy["minimum_model_confidence"]and max_std<=policy["maximum_position_std_m"]and not pred["hard_constraint_violations"];effort=math.hypot(*action_map[pred["action_id"]]["velocity_m_s"]);cost=goal_distance+policy["uncertainty_cost_weight"]*max_std+policy["action_effort_weight"]*effort;ranking.append({"action_id":pred["action_id"],"admissible":admissible,"goal_distance_m":goal_distance,"maximum_position_std_m":max_std,"cost":cost})
  ranking.sort(key=lambda x:(x["cost"],x["action_id"]));eligible=[x for x in ranking if x["admissible"]]
  if eligible:status="command_proposal";selected=eligible[0]["action_id"];reasons=[]
  else:status="abstained_no_admissible_action";selected=None;reasons=["model_support_or_uncertainty"]
 decision={"schema_version":DECISION_SCHEMA,"request_id":request["request_id"],"response_id":response["response_id"],"adapter":response["adapter"],"status":status,"selected_action_id":selected,"ranking":ranking,"abstention_reasons":reasons,"authority":{"proposal_only":True,"requires_independent_safety_controller":True,"command_executed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}};decision["decision_id"]=_identity(decision,"decision_id");return decision
def decide(request_path:Path,response_path:Path,output:Path):
 output=output.resolve()
 if output.exists():raise ContractValidationError("runtime decision output exists; overwrite disabled")
 request=_load(request_path,"runtime request");response=_load(response_path,"runtime response");decision=derive_decision(request,response);output.mkdir(parents=True);shutil.copyfile(request_path,output/"request.json");shutil.copyfile(response_path,output/"response.json");(output/"decision.json").write_bytes(canonical(decision));files={name:sha(output/name)for name in("request.json","response.json","decision.json")};(output/"artifact_manifest.json").write_bytes(canonical({"schema_version":"worldmodel-runtime-decision-manifest/1.0","files":files}));return{"decision_id":decision["decision_id"],"status":decision["status"],"selected_action_id":decision["selected_action_id"],"output":str(output),"authority":decision["authority"]}
def inspect(directory:Path):
 directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json","runtime decision manifest")
 if set(manifest.get("files",{}))!={"request.json","response.json","decision.json"}or any(sha(directory/name)!=digest for name,digest in manifest["files"].items()):raise ContractValidationError("runtime decision package integrity failure")
 derived=derive_decision(_load(directory/"request.json","runtime request"),_load(directory/"response.json","runtime response"));stored=_load(directory/"decision.json","runtime decision")
 if stored!=derived:raise ContractValidationError("runtime decision differs from verified request and response")
 return{"decision_id":stored["decision_id"],"status":stored["status"],"selected_action_id":stored["selected_action_id"],"adapter":stored["adapter"],"authority":stored["authority"],"artifacts_verified":3}
__all__=["decide","derive_decision","inspect","prepare","validate_request"]
