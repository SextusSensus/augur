from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical
GATE4_EVIDENCE="50a16820bb28ce9e35598cd6a30ebfa08c16628e146ce55971c2cd78f4bce4fa";GATE4_RECEIPT="d10c790e1f5fb05b03f4c3280b9c539f259271c54c35712435edbe4a622b3a9a";POLICY_SHA256="482161f02057b891b011e497004c2d9910a3bfd1dc47710f12806ccda75beefc"
class ExternalAlohaTrainingObjectiveError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as error:raise ExternalAlohaTrainingObjectiveError("objective JSON input differs") from error
    if not isinstance(value,dict):raise ExternalAlohaTrainingObjectiveError("objective JSON root differs")
    return value
def _verify(value,key,expected,schema,label):
    unsigned=dict(value);stored=unsigned.pop(key,None)
    if value.get("schema")!=schema or stored!=expected or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalAlohaTrainingObjectiveError(label+" differs")
def _stats(array,floor):
    import numpy as np
    mean=array.mean(axis=0,dtype=np.float64);std=array.std(axis=0,dtype=np.float64);std=np.maximum(std,floor)
    return {"mean":[float(x) for x in mean],"std":[float(x) for x in std],"coordinate_count":int(array.shape[1])}
def _rmse(actual,predicted):
    import numpy as np
    return float(np.sqrt(np.mean((actual-predicted).astype(np.float64)**2)))
def compile_external_aloha_training_objective(gate4_evidence_path:Path,tensor_certificate_path:Path,policy_path:Path,bundle_root:Path)->dict[str,Any]:
    gate4=_load(gate4_evidence_path);_verify(gate4,"evidence_identity",GATE4_EVIDENCE,"worldmodel.round659.external-aloha-tensorization-evidence.v1","Gate 4 evidence")
    tensor=_load(tensor_certificate_path);_verify(tensor,"causal_tensorization_receipt_id",GATE4_RECEIPT,"worldmodel.round659.causal-transition-tensorization-certificate.v1","tensor certificate")
    if gate4.get("causal_tensorization_receipt_id")!=tensor["causal_tensorization_receipt_id"]:raise ExternalAlohaTrainingObjectiveError("tensor lineage differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA256:raise ExternalAlohaTrainingObjectiveError("frozen training objective policy bytes differ")
    policy=_load(policy_path)
    if policy.get("schema")!="worldmodel.round659.training-objective-policy.v1" or policy.get("gate4_evidence_identity")!=gate4["evidence_identity"] or policy.get("causal_tensorization_receipt_id")!=tensor["causal_tensorization_receipt_id"]:raise ExternalAlohaTrainingObjectiveError("training objective policy differs")
    if policy["model"]["parameter_count"]>policy["resource_bounds"]["maximum_parameters"] or len(policy["seeds"])*2>policy["resource_bounds"]["maximum_models"]:raise ExternalAlohaTrainingObjectiveError("training resource contract differs")
    if (bundle_root/"test-target.npy").exists() or tensor.get("test_target_artifact_emitted") is not False:raise ExternalAlohaTrainingObjectiveError("test target artifact exists")
    try:import numpy as np
    except ImportError as error:raise ExternalAlohaTrainingObjectiveError("numpy is required") from error
    artifacts={row["file"]:row for rows in tensor["artifact_certificates"].values() for row in rows}
    for name,row in artifacts.items():
        path=bundle_root/name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:raise ExternalAlohaTrainingObjectiveError("tensor artifact identity differs")
    tx=np.load(bundle_root/"train-input.npy",allow_pickle=False);ty=np.load(bundle_root/"train-target.npy",allow_pickle=False);cx=np.load(bundle_root/"calibration-input.npy",allow_pickle=False);cy=np.load(bundle_root/"calibration-target.npy",allow_pickle=False)
    if tx.shape!=(13965,42) or ty.shape!=(13965,14) or cx.shape!=(2793,42) or cy.shape!=(2793,14) or not all(np.isfinite(x).all() for x in (tx,ty,cx,cy)):raise ExternalAlohaTrainingObjectiveError("objective tensor values differ")
    floor=float(policy["normalization"]["standard_deviation_floor"]);input_stats=_stats(tx,floor);target_stats=_stats(ty,floor)
    train_delta=tx[:,28:42].astype(np.float64);cal_delta=cx[:,28:42].astype(np.float64);train_target=ty.astype(np.float64);cal_target=cy.astype(np.float64)
    denominator=np.maximum(np.sum(train_delta*train_delta,axis=0),1e-18);gains=np.sum(train_delta*train_target,axis=0)/denominator
    persistence=_rmse(cal_target,np.zeros_like(cal_target));direct=_rmse(cal_target,cal_delta);servo=_rmse(cal_target,cal_delta*gains)
    if not all(math.isfinite(x) for x in (persistence,direct,servo,*gains)):raise ExternalAlohaTrainingObjectiveError("baseline metric differs")
    baseline={"persistence_calibration_rmse":persistence,"direct_command_calibration_rmse":direct,"servo_gain_calibration_rmse":servo,"train_only_per_coordinate_servo_gains":[float(x) for x in gains],"strongest_non_neural_baseline":"train_only_per_coordinate_servo_gain"}
    result={"schema":"worldmodel.round659.training-objective-certificate.v1","status":"architecture_optimizer_baselines_and_acceptance_frozen","gate4_evidence_identity":gate4["evidence_identity"],"causal_tensorization_receipt_id":tensor["causal_tensorization_receipt_id"],"model":policy["model"],"matched_action_ablation":policy["matched_action_ablation"],"normalization":{"input":input_stats,"target":target_stats,"source_role":"train","test_statistics_used":False},"optimizer":policy["optimizer"],"seeds":policy["seeds"],"selection":policy["selection"],"baseline_certificate":baseline,"calibration_acceptance":policy["calibration_acceptance"],"blind_test_acceptance":policy["blind_test_acceptance"],"uncertainty":policy["uncertainty"],"resource_bounds":policy["resource_bounds"],"train_rows_read":13965,"calibration_rows_read":2793,"test_input_rows_read":0,"test_target_rows_read":0,"test_targets_opened":False,"test_metrics_computed":False,"baseline_fit_executed":True,"neural_training_executed":False,"visual_features_used":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False}
    result["training_objective_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalAlohaTrainingObjectiveError","compile_external_aloha_training_objective"]
