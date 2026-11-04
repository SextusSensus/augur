"""Frozen four-role lifecycle with a single-use blind final test."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError
FIELDS={"schema","lifecycle_id","lineage","roles","disjointness","state_machine","authority"}
ROLES={"train":"weight-updates-only","validation":"checkpoint-selection-only","calibration":"uncertainty-calibration-only-after-selection","test":"single-use-blind-final-evaluation-only"}
DISJOINTNESS={"keys":["causal_group_id","episode_id","environment_id","session_id","source_id"],"all_role_pairs_required":True,"whole_causal_groups_required":True,"test_targets_hidden_until_commitment":True}
EVENTS=["start_training","finish_training","select_checkpoint","freeze_selected_checkpoint","fit_calibration","commit_blind_test_predictions","open_test_targets","consume_test_once"]
STATES=["initialized","training","training_finished","checkpoint_selected","checkpoint_frozen","calibrated","predictions_committed","targets_opened","test_consumed"]
MACHINE={"initial_state":"initialized","ordered_events":EVENTS,"terminal_state":"test_consumed","post_test_updates_forbidden":True,"test_reuse_forbidden":True}
AUTHORITY={"protocol_compile_only":True,"external_data_required":True,"test_targets_present":False,"training_execution_permitted":False,"optimizer_steps_permitted":False,"checkpoint_writes_permitted":False,"external_evaluation_performed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
def reject(c:bool,m:str)->None:
    if c:raise ContractValidationError(m)
def load(path:Path)->dict[str,Any]:
    try:v=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("evaluation lifecycle input is unreadable") from exc
    reject(not isinstance(v,dict),"evaluation lifecycle root differs");return v
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_lifecycle(raw:Mapping[str,Any],engine:Mapping[str,Any],checkpoint:Mapping[str,Any])->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS or raw.get("schema")!="worldmodel.platform-owned-evaluation-lifecycle.v1" or raw.get("lifecycle_id")!="external-four-role-single-use-test-v1","evaluation lifecycle fields differ");reject(raw.get("lineage")!={"engine_report_id":engine.get("engine_report_id"),"initial_checkpoint_id":checkpoint.get("checkpoint_id")},"evaluation lifecycle lineage differs");reject(raw.get("roles")!=ROLES or raw.get("disjointness")!=DISJOINTNESS or raw.get("state_machine")!=MACHINE or raw.get("authority")!=AUTHORITY,"evaluation lifecycle contract differs");reject(engine.get("actual_training_executed") is not False or checkpoint.get("authority",{}).get("training_executed") is not False,"evaluation lifecycle upstream state differs");return dict(raw)
def initial_state(lifecycle_id:str)->dict[str,Any]:return {"schema":"worldmodel.evaluation-lifecycle-state.v1","lifecycle_id":lifecycle_id,"state":"initialized","next_event_index":0,"event_receipts":[],"selected_checkpoint_frozen":False,"test_prediction_commitment":None,"test_targets_opened":False,"test_consumed":False,"training_executed":False,"external_evaluation_performed":False}
def advance(state:Mapping[str,Any],event:str,payload_receipt:str)->dict[str,Any]:
    reject(not isinstance(state,Mapping) or state.get("schema")!="worldmodel.evaluation-lifecycle-state.v1","evaluation state differs");index=state.get("next_event_index");reject(isinstance(index,bool) or not isinstance(index,int) or index<0 or index>=len(EVENTS),"evaluation lifecycle is terminal or invalid");reject(event!=EVENTS[index],"evaluation lifecycle order differs");reject(not isinstance(payload_receipt,str) or len(payload_receipt)!=64 or any(c not in "0123456789abcdef" for c in payload_receipt),"evaluation event receipt differs");updated=dict(state);receipts=list(state.get("event_receipts",[]));receipt=hashlib.sha256(canonical({"previous":receipts[-1] if receipts else "0"*64,"event":event,"payload_receipt":payload_receipt,"index":index})).hexdigest();receipts.append(receipt);updated.update({"state":STATES[index+1],"next_event_index":index+1,"event_receipts":receipts});
    if event=="freeze_selected_checkpoint":updated["selected_checkpoint_frozen"]=True
    if event=="commit_blind_test_predictions":updated["test_prediction_commitment"]=payload_receipt
    if event=="open_test_targets":reject(not updated.get("test_prediction_commitment"),"test targets opened before commitment");updated["test_targets_opened"]=True
    if event=="consume_test_once":reject(not updated.get("test_targets_opened") or updated.get("test_consumed"),"test consumption differs");updated["test_consumed"]=True
    return updated
def compile_lifecycle(raw:Mapping[str,Any],engine:Mapping[str,Any],checkpoint:Mapping[str,Any])->dict[str,Any]:
    lifecycle=validate_lifecycle(raw,engine,checkpoint);compiled={**lifecycle,"schema":"worldmodel.compiled-platform-owned-evaluation-lifecycle.v1","initial_runtime_state":initial_state(lifecycle["lifecycle_id"]),"role_pair_count":6,"required_disjointness_key_count":5,"event_count":8,"test_open_count":0,"test_consume_count":0,"external_evaluation_performed":False,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};compiled["compiled_lifecycle_id"]=hashlib.sha256(canonical(compiled)).hexdigest();return compiled
def build_lifecycle(source:Path,engine_path:Path,checkpoint_path:Path,output:Path)->dict[str,Any]:
    compiled=compile_lifecycle(load(source),load(engine_path),load(checkpoint_path));output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"evaluation_lifecycle.json";artifact.write_bytes(canonical(compiled));manifest={"schema":"worldmodel.platform-owned-evaluation-lifecycle-package.v1","compiled_lifecycle_id":compiled["compiled_lifecycle_id"],"files":{"evaluation_lifecycle.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_lifecycle(output,source,engine_path,checkpoint_path)
def inspect_lifecycle(package:Path,source:Path,engine_path:Path,checkpoint_path:Path)->dict[str,Any]:
    manifest,lifecycle=load(package/"artifact_manifest.json"),load(package/"evaluation_lifecycle.json");reject(manifest.get("schema")!="worldmodel.platform-owned-evaluation-lifecycle-package.v1" or set(manifest.get("files",{}))!={"evaluation_lifecycle.json"} or manifest["files"]["evaluation_lifecycle.json"]!=sha(package/"evaluation_lifecycle.json"),"evaluation lifecycle package differs");expected=compile_lifecycle(load(source),load(engine_path),load(checkpoint_path));reject(lifecycle!=expected or manifest.get("compiled_lifecycle_id")!=expected["compiled_lifecycle_id"],"evaluation lifecycle identity differs");return {"package":manifest,"lifecycle":lifecycle}
__all__=["EVENTS","advance","build_lifecycle","compile_lifecycle","initial_state","inspect_lifecycle","validate_lifecycle"]
