"""Round 18 Gauntlet for declarative external tabular dataset onboarding."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import traceback
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any,Callable

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))

from src import ContractValidationError,convert_tabular_dataset,load_dataset,run_training_project
from src.learning import _action_vector,_position

CONFIG=json.loads((ROOT/"configs"/"round18_external_onboarding.json").read_text());SOURCE_DATA=ROOT/"data"/"round-11-cross-embodiment-v0_2";EVIDENCE=ROOT/"data"/"round-18-external-dataset-onboarding.json";CANONICAL=load_dataset(SOURCE_DATA)
SEMANTICS=("episode_id","split","step_index","task_family","timestamp","robot_x","robot_y","object_x","object_y","next_timestamp","next_robot_x","next_robot_y","next_object_x","next_object_y","goal_x","goal_y","velocity_x","velocity_y","duration","embodiment_id","actuator_gain","payload_ratio","contact_efficiency","reward","terminal","status")


@dataclass
class CaseResult:name:str;passed:bool;evidence:dict[str,Any];error:str|None=None
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()


def write_fixture(directory:Path)->dict[str,Any]:
    directory.mkdir(parents=True);fields={name:f"vendor_{index:02d}" for index,name in enumerate(SEMANTICS)};split_by={episode:split for split,ids in CANONICAL.manifest.split_episode_ids.items() for episode in ids};rows=[]
    for split in ("train","validation","test"):
        for trajectory in CANONICAL.trajectories(split):
            for step in trajectory.steps:
                velocity,duration=_action_vector(step.action);robot=_position(step.prior_state,"robot");next_robot=_position(step.next_state,"robot");obj=_position(step.prior_state,"object") if trajectory.task_family=="push" else None;next_obj=_position(step.next_state,"object") if trajectory.task_family=="push" else None;goal=step.goal["target_position"].si_value();metadata=step.embodiment.metadata
                scaled=lambda value,factor:Decimal.from_float(float(value))*Decimal(factor)
                values={"episode_id":trajectory.episode_id,"split":split_by[trajectory.episode_id],"step_index":step.step_index,"task_family":"R" if trajectory.task_family=="reach" else "P","timestamp":scaled(step.prior_state.timestamp,1000),"robot_x":scaled(robot[0],100),"robot_y":scaled(robot[1],100),"object_x":"" if obj is None else scaled(obj[0],100),"object_y":"" if obj is None else scaled(obj[1],100),"next_timestamp":scaled(step.next_state.timestamp,1000),"next_robot_x":scaled(next_robot[0],100),"next_robot_y":scaled(next_robot[1],100),"next_object_x":"" if next_obj is None else scaled(next_obj[0],100),"next_object_y":"" if next_obj is None else scaled(next_obj[1],100),"goal_x":scaled(goal[0],100),"goal_y":scaled(goal[1],100),"velocity_x":scaled(velocity[0],100),"velocity_y":scaled(velocity[1],100),"duration":scaled(duration,1000),"embodiment_id":step.embodiment.embodiment_id,"actuator_gain":metadata["actuator_gain"],"payload_ratio":metadata["payload_ratio"],"contact_efficiency":step.execution_metadata.get("contact_efficiency") or 1.,"reward":step.reward,"terminal":str(step.terminal).lower(),"status":{"incomplete":"I","complete":"C","failed":"F"}[step.outcome.task_status.value]};rows.append({fields[key]:value for key,value in values.items()})
    csv_path=directory/"trajectories.csv"
    with csv_path.open("w",newline="",encoding="utf-8") as handle:writer=csv.DictWriter(handle,fieldnames=list(fields.values()));writer.writeheader();writer.writerows(rows)
    mapping={"schema_version":"worldmodel-tabular-trajectory-mapping/1.0","source_file":"trajectories.csv","format":"csv","frame":"world","units":{"length":"cm","velocity":"cm/s","time":"ms"},"fields":fields,"task_values":{"R":"reach","P":"push"},"status_values":{"I":"incomplete","C":"complete","F":"failed"}};mapping_path=directory/"mapping.json";mapping_path.write_text(json.dumps(mapping,sort_keys=True,separators=(",",":")),encoding="utf-8");provenance={"schema_version":"worldmodel-dataset-provenance/1.0","dataset_id":"round18-external-style-fixture","dataset_version":"1.0.0","producer":"round18-format-test-exporter","license":"CC-BY-4.0","source_sha256":sha(csv_path),"mapping_sha256":sha(mapping_path)};(directory/"provenance.json").write_text(json.dumps(provenance,sort_keys=True,separators=(",",":")),encoding="utf-8");return {"rows":len(rows),"fields":fields,"source_sha256":provenance["source_sha256"],"mapping_sha256":provenance["mapping_sha256"]}


def refresh(directory:Path,*,source:bool=True,mapping:bool=True)->None:
    path=directory/"provenance.json";payload=json.loads(path.read_text())
    if source:payload["source_sha256"]=sha(directory/"trajectories.csv")
    if mapping:payload["mapping_sha256"]=sha(directory/"mapping.json")
    path.write_text(json.dumps(payload,sort_keys=True,separators=(",",":")))


def semantic_comparison(converted:Any)->dict[str,Any]:
    source={t.episode_id:t for split in ("train","validation","test") for t in CANONICAL.trajectories(split)};target={t.episode_id:t for split in ("train","validation","test") for t in converted.trajectories(split)};position_errors=[];velocity_errors=[];meaning_matches=0;steps=0
    assert set(source)==set(target)
    for episode_id,left in source.items():
        right=target[episode_id];assert left.task_family==right.task_family and len(left.steps)==len(right.steps)
        for a,b in zip(left.steps,right.steps,strict=True):
            steps+=1;velocity_errors.append(math.dist(_action_vector(a.action)[0],_action_vector(b.action)[0]));entities=("robot","object") if left.task_family=="push" else ("robot",)
            for entity in entities:position_errors.extend((math.dist(_position(a.prior_state,entity),_position(b.prior_state,entity)),math.dist(_position(a.next_state,entity),_position(b.next_state,entity))))
            meaning_matches+=a.step_index==b.step_index and a.embodiment.embodiment_id==b.embodiment.embodiment_id and a.outcome.task_status==b.outcome.task_status and a.terminal==b.terminal and math.dist(a.goal["target_position"].si_value(),b.goal["target_position"].si_value())<=CONFIG["acceptance"]["semantic_position_tolerance_m"]
    return {"episodes":len(source),"transitions":steps,"maximum_position_error_m":max(position_errors),"maximum_velocity_error_m_s":max(velocity_errors),"semantic_match_rate":meaning_matches/steps}


_workspace:tempfile.TemporaryDirectory[str]|None=None;_root:Path|None=None;_fixture:Path|None=None;_converted:Path|None=None;_report:dict[str,Any]|None=None
def setup()->tuple[Path,Path,dict[str,Any]]:
    global _workspace,_root,_fixture,_converted,_report
    if _workspace is None:
        _workspace=tempfile.TemporaryDirectory(prefix="round18-",dir=ROOT);_root=Path(_workspace.name);_fixture=_root/"external";_converted=_root/"canonical";write_fixture(_fixture);_report=convert_tabular_dataset(_fixture,_converted)
    assert _fixture and _converted and _report
    return _fixture,_converted,_report


def check_conversion()->dict[str,Any]:
    fixture,converted,report=setup();comparison=semantic_comparison(load_dataset(converted));assert report["episodes"]==108 and comparison["maximum_position_error_m"]<=CONFIG["acceptance"]["semantic_position_tolerance_m"] and comparison["maximum_velocity_error_m_s"]<=CONFIG["acceptance"]["semantic_velocity_tolerance_m_s"] and comparison["semantic_match_rate"]==1
    return {"fixture_source_sha256":sha(fixture/"trajectories.csv"),"report":report,"comparison":comparison,"source_is_independently_collected":False}


def check_determinism_relocation_cli()->dict[str,Any]:
    fixture,converted,_=setup();assert _root;relocated=_root/"relocated";shutil.copytree(fixture,relocated);second=_root/"canonical-second";convert_tabular_dataset(relocated,second);assert (converted/"records.json").read_bytes()==(second/"records.json").read_bytes() and (converted/"manifest.json").read_bytes()==(second/"manifest.json").read_bytes();cli_out=_root/"canonical-cli";run=subprocess.run([sys.executable,str(ROOT/"convert_dataset.py"),str(relocated),str(cli_out)],capture_output=True,text=True);assert run.returncode==0 and (cli_out/"records.json").read_bytes()==(converted/"records.json").read_bytes()
    return {"records_byte_identical":True,"manifest_byte_identical":True,"relocation_invariant":True,"cli_exit_code":run.returncode,"cli_requires_source_changes":False}


def check_training_integration()->dict[str,Any]:
    _,converted,_=setup();assert _root;config=json.loads((ROOT/"configs"/"round12_self_service.json").read_text());config["project"]={"name":"round18-converted-training","purpose":"Train through converted external-style data","owner":"round18 harness"};config["dataset"]["directory"]="canonical";config["export"]["directory"]="converted-package";path=_root/"training.json";path.write_text(json.dumps(config));result=run_training_project(path);reference=json.loads((ROOT/"packages"/"round-12-transfer-v0_2"/"evidence"/"evaluation_report.json").read_text())["metrics"];differences={key:abs(result.metrics[key]-reference[key]) for key in ("conditioned_ratio","source_validation_interval_radius_m","target_interval_coverage","maximum_observed_action_speed_m_s")};differences["model_rmse_m"]=abs(result.metrics["model"]["rmse_m"]-reference["model"]["rmse_m"]);differences["baseline_rmse_m"]=abs(result.metrics["unconditioned_baseline"]["rmse_m"]-reference["unconditioned_baseline"]["rmse_m"]);assert result.acceptance_passed and max(differences.values())<=CONFIG["acceptance"]["training_metric_tolerance"]
    return {"training_completed":result.training_completed,"evaluation_completed":result.evaluation_completed,"acceptance_passed":result.acceptance_passed,"simulation_eligible":result.simulation_eligible,"hardware_eligible":result.restricted_hardware_eligible,"metric_absolute_differences":differences,"maximum_metric_difference":max(differences.values()),"package_manifest_exists":(result.package_directory/"artifact_manifest.json").is_file()}


def read_csv(path:Path)->tuple[list[str],list[dict[str,str]]]:
    with path.open(newline="",encoding="utf-8") as handle:reader=csv.DictReader(handle);return list(reader.fieldnames or ()),list(reader)
def write_csv(path:Path,fields:list[str],rows:list[dict[str,str]])->None:
    target=path/"trajectories.csv" if path.is_dir() else path
    with target.open("w",newline="",encoding="utf-8") as handle:writer=csv.DictWriter(handle,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def check_refusals()->dict[str,Any]:
    fixture,_,_=setup();assert _root;rejected=[]
    for name in CONFIG["acceptance"]["required_refusals"]:
        case=_root/f"bad-{name}";shutil.copytree(fixture,case);mapping=json.loads((case/"mapping.json").read_text());fields,rows=read_csv(case/"trajectories.csv")
        if name=="unknown_unit":mapping["units"]["length"]="inch";(case/"mapping.json").write_text(json.dumps(mapping,sort_keys=True,separators=(",",":")));refresh(case)
        elif name=="missing_required_column":missing=mapping["fields"]["robot_x"];fields.remove(missing);rows=[{k:v for k,v in row.items() if k!=missing} for row in rows];write_csv(case,fields,rows);refresh(case)
        elif name=="nonfinite_value":rows[0][mapping["fields"]["robot_x"]]="nan";write_csv(case,fields,rows);refresh(case)
        elif name=="duplicate_step":rows.append(dict(rows[0]));write_csv(case,fields,rows);refresh(case)
        elif name=="broken_state_continuity":rows[1][mapping["fields"]["robot_x"]]=str(float(rows[1][mapping["fields"]["robot_x"]])+1.);write_csv(case,fields,rows);refresh(case)
        elif name=="split_leakage":rows[1][mapping["fields"]["split"]]="test" if rows[0][mapping["fields"]["split"]]!="test" else "train";write_csv(case,fields,rows);refresh(case)
        elif name=="missing_license":provenance=json.loads((case/"provenance.json").read_text());provenance["license"]="";(case/"provenance.json").write_text(json.dumps(provenance,sort_keys=True,separators=(",",":")))
        elif name=="source_checksum_mismatch":provenance=json.loads((case/"provenance.json").read_text());provenance["source_sha256"]="0"*64;(case/"provenance.json").write_text(json.dumps(provenance,sort_keys=True,separators=(",",":")))
        elif name=="mapping_checksum_mismatch":provenance=json.loads((case/"provenance.json").read_text());provenance["mapping_sha256"]="0"*64;(case/"provenance.json").write_text(json.dumps(provenance,sort_keys=True,separators=(",",":")))
        elif name=="unknown_mapping_field":mapping["unexpected_semantics"]="guess";(case/"mapping.json").write_text(json.dumps(mapping,sort_keys=True,separators=(",",":")));refresh(case)
        try:convert_tabular_dataset(case,_root/f"out-{name}")
        except (ContractValidationError,FileNotFoundError):rejected.append(name)
    assert rejected==CONFIG["acceptance"]["required_refusals"];return {"rejected":rejected,"rejection_count":len(rejected),"training_started_for_invalid_inputs":False}


CASES:tuple[tuple[str,Callable[[],dict[str,Any]]],...]=(("conversion_semantics",check_conversion),("determinism_relocation_cli",check_determinism_relocation_cli),("training_integration",check_training_integration),("fail_closed",check_refusals))


def main()->int:
    results=[]
    try:
        for name,case in CASES:
            try:results.append(CaseResult(name,True,case()))
            except Exception as error:results.append(CaseResult(name,False,{},f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    finally:
        if _workspace is not None:_workspace.cleanup()
    payload={"round":18,"experiment_id":CONFIG["experiment_id"],"passed":sum(x.passed for x in results),"total":len(results),"project_complete":False,"claim":"declarative conversion and training integration for one external-style tabular schema","not_claimed":["independently collected data","arbitrary dataset support","automatic semantic discovery","independent-user usability","real sensor validity"],"cases":[x.__dict__ for x in results]};EVIDENCE.write_text(json.dumps(payload,indent=2)+"\n");print(json.dumps(payload,indent=2));return 0 if all(x.passed for x in results) else 1


if __name__=="__main__":raise SystemExit(main())
