"""Post-selection calibration and single-use blind-test evaluation lifecycle."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

EVENTS=["selected_checkpoint_frozen","calibration_evaluated","calibration_frozen","blind_predictions_committed","test_targets_opened_once","test_metrics_finalized"]

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("postfreeze evaluation input is unreadable") from exc
    reject(not isinstance(value,dict),"postfreeze evaluation input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def finite(value:Any)->bool:return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(float(value))
def vec(value:Any,width:int,label:str)->list[float]:
    reject(not isinstance(value,list) or len(value)!=width or any(not finite(item) for item in value),label+" differs");return [float(item) for item in value]

def compile_evaluation(request:Mapping[str,Any],selection:Mapping[str,Any],intake:Mapping[str,Any],authorization:Mapping[str,Any])->dict[str,Any]:
    reject(selection.get("schema")!="worldmodel.platform-owned-validation-selection.v1" or intake.get("schema")!="worldmodel.platform-owned-external-dataset-intake.v1" or authorization.get("schema")!="worldmodel.platform-owned-training-execution-authorization.v1" or authorization.get("status")!="authorized_for_bounded_external_execution" or authorization.get("blind_test_authorized") is not True,"postfreeze evaluation upstream state differs")
    fields={"schema","authorization_id","intake_id","selection_id","selected_checkpoint_id","lifecycle","calibration","test_predictions","test_openings","authority"};reject(not isinstance(request,Mapping) or set(request)!=fields or request.get("schema")!="worldmodel.platform-owned-postfreeze-evaluation-request.v1","postfreeze evaluation fields differ");reject(request.get("authorization_id")!=authorization.get("authorization_id") or request.get("intake_id")!=intake.get("intake_id") or request.get("selection_id")!=selection.get("selection_id") or request.get("selected_checkpoint_id")!=selection.get("selected_checkpoint_id"),"postfreeze evaluation lineage differs");reject(request.get("lifecycle")!=EVENTS,"postfreeze evaluation lifecycle differs");reject(request.get("authority")!={"contract_probe_only":True,"authentic_external_evaluation_claimed":False,"model_updates_permitted":False,"checkpoint_mutations_permitted":False,"test_reuse_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False},"postfreeze evaluation authority differs")
    calibration_groups={g["causal_group_id"]:g for g in intake["public_groups"] if g["lifecycle_role"]=="calibration"};test_groups={g["causal_group_id"]:g for g in intake["public_groups"] if g["lifecycle_role"]=="test"};reject(not calibration_groups or not test_groups,"postfreeze evaluation role coverage differs")
    expected_cal={(gid,b["branch_id"],h) for gid,g in calibration_groups.items() for b in g["branches"] for h in (1,4,8)};seen_cal=set();ratios=[]
    for row in request.get("calibration",[]):
        reject(not isinstance(row,Mapping) or set(row)!={"causal_group_id","branch_id","horizon","absolute_error","raw_radius"},"calibration row fields differ");key=(row["causal_group_id"],row["branch_id"],row["horizon"]);reject(key not in expected_cal or key in seen_cal or not finite(row["absolute_error"]) or not finite(row["raw_radius"]) or row["absolute_error"]<0 or row["raw_radius"]<=0,"calibration row differs");seen_cal.add(key);ratios.append(float(row["absolute_error"])/float(row["raw_radius"]))
    reject(seen_cal!=expected_cal,"calibration coverage differs");factor=max(1.0,max(ratios));expected_test={(gid,b["branch_id"]) for gid,g in test_groups.items() for b in g["branches"]};predictions={};openings={}
    for row in request.get("test_predictions",[]):
        reject(not isinstance(row,Mapping) or set(row)!={"causal_group_id","branch_id","predicted_state","predicted_event_probability","raw_radius","prediction_commitment"},"blind prediction fields differ");key=(row["causal_group_id"],row["branch_id"]);reject(key not in expected_test or key in predictions,"blind prediction identity differs");states=[vec(value,4,"blind predicted state") for value in row["predicted_state"]];events=[vec(value,2,"blind predicted event") for value in row["predicted_event_probability"]];radii=vec(row["raw_radius"],3,"blind predicted radius");reject(len(states)!=3 or len(events)!=3 or any(not 0<=item<=1 for value in events for item in value) or any(item<=0 for item in radii),"blind prediction values differ");body={k:v for k,v in row.items() if k!="prediction_commitment"};reject(row["prediction_commitment"]!=hashlib.sha256(canonical(body)).hexdigest(),"blind prediction commitment differs");predictions[key]={**row,"predicted_state":states,"predicted_event_probability":events,"raw_radius":radii}
    reject(set(predictions)!=expected_test,"blind prediction coverage differs")
    intake_commitments={(gid,b["branch_id"]):b["target_commitment"] for gid,g in test_groups.items() for b in g["branches"]}
    for row in request.get("test_openings",[]):
        reject(not isinstance(row,Mapping) or set(row)!={"causal_group_id","branch_id","targets","target_valid","target_commitment"},"test opening fields differ");key=(row["causal_group_id"],row["branch_id"]);reject(key not in expected_test or key in openings,"test opening identity differs");targets=[vec(value,6,"test target") for value in row["targets"]];valid=row["target_valid"];reject(len(targets)!=3 or not isinstance(valid,list) or len(valid)!=3 or any(type(item) is not bool for item in valid),"test opening targets differ");commitment=hashlib.sha256(canonical({"targets":row["targets"],"target_valid":valid})).hexdigest();reject(commitment!=row["target_commitment"] or commitment!=intake_commitments[key],"test target commitment differs");openings[key]=row
    reject(set(openings)!=expected_test,"test opening coverage differs");state_sq=[];event_sq=[];covered=[]
    for key in sorted(expected_test):
        prediction,opening=predictions[key],openings[key]
        for index,valid in enumerate(opening["target_valid"]):
            if not valid:continue
            target=opening["targets"][index];state_error=math.sqrt(sum((prediction["predicted_state"][index][j]-target[j])**2 for j in range(4))/4);state_sq.append(state_error**2);event_sq.extend((prediction["predicted_event_probability"][index][j]-target[4+j])**2 for j in range(2));covered.append(state_error<=factor*prediction["raw_radius"][index])
    reject(not state_sq,"test metrics contain no valid targets");record={"schema":"worldmodel.platform-owned-postfreeze-evaluation.v1","authorization_id":authorization["authorization_id"],"intake_id":intake["intake_id"],"selection_id":selection["selection_id"],"selected_checkpoint_id":selection["selected_checkpoint_id"],"lifecycle":EVENTS,"calibration_row_count":len(ratios),"calibration_factor":factor,"calibration_role":"calibration","test_prediction_count":len(predictions),"test_opening_count":len(openings),"test_open_count":1,"test_role":"test","test_state_rmse":math.sqrt(sum(state_sq)/len(state_sq)),"test_event_brier":sum(event_sq)/len(event_sq),"test_calibrated_coverage":sum(covered)/len(covered),"model_updates_after_selection":0,"checkpoint_mutations":0,"test_feedback_to_model":False,"authentic_external_evaluation_claimed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};record["evaluation_id"]=hashlib.sha256(canonical(record)).hexdigest();return record

def build_evaluation(request_path:Path,selection_path:Path,intake_path:Path,authorization_path:Path,output:Path)->dict[str,Any]:
    record=compile_evaluation(load(request_path),load(selection_path),load(intake_path),load(authorization_path));output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"postfreeze_evaluation.json";artifact.write_bytes(canonical(record));manifest={"schema":"worldmodel.platform-owned-postfreeze-evaluation-package.v1","evaluation_id":record["evaluation_id"],"files":{"postfreeze_evaluation.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_evaluation(output,request_path,selection_path,intake_path,authorization_path)
def inspect_evaluation(package:Path,request_path:Path,selection_path:Path,intake_path:Path,authorization_path:Path)->dict[str,Any]:
    manifest,record=load(package/"artifact_manifest.json"),load(package/"postfreeze_evaluation.json");expected=compile_evaluation(load(request_path),load(selection_path),load(intake_path),load(authorization_path));reject(manifest!={"schema":"worldmodel.platform-owned-postfreeze-evaluation-package.v1","evaluation_id":record.get("evaluation_id"),"files":{"postfreeze_evaluation.json":sha(package/"postfreeze_evaluation.json")}},"postfreeze evaluation package differs");reject(record!=expected,"postfreeze evaluation identity differs");return {"package":manifest,"evaluation":record}
__all__=["EVENTS","build_evaluation","compile_evaluation","inspect_evaluation"]
