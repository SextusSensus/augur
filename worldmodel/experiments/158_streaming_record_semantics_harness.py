"""Round 158: bounded-memory record-semantic re-derivation Gauntlet."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from materialize_round156_independent_canonical_fixture import canonical
from materialize_round158_semantic_transition_fixture import DEFAULT_OUTPUT, ROLES, materialize

ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"readiness.py";EVIDENCE=ROOT/"data"/"round-158-streaming-record-semantics.json"


@dataclass
class Case:name:str;passed:bool;evidence:dict


def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path:Path)->dict:return json.loads(path.read_text())
def run(*args:object,cwd:Path,expected:int=0)->dict:
 result=subprocess.run([sys.executable,str(CLI),*(str(value)for value in args)],cwd=cwd,text=True,capture_output=True,timeout=30)
 assert result.returncode==expected,result.stdout+result.stderr
 return json.loads(result.stdout if expected==0 else result.stderr)
def create_args(project:Path,inputs:dict[str,Path])->list[object]:
 args:list[object]=["create","--project-dir",project,"--name","semantic-portable","--owner","semantic fixture operator","--purpose","Re-derive canonical transition semantics without training"]
 for key,path in inputs.items():args.extend(("--"+key.replace("_","-"),path))
 return args
def rebind(inputs:dict[str,Path])->None:
 dataset_path=inputs["record_derived_dataset_manifest"];dataset=load(dataset_path)
 for artifact in dataset["artifacts"]:artifact["sha256"]=sha(dataset_path.parent/artifact["path"])
 dataset_path.write_bytes(canonical(dataset));policy_path=inputs["envelope_policy_manifest"];policy=load(policy_path);policy["lineage"]["record_derived_dataset_manifest"]=sha(dataset_path);policy_path.write_bytes(canonical(policy))
def refuse_source(temporary:Path,index:str,mutator,kind:str)->str:
 source=temporary/f"refusal-source-{index}";inputs=materialize(source);mutator(inputs);rebind(inputs)if kind=="record"else None
 if kind=="dataset":
  policy_path=inputs["envelope_policy_manifest"];policy=load(policy_path);policy["lineage"]["record_derived_dataset_manifest"]=sha(inputs["record_derived_dataset_manifest"]);policy_path.write_bytes(canonical(policy))
 project=temporary/f"refusal-project-{index}";error=run(*create_args(project,inputs),cwd=temporary,expected=2);assert not project.exists()and error["ok"]is False;return error["error"]
def mutate_json(path:Path,mutation,index:int=0)->None:
 rows=[json.loads(line)for line in path.read_text().splitlines()];mutation(rows,index);path.write_bytes(b"".join(canonical(row)for row in rows))


def main()->int:
 cases=[];materialize()
 with tempfile.TemporaryDirectory(prefix="worldmodel-round158-")as raw:
  temporary=Path(raw).resolve();source=temporary/"source";inputs=materialize(source);dataset=load(inputs["record_derived_dataset_manifest"])
  assert dataset["schema_version"]=="worldmodel-recursive-dataset-manifest/1.2"and dataset["record_schema"]=="worldmodel-canonical-physical-transition/1.0"
  rows=[json.loads(line)for role in ROLES for line in(source/f"{role}.jsonl").read_text().splitlines()]
  assert len(rows)==378 and all(set(dataset["required_fields"])<set(row)for row in rows)and all("pre_object_velocity_m_s"in row and"post_object_velocity_m_s"in row for row in rows)
  cases.append(Case("explicit_transition_contract",True,{"records":378,"physical_fields":len(dataset["required_fields"]),"pre_action_post_explicit":True,"record_schema":dataset["record_schema"]}))

  project=temporary/"project";created=run(*create_args(project,inputs),cwd=temporary);assert created["records_semantically_preverified"]==378 and created["dataset_dependencies_ingested"]==3
  validated=run("validate","--project",project/"project.json",cwd=temporary);resolved=run("resolve","--project",project/"project.json",cwd=temporary);inspected=run("inspect","--package",project/"packages"/"readiness-v0_1",cwd=temporary)
  assert validated["readiness_id"]==resolved["readiness_id"]==inspected["readiness_id"]and validated["record_semantics"]==inspected["record_semantics"]
  semantics=inspected["record_semantics"];assert semantics["records_verified"]==378 and semantics["programs"]==42 and semantics["distinct_actions"]==7 and semantics["mechanism_settings"]==2 and semantics["branch_depths"]==list(range(1,10))
  cases.append(Case("double_streamed_lifecycle",True,{"readiness_id":inspected["readiness_id"],"source_records_preverified":378,"ingested_records_reverified":378,"programs":42,"actions":7,"mechanisms":2,"depths":9}))

  total_bytes=sum((project/"inputs"/"dataset_artifacts"/f"{role}.jsonl").stat().st_size for role in ROLES)
  assert semantics["bytes_streamed"]==total_bytes and semantics["maximum_line_bytes"]<4096 and semantics["maximum_line_bytes"]<total_bytes/100
  cases.append(Case("bounded_memory_streaming",True,{"bytes_streamed":total_bytes,"maximum_line_bytes":semantics["maximum_line_bytes"],"maximum_line_fraction":semantics["maximum_line_bytes"]/total_bytes,"full_corpus_loaded":False}))

  declaration_mutations=[
   ("role_count",lambda d:d["roles"].__setitem__("calibration",125)),("programs",lambda d:d["coverage"].__setitem__("programs",125)),("actions",lambda d:d["coverage"].__setitem__("distinct_actions",6)),("mechanisms",lambda d:d["coverage"].__setitem__("mechanism_settings",3)),("depths",lambda d:d["coverage"].__setitem__("branch_depths",list(range(1,9)))),("contacts",lambda d:d["coverage"].__setitem__("contact_records",107)),("position_max",lambda d:d["coverage"].__setitem__("maximum_abs_position_m",0.1)),("speed_max",lambda d:d["coverage"].__setitem__("maximum_object_speed_m_s",0.1)),
  ];refused=[]
  for index,(name,mutation)in enumerate(declaration_mutations):
   def change(inputs,mutation=mutation):path=inputs["record_derived_dataset_manifest"];doc=load(path);mutation(doc);path.write_bytes(canonical(doc))
   refuse_source(temporary,f"declaration-{index}",change,"dataset");refused.append(name)
  cases.append(Case("dataset_declaration_refusals",True,{"mutations_rejected":len(refused),"declarations":refused,"projects_created":0}))

  policy_mutations=[("class_counts",lambda d:(d["counts"]["all"].__setitem__("deployment_supported",377),d["counts"]["all"].__setitem__("extreme_outcome_training_only",1))),("role_counts",lambda d:d["counts"]["calibration"].__setitem__("deployment_supported",125)),("post_speed_max",lambda d:d["maxima"]["fit_on_policy"].__setitem__("post_object_speed_m_s",0.1)),("classified_total",lambda d:d.__setitem__("records_classified",377))];policy_refused=[]
  for index,(name,mutation)in enumerate(policy_mutations):
   def change(inputs,mutation=mutation):path=inputs["envelope_policy_manifest"];doc=load(path);mutation(doc);path.write_bytes(canonical(doc))
   refuse_source(temporary,f"policy-{index}",change,"policy");policy_refused.append(name)
  cases.append(Case("policy_declaration_refusals",True,{"mutations_rejected":len(policy_refused),"declarations":policy_refused,"projects_created":0}))

  record_mutations=[
   ("role",lambda rows,i:rows[i].__setitem__("role","calibration")),("duplicate_id",lambda rows,i:rows[1].__setitem__("record_id",rows[0]["record_id"])),("missing_field",lambda rows,i:rows[i].pop("post_object_velocity_m_s")),("duration",lambda rows,i:rows[i].__setitem__("duration_s",0.1)),("noncontact_impulse",lambda rows,i:rows[i].__setitem__("normal_impulse_n_s",0.2)),("vector_dimension",lambda rows,i:rows[i].__setitem__("action_vector_m_s",[0.0])),("negative_impulse",lambda rows,i:rows[i].__setitem__("normal_impulse_n_s",-0.1)),("branch_depth",lambda rows,i:rows[i].__setitem__("branch_depth",0)),("nonfinite_mechanism",lambda rows,i:rows[i]["mechanism_fingerprint"].__setitem__("linear_damping",float("nan"))),
  ];record_refused=[]
  for index,(name,mutation)in enumerate(record_mutations):
   def change(inputs,mutation=mutation):mutate_json(inputs["record_derived_dataset_manifest"].parent/"fit_observational.jsonl",mutation)
   refuse_source(temporary,f"record-{index}",change,"record");record_refused.append(name)
  cases.append(Case("record_semantic_refusals",True,{"mutations_rejected":len(record_refused),"record_failures":record_refused,"projects_created":0}))

  envelope_mutations=[("invalid_command",lambda rows,i:rows[i].__setitem__("action_vector_m_s",[0.9,0.0])),("recovery_input",lambda rows,i:rows[i].__setitem__("pre_object_velocity_m_s",[1.1,0.0])),("extreme_outcome",lambda rows,i:rows[i].__setitem__("post_object_velocity_m_s",[1.1,0.0])),("invalid_workspace",lambda rows,i:rows[i].__setitem__("post_object_position_m",[2.1,0.0]))];envelope_refused=[]
  for index,(name,mutation)in enumerate(envelope_mutations):
   def change(inputs,mutation=mutation):mutate_json(inputs["record_derived_dataset_manifest"].parent/"fit_observational.jsonl",mutation)
   refuse_source(temporary,f"envelope-{index}",change,"record");envelope_refused.append(name)
  cases.append(Case("record_derived_envelope_refusals",True,{"mutations_rejected":len(envelope_refused),"physical_cases":envelope_refused,"projects_created":0}))

  clean_status=inspected["status"];assert clean_status["training_recipe_ready"]and not any(clean_status[key]for key in("training_launch_enabled","trained","evaluated","simulation_eligible","hardware_approved"))
  reference=run("validate","--project",ROOT/"configs"/"round154_integrated_training_readiness.json",cwd=temporary);assert reference["readiness_id"]=="7469c401e22dd29e"
  cases.append(Case("authority_and_reference_boundary",True,{"training_calls":0,"training_command_present":False,"trained":False,"hardware_approved":False,"round154_identity_unchanged":True}))

 passed=sum(case.passed for case in cases);payload={"schema_version":"worldmodel-round158-evidence/1.0","round":158,"title":"Streaming canonical record semantics and envelope re-derivation","passed":passed==len(cases),"gates_passed":passed,"gates_total":len(cases),"training_calls":0,"project_complete":False,"accepted_claim":"portable explicit transitions are bounded-memory streamed and declarations are independently re-derived before and after ingestion"if passed==len(cases)else"no record-derived semantic readiness authority","cases":[asdict(case)for case in cases],"limits":["small analytical planar transition fixture, not independently collected robot data","program identities and branch depths are audited but temporal continuity is not yet re-derived","no large-corpus throughput benchmark","no training, predictive evaluation, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1


if __name__=="__main__":raise SystemExit(main())
