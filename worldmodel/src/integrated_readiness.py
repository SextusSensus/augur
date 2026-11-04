"""Integrate recipe, record-derived data, envelope policy, and embodiment."""
from __future__ import annotations
import hashlib,json,math,re,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError
from .portable_semantics import derive_portable_semantics
from .sealed_evaluation import validate_reservation_payload
from .recursive_onboarding import validate_dataset
from .streaming_coverage import sha
ROOT=Path(__file__).resolve().parents[1];SCHEMA="worldmodel-integrated-readiness-project/1.0";SEALED_SCHEMA="worldmodel-integrated-readiness-project/1.1";SEALED_ARTIFACT="sealed_evaluation_reservation";ARTIFACTS=("resolved_recipe_plan","record_derived_dataset_manifest","envelope_policy_manifest","embodiment_manifest")
def canonical(v:Any)->bytes:return(json.dumps(v,separators=(",",":"),sort_keys=True)+"\n").encode()
def mapping(v,label):
 if not isinstance(v,Mapping):raise ContractValidationError(f"{label} must be an object")
 return v
def exact(v,fields,label):
 if set(v)!=fields:raise ContractValidationError(f"{label} fields differ")
def validate_project(v):
 v=mapping(v,"project");schema=v.get("schema_version");fields={"schema_version","project",*ARTIFACTS,"action","export"}|({SEALED_ARTIFACT}if schema==SEALED_SCHEMA else set());exact(v,fields,"project")
 if schema not in{SCHEMA,SEALED_SCHEMA}or v["action"]!="resolve-readiness-only":raise ContractValidationError("unsupported readiness schema or action")
 identity=mapping(v["project"],"identity");exact(identity,{"name","owner","purpose"},"identity")
 if not isinstance(identity["name"],str)or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",identity["name"]):raise ContractValidationError("unsafe project name")
 if any(not isinstance(identity[k],str)or not identity[k].strip()for k in("owner","purpose")):raise ContractValidationError("owner and purpose required")
 for k in ARTIFACTS+((SEALED_ARTIFACT,)if schema==SEALED_SCHEMA else()):
  a=mapping(v[k],k);exact(a,{"path","sha256"},k)
  if not isinstance(a["path"],str)or not a["path"]or not isinstance(a["sha256"],str)or not re.fullmatch(r"[0-9a-f]{64}",a["sha256"]):raise ContractValidationError(f"invalid artifact identity: {k}")
 e=mapping(v["export"],"export");exact(e,{"directory","overwrite"},"export")
 if not isinstance(e["directory"],str)or not e["directory"]or e["overwrite"]is not False:raise ContractValidationError("non-overwriting export required")
 return json.loads(json.dumps(v))
def resolve_artifact(project_path,a):
 p=Path(a["path"]);p=p.resolve()if p.is_absolute()else(project_path.parent/p).resolve()
 if not p.is_file()or sha(p)!=a["sha256"]:raise ContractValidationError("artifact missing or hash mismatch")
 return p
def export_path(project_path,relative):
 p=Path(relative)
 if p.is_absolute():raise ContractValidationError("export must be relative")
 repository_root=ROOT.resolve();parent=project_path.parent.resolve()
 root=repository_root if project_path.resolve().is_relative_to(repository_root)else parent;p=(parent/p).resolve()
 if p==root or root not in p.parents:raise ContractValidationError("export escapes project directory")
 return p
def create_readiness_project(project_dir:Path,*,name:str,owner:str,purpose:str,artifacts:Mapping[str,Path]):
 """Create a self-contained, non-overwriting readiness project from user inputs."""
 project_dir=project_dir.resolve()
 if project_dir.exists():raise ContractValidationError("project directory already exists")
 artifact_keys=set(artifacts)
 if artifact_keys!=set(ARTIFACTS)and artifact_keys!=set(ARTIFACTS)|{SEALED_ARTIFACT}:raise ContractValidationError("readiness artifacts differ")
 sources={k:Path(v).resolve()for k,v in artifacts.items()}
 if any(not p.is_file()for p in sources.values()):raise ContractValidationError("readiness input is missing or not a file")
 try:dataset=json.loads(sources["record_derived_dataset_manifest"].read_text());policy=json.loads(sources["envelope_policy_manifest"].read_text())
 except(OSError,json.JSONDecodeError)as exc:raise ContractValidationError("dataset or policy manifest is unreadable")from exc
 validate_dataset(dataset);source_dataset=json.loads(json.dumps(dataset));portable=dataset.get("schema_version")in{"worldmodel-recursive-dataset-manifest/1.1","worldmodel-recursive-dataset-manifest/1.2","worldmodel-recursive-dataset-manifest/1.3","worldmodel-recursive-dataset-manifest/1.4","worldmodel-recursive-dataset-manifest/1.5"};dependencies=[];preverified={}
 if portable:
  source_root=sources["record_derived_dataset_manifest"].parent.resolve()
  for item in dataset["artifacts"]:
   relative=Path(item["path"])
   if relative.is_absolute():raise ContractValidationError("portable dataset dependency must be relative")
   dependency=(source_root/relative).resolve()
   if dependency==source_root or source_root not in dependency.parents:raise ContractValidationError("portable dataset dependency escapes manifest directory")
   if not dependency.is_file()or sha(dependency)!=item["sha256"]:raise ContractValidationError(f"portable dataset dependency missing or hash mismatch: {item['role']}")
   safe_role=item["role"]
   if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}",safe_role):raise ContractValidationError("portable dataset role is unsafe")
   item["path"]=f"dataset_artifacts/{safe_role}.jsonl";dependencies.append((dependency,item["path"]))
  lineage=mapping(policy.get("lineage"),"policy lineage");original_dataset_hash=sha(sources["record_derived_dataset_manifest"])
  if lineage.get("record_derived_dataset_manifest")!=original_dataset_hash:raise ContractValidationError("portable policy lineage does not match source dataset manifest")
  if source_dataset["schema_version"]in{"worldmodel-recursive-dataset-manifest/1.2","worldmodel-recursive-dataset-manifest/1.3","worldmodel-recursive-dataset-manifest/1.4","worldmodel-recursive-dataset-manifest/1.5"}:preverified=derive_portable_semantics(sources["record_derived_dataset_manifest"],source_dataset,policy)
  dataset_bytes=canonical(dataset);lineage["record_derived_dataset_manifest"]=hashlib.sha256(dataset_bytes).hexdigest();policy_bytes=canonical(policy)
 else:dataset_bytes=sources["record_derived_dataset_manifest"].read_bytes();policy_bytes=sources["envelope_policy_manifest"].read_bytes()
 sealed=SEALED_ARTIFACT in sources
 if sealed:validate_reservation_payload(json.loads(sources[SEALED_ARTIFACT].read_text()))
 identity={"name":name,"owner":owner,"purpose":purpose}
 project={"schema_version":SEALED_SCHEMA if sealed else SCHEMA,"project":identity,"action":"resolve-readiness-only","export":{"directory":"packages/readiness-v0_1","overwrite":False}}
 payloads={"resolved_recipe_plan":sources["resolved_recipe_plan"].read_bytes(),"record_derived_dataset_manifest":dataset_bytes,"envelope_policy_manifest":policy_bytes,"embodiment_manifest":sources["embodiment_manifest"].read_bytes()}
 if sealed:payloads[SEALED_ARTIFACT]=sources[SEALED_ARTIFACT].read_bytes()
 for key,payload in payloads.items():project[key]={"path":f"inputs/{key}.json","sha256":hashlib.sha256(payload).hexdigest()}
 validate_project(project)
 inputs=project_dir/"inputs";inputs.mkdir(parents=True)
 for key,payload in payloads.items():(inputs/f"{key}.json").write_bytes(payload)
 for source,relative in dependencies:
  target=inputs/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
 project_path=project_dir/"project.json";project_path.write_bytes(canonical(project))
 return{"project":str(project_path),"inputs_ingested":len(sources),"dataset_dependencies_ingested":len(dependencies),"records_semantically_preverified":preverified.get("records_verified",0),"manifests_rewritten":2 if portable else 0,"input_hashes":{k:project[k]["sha256"]for k in payloads},"status":"created_not_validated","training_started":False}
def readiness_identity(report):
 value=json.loads(json.dumps({k:v for k,v in report.items()if k!="readiness_id"}));value["status"]["resolved"]=False
 return hashlib.sha256(canonical(value)).hexdigest()[:16]
def validate_resolved_plan(plan):
 plan=mapping(plan,"resolved recipe plan")
 if plan.get("schema_version")!="worldmodel-resolved-recursive-training-plan/1.0":raise ContractValidationError("unsupported resolved recipe plan")
 if not isinstance(plan.get("run_id"),str)or not re.fullmatch(r"[0-9a-f]{16}",plan["run_id"]):raise ContractValidationError("resolved recipe run identity is invalid")
 status=mapping(plan.get("status"),"resolved recipe status")
 if status.get("resolved")is not True or status.get("validated")is not True or status.get("trained")is not False:raise ContractValidationError("recipe plan is not validated unresolved-training evidence")
 recipe=mapping(plan.get("recipe"),"resolved recipe")
 if recipe.get("id")!="recursive-physical-transition"or recipe.get("recipe_schema_version")!="worldmodel-recursive-training-recipe/1.0":raise ContractValidationError("resolved recipe family is incompatible")
 roles=mapping(plan.get("data_roles"),"resolved recipe data roles")
 required={"fit_observational_transitions","fit_on_policy_interventions","calibration_transitions"}
 if not required<=set(roles)or not all(isinstance(roles[k],int)and not isinstance(roles[k],bool)and roles[k]>0 for k in required):raise ContractValidationError("resolved recipe requires positive fit and calibration roles")
 future=roles.get("future_reserved_mechanisms",roles.get("future_reserved_frictions"))
 if not isinstance(future,list)or not future or roles.get("opened_transfer_transitions",0)!=0:raise ContractValidationError("resolved recipe leakage boundary is incomplete")
 for programs,transitions in (("fit_observational_programs","fit_observational_transitions"),("calibration_programs","calibration_transitions")):
  if programs in roles and(not isinstance(roles[programs],int)or roles[programs]<=0 or roles[transitions]%roles[programs]):raise ContractValidationError("resolved recipe program/transition counts disagree")
 return plan
def validate_policy(policy,dataset_hash,total,emb):
 policy=mapping(policy,"envelope policy")
 if policy.get("schema_version")!="worldmodel-envelope-policy-manifest/1.0"or policy.get("records_classified")!=total:raise ContractValidationError("policy does not cover resolved dataset")
 if policy.get("lineage",{}).get("record_derived_dataset_manifest",policy.get("lineage",{}).get("round152_manifest"))!=dataset_hash:raise ContractValidationError("policy is not bound to record-derived manifest")
 inv=mapping(policy.get("invariants"),"policy invariants");pp=mapping(policy.get("policy"),"policy")
 if any(inv.get(k)!=0 for k in("values_modified","values_clipped","labels_rewritten"))or pp.get("clipping_allowed")is not False or pp.get("relabeling_allowed")is not False:raise ContractValidationError("policy mutates physical evidence")
 if inv.get("original_roles_preserved")is not True or inv.get("runtime_authority_requires_deployment_supported_input")is not True or inv.get("out_of_envelope_runtime_disposition")!="abstain_and_safe_controller":raise ContractValidationError("policy authority invariants are incomplete")
 all_counts=mapping(mapping(policy.get("counts"),"policy counts").get("all"),"policy all counts")
 allowed={"deployment_supported","extreme_outcome_training_only","recovery_training_only","invalid_command","invalid_workspace"}
 if not set(all_counts)<=allowed or not all(isinstance(v,int)and not isinstance(v,bool)and v>=0 for v in all_counts.values())or sum(all_counts.values())!=total:raise ContractValidationError("policy category accounting is incomplete")
 if all_counts.get("invalid_command",0)or all_counts.get("invalid_workspace",0):raise ContractValidationError("invalid command or workspace records cannot enter readiness")
 action=emb["action_interface"];limits=emb["limits"]
 expected_bounds=(("command_speed_limit_m_s",action["maximum_speed_m_s"]),("deployment_object_speed_limit_m_s",limits["maximum_object_speed_m_s"]),("workspace_half_extent_m",limits["workspace_half_extent_m"]))
 if any(not math.isclose(float(pp.get(k,-1)),float(v),rel_tol=0,abs_tol=1e-12)for k,v in expected_bounds):raise ContractValidationError("policy and embodiment authority bounds differ")
 return policy,all_counts
def validate_embodiment_contract(emb):
 emb=mapping(emb,"embodiment manifest")
 if emb.get("schema_version")!="worldmodel-recursive-embodiment-manifest/1.0":raise ContractValidationError("unsupported embodiment manifest")
 for key in("embodiment","state_interface","action_interface","limits","adapter","hardware_status"):mapping(emb.get(key),f"embodiment {key}")
 action=emb["action_interface"];state=emb["state_interface"]
 expected={"control_mode":"cartesian_velocity","frame":"world","velocity_unit":"m/s","duration_unit":"s"}
 if any(action.get(k)!=v for k,v in expected.items())or not math.isclose(float(action.get("control_hz",0)),5.0,rel_tol=0,abs_tol=1e-12)or float(action.get("maximum_speed_m_s",0))<=0:raise ContractValidationError("embodiment action semantics are incompatible")
 required={"robot_position_m","object_position_m","object_velocity_m_s","contact_occurred","normal_impulse_n_s"}
 if state.get("frame")!="world"or state.get("position_unit")!="m"or state.get("velocity_unit")!="m/s"or not required<=set(state.get("required_fields",[])):raise ContractValidationError("embodiment state semantics are incompatible")
 if float(emb["limits"].get("workspace_half_extent_m",0))<=0 or float(emb["limits"].get("maximum_object_speed_m_s",0))<=0:raise ContractValidationError("embodiment limits must be positive")
 if emb["adapter"].get("contains_planning_logic")is not False or emb["adapter"].get("contains_world_dynamics")is not False or emb["hardware_status"].get("independent_safety_controller_required")is not True:raise ContractValidationError("adapter or safety ownership incompatible")
 return emb
def verify_dataset_dependencies(manifest_path,dataset):
 if dataset.get("schema_version")not in{"worldmodel-recursive-dataset-manifest/1.1","worldmodel-recursive-dataset-manifest/1.2","worldmodel-recursive-dataset-manifest/1.3","worldmodel-recursive-dataset-manifest/1.4","worldmodel-recursive-dataset-manifest/1.5"}:return{}
 root=manifest_path.parent.resolve();verified={}
 for item in dataset["artifacts"]:
  relative=Path(item["path"])
  if relative.is_absolute():raise ContractValidationError("portable dataset dependency must be relative")
  path=(root/relative).resolve()
  if path==root or root not in path.parents:raise ContractValidationError("portable dataset dependency escapes ingested project")
  if not path.is_file()or sha(path)!=item["sha256"]:raise ContractValidationError(f"ingested dataset dependency integrity failure: {item['role']}")
  verified[item["role"]]=item["sha256"]
 return verified
def validate_readiness(project_path:Path):
 project_path=project_path.resolve()
 try:p=validate_project(json.loads(project_path.read_text()))
 except(OSError,json.JSONDecodeError)as e:raise ContractValidationError("readiness project unreadable")from e
 paths={k:resolve_artifact(project_path,p[k])for k in ARTIFACTS};sealed=p["schema_version"]==SEALED_SCHEMA;reservation_path=resolve_artifact(project_path,p[SEALED_ARTIFACT])if sealed else None;plan=validate_resolved_plan(json.loads(paths["resolved_recipe_plan"].read_text()));dataset=validate_dataset(json.loads(paths["record_derived_dataset_manifest"].read_text()));dataset_dependencies=verify_dataset_dependencies(paths["record_derived_dataset_manifest"],dataset);emb=validate_embodiment_contract(json.loads(paths["embodiment_manifest"].read_text()))
 roles=dataset["roles"];expected=plan["data_roles"]
 if roles!={"fit_observational":expected["fit_observational_transitions"],"fit_on_policy":expected["fit_on_policy_interventions"],"calibration":expected["calibration_transitions"],"test":0}:raise ContractValidationError("dataset roles do not match recipe plan")
 policy,all_counts=validate_policy(json.loads(paths["envelope_policy_manifest"].read_text()),p["record_derived_dataset_manifest"]["sha256"],sum(roles.values()),emb)
 record_semantics=derive_portable_semantics(paths["record_derived_dataset_manifest"],dataset,policy)
 reservation=None
 if sealed:
  reservation=validate_reservation_payload(json.loads(reservation_path.read_text()));learning_hashes={item["role"]:item["sha256"]for item in dataset["artifacts"]}
  if dataset["roles"]["test"]!=0 or set(learning_hashes)!={"fit_observational","fit_on_policy","calibration"}or learning_hashes!=reservation["learning_artifact_hashes"]:raise ContractValidationError("sealed reservation does not match isolated learning artifacts")
 action=emb["action_interface"];limits=emb["limits"];mx=policy["maxima"]
 max_command=max(x["command_speed_m_s"]for x in mx.values());max_pre=max(x["pre_object_speed_m_s"]for x in mx.values());max_post=max(x["post_object_speed_m_s"]for x in mx.values())
 if max_command>action["maximum_speed_m_s"]or max_pre>limits["maximum_object_speed_m_s"]:raise ContractValidationError("command or input state exceeds runtime authority envelope")
 extreme=all_counts.get("extreme_outcome_training_only",0)
 if (extreme>0)!=(max_post>limits["maximum_object_speed_m_s"]):raise ContractValidationError("extreme-outcome accounting disagrees with observed maxima")
 lineage={k:sha(v)for k,v in paths.items()}
 if sealed:lineage[SEALED_ARTIFACT]=sha(reservation_path)
 if dataset_dependencies:lineage["dataset_artifacts"]=dataset_dependencies
 report={"schema_version":"worldmodel-integrated-readiness-report/1.0","project":p["project"],"lineage":lineage,"recipe_run_id":plan["run_id"],"learning_support":{"fit_records":roles["fit_observational"]+roles["fit_on_policy"],"calibration_records":roles["calibration"],"deployment_supported_records":all_counts.get("deployment_supported",0),"extreme_outcome_training_only_records":extreme,"retain_extreme_outcomes":True,"values_clipped":0,"labels_rewritten":0},"runtime_authority":{"maximum_command_speed_m_s":action["maximum_speed_m_s"],"maximum_input_object_speed_m_s":limits["maximum_object_speed_m_s"],"workspace_half_extent_m":limits["workspace_half_extent_m"],"observed_maximum_command_speed_m_s":max_command,"observed_maximum_pre_state_speed_m_s":max_pre,"observed_maximum_post_state_speed_m_s":max_post,"out_of_envelope_input":"abstain_and_safe_controller"},"status":{"validated":True,"resolved":False,"training_recipe_ready":True,"training_launch_enabled":False,"trained":False,"evaluated":False,"runtime_authority_configured":True,"simulation_eligible":False,"hardware_approved":False}}
 if record_semantics:report["record_semantics"]=record_semantics
 if sealed:
  report["sealed_evaluation"]={"reservation_id":reservation["reservation_id"],"test_artifact_sha256":reservation["test_artifact"]["sha256"],"test_records":reservation["test_artifact"]["records"],"test_bytes_in_readiness":False,"training_access_allowed":False}
  report["status"].update({"future_test_reserved":True,"future_test_sealed":True,"future_test_opened":False})
 report["readiness_id"]=readiness_identity(report);return report,p
def resolve_readiness(project_path:Path):
 report,p=validate_readiness(project_path);out=export_path(project_path.resolve(),p["export"]["directory"])
 if out.exists():raise ContractValidationError("export exists; overwrite disabled")
 report["status"]["resolved"]=True;report["readiness_id"]=readiness_identity(report);out.mkdir(parents=True);(out/"readiness_report.json").write_bytes(canonical(report));(out/"status.json").write_bytes(canonical(report["status"]));manifest={"schema_version":"worldmodel-integrated-readiness-manifest/1.0","files":{n:sha(out/n)for n in("readiness_report.json","status.json")}};(out/"artifact_manifest.json").write_bytes(canonical(manifest));return{"readiness_id":report["readiness_id"],"output":str(out),"status":report["status"]}
def inspect_readiness(directory:Path):
 directory=directory.resolve();manifest=json.loads((directory/"artifact_manifest.json").read_text())
 for n,h in manifest.get("files",{}).items():
  if sha(directory/n)!=h:raise ContractValidationError(f"readiness artifact integrity failure: {n}")
 report=json.loads((directory/"readiness_report.json").read_text());result={"readiness_id":report["readiness_id"],"status":report["status"],"learning_support":report["learning_support"],"runtime_authority":report["runtime_authority"],"artifacts_verified":len(manifest["files"])}
 if "record_semantics"in report:result["record_semantics"]=report["record_semantics"]
 if "sealed_evaluation"in report:result["sealed_evaluation"]=report["sealed_evaluation"]
 return result
__all__=["create_readiness_project","inspect_readiness","resolve_readiness","validate_embodiment_contract","validate_policy","validate_project","validate_readiness","validate_resolved_plan","verify_dataset_dependencies"]
