from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from src.variable_scene_reasoning_contract import canonical


GATE8_EVIDENCE = "0c61ef6b224162605d9df12cb7a0f256ff471659416ccecd09b39efef90c09bc"
BLIND_RECEIPT = "d1c526ef4eccd426687dd91910011a4939fdc6c0e9bcd47c6448d0ef5b0370ee"
CHECKPOINT_SHA256 = "f466acf27c3e7e25dc22aea954af6157df5161efe722980900a824efe792770f"
POLICY_SHA256 = "d056d168d6c0baf17f3d37b6c012bb6b8985e62b7b5c17a400d7f89a53f392ef"
PROVIDER = {"provider_id":"builtin.round659.learned_aloha_joint_dynamics","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"learned_external_simulated_joint_dynamics"}
AUTHORITY = {"proposal_only":True,"hardware_dispatch_authorized":False,"deployment_authorized":False,"physical_execution_authorized":False}


class ExternalAlohaLearnedProviderError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error: raise ExternalAlohaLearnedProviderError("provider JSON differs") from error
    if not isinstance(value, dict): raise ExternalAlohaLearnedProviderError("provider JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify(value: dict[str, Any], key: str, expected: str, schema: str, label: str) -> None:
    unsigned = dict(value); stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest(): raise ExternalAlohaLearnedProviderError(label + " differs")


def build_external_aloha_provider_package(gate8_evidence_path: Path, blind_certificate_path: Path, calibration_certificate_path: Path, policy_path: Path, checkpoint_path: Path, output_root: Path) -> dict[str, Any]:
    gate8 = _load(gate8_evidence_path); _verify(gate8, "evidence_identity", GATE8_EVIDENCE, "worldmodel.round659.external-aloha-blind-evaluation-evidence.v1", "Gate 8 evidence")
    blind = _load(blind_certificate_path); _verify(blind, "blind_evaluation_receipt_id", BLIND_RECEIPT, "worldmodel.round659.external-aloha-blind-evaluation-certificate.v1", "blind certificate")
    calibration = _load(calibration_certificate_path)
    calibration_unsigned = dict(calibration); calibration_receipt = calibration_unsigned.pop("calibration_receipt_id", None)
    if calibration_receipt != blind.get("calibration_receipt_id") or calibration_receipt != hashlib.sha256(canonical(calibration_unsigned)).hexdigest(): raise ExternalAlohaLearnedProviderError("calibration lineage differs")
    if _sha(policy_path) != POLICY_SHA256: raise ExternalAlohaLearnedProviderError("frozen package policy differs")
    policy = _load(policy_path)
    if policy.get("gate8_evidence_identity") != gate8["evidence_identity"] or policy.get("blind_evaluation_receipt_id") != blind["blind_evaluation_receipt_id"]: raise ExternalAlohaLearnedProviderError("package lineage differs")
    if _sha(checkpoint_path) != CHECKPOINT_SHA256 or checkpoint_path.stat().st_size > policy["resource_bounds"]["maximum_model_bytes"]: raise ExternalAlohaLearnedProviderError("package checkpoint differs")
    output_root.mkdir(parents=True, exist_ok=True)
    model_path = output_root / "model.safetensors"
    if model_path.exists() and model_path.read_bytes() != checkpoint_path.read_bytes(): raise ExternalAlohaLearnedProviderError("existing packaged model differs")
    if not model_path.exists(): shutil.copyfile(checkpoint_path, model_path)
    interface = {"schema":"worldmodel.nonvisual-physical-transition-provider-manifest.v1","provider":PROVIDER,"operation":"predict_joint_transition","state_dimension":14,"action_dimension":14,"output_dimension":14,"coordinate_system":"publisher_native_unspecified_units","input_features":["state_t[14]","action_t[14]","action_minus_state[14]"],"output":"state_t_plus_1","uncertainty":"post_selection_empirical_coordinate_radius","modalities":{"structured_state_input":True,"structured_state_output":True,"image_input":False,"image_output":False,"video_input":False,"video_output":False},"network_access":"disabled","authority":AUTHORITY}
    normalization = {"schema":"worldmodel.round659.learned-aloha-normalization.v1","normalization":calibration["normalization"]}
    uncertainty = {"schema":"worldmodel.round659.learned-aloha-empirical-uncertainty.v1","coordinate_radii":calibration["coordinate_radii"],"label":"post_selection_empirical_calibration","formal_coverage_claim":False,"calibration_simultaneous_empirical_coverage":calibration["simultaneous_empirical_coverage"],"test_simultaneous_empirical_coverage":blind["uncertainty_test_diagnostic"]["simultaneous_coverage"]}
    evaluation = {"schema":"worldmodel.round659.learned-aloha-evaluation-summary.v1","blind_evaluation_receipt_id":blind["blind_evaluation_receipt_id"],"test_episode_count":len(blind["test_episode_ids"]),"test_transition_count":blind["test_transition_count"],"one_step_rmse":blind["one_step_metrics"]["conditioned"]["rmse"],"horizon10_rmse":blind["rollout_terminal_metrics"]["10"]["conditioned"]["rmse"],"horizon25_rmse":blind["rollout_terminal_metrics"]["25"]["conditioned"]["rmse"],"blind_test_accepted":blind["blind_test_accepted"],"claim_boundary":policy["claim_boundary"]}
    for name, value in (("interface.json", interface), ("normalization.json", normalization), ("uncertainty.json", uncertainty), ("evaluation-summary.json", evaluation)):
        payload = canonical(value); path = output_root / name
        if path.exists() and path.read_bytes() != payload: raise ExternalAlohaLearnedProviderError("existing package artifact differs")
        path.write_bytes(payload)
    artifacts = {name:{"sha256":_sha(output_root/name),"bytes":(output_root/name).stat().st_size} for name in policy["required_artifacts"]}
    package_bytes = sum(row["bytes"] for row in artifacts.values())
    if package_bytes > policy["resource_bounds"]["maximum_package_bytes"] or set(artifacts) != set(policy["required_artifacts"]): raise ExternalAlohaLearnedProviderError("package resource contract differs")
    manifest = {"schema":"worldmodel.round659.learned-aloha-provider-package.v1","status":"content-addressed-nonvisual-provider-package","provider":PROVIDER,"gate8_evidence_identity":gate8["evidence_identity"],"blind_evaluation_receipt_id":blind["blind_evaluation_receipt_id"],"calibration_receipt_id":calibration_receipt,"artifacts":artifacts,"package_bytes":package_bytes,"training_executed_during_packaging":False,"network_requests_performed":0,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY}
    manifest["package_receipt_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    manifest_path = output_root / "manifest.json"; payload = canonical(manifest)
    if manifest_path.exists() and manifest_path.read_bytes() != payload: raise ExternalAlohaLearnedProviderError("existing package manifest differs")
    manifest_path.write_bytes(payload)
    return manifest


def run_external_aloha_learned_provider(package_root: Path, request_path: Path) -> dict[str, Any]:
    try:
        import torch
        from safetensors.torch import load_file
    except ImportError as error: raise ExternalAlohaLearnedProviderError("PyTorch and SafeTensors are required") from error
    manifest = _load(package_root / "manifest.json"); unsigned = dict(manifest); receipt = unsigned.pop("package_receipt_id", None)
    if manifest.get("schema") != "worldmodel.round659.learned-aloha-provider-package.v1" or receipt != hashlib.sha256(canonical(unsigned)).hexdigest(): raise ExternalAlohaLearnedProviderError("package manifest differs")
    for name, row in manifest["artifacts"].items():
        path = (package_root / name).resolve()
        if path.parent != package_root.resolve() or not path.is_file() or _sha(path) != row["sha256"] or path.stat().st_size != row["bytes"]: raise ExternalAlohaLearnedProviderError("package artifact differs")
    request = _load(request_path)
    expected_fields = {"schema","request_id","provider","operation","input","output","modalities","user_code_files","callbacks","network_access","authority"}
    expected_modalities = {"structured_state_input":True,"structured_state_output":True,"image_input":False,"image_output":False,"video_input":False,"video_output":False}
    if set(request) != expected_fields or request["schema"] != "worldmodel.nonvisual-physical-transition-request.v1" or request["provider"] != PROVIDER or request["operation"] != "predict_joint_transition" or request["output"] != {"include_residual":True,"include_empirical_interval":True} or request["modalities"] != expected_modalities or request["user_code_files"] != [] or request["callbacks"] != [] or request["network_access"] != "disabled" or request["authority"] != AUTHORITY: raise ExternalAlohaLearnedProviderError("provider request differs")
    state = np.asarray(request["input"].get("state"), dtype=np.float64); action = np.asarray(request["input"].get("action"), dtype=np.float64)
    if state.shape != action.shape or state.shape != (14,) or not np.isfinite(state).all() or not np.isfinite(action).all(): raise ExternalAlohaLearnedProviderError("provider input differs")
    normalization = _load(package_root / "normalization.json")["normalization"]
    uncertainty = _load(package_root / "uncertainty.json")
    input_mean = np.asarray(normalization["input"]["mean"],dtype=np.float64); input_std=np.asarray(normalization["input"]["std"],dtype=np.float64); target_mean=np.asarray(normalization["target"]["mean"],dtype=np.float64); target_std=np.asarray(normalization["target"]["std"],dtype=np.float64)
    features=np.concatenate((state,action,action-state)); normalized=((features-input_mean)/input_std).astype(np.float32)
    model=torch.nn.Sequential(torch.nn.Linear(42,128),torch.nn.SiLU(),torch.nn.Linear(128,128),torch.nn.SiLU(),torch.nn.Linear(128,14)); model.load_state_dict(load_file(str(package_root/"model.safetensors"),device="cpu")); model.eval()
    with torch.inference_mode(): predicted=model(torch.from_numpy(normalized[None,:])).numpy()[0].astype(np.float64)*target_std+target_mean
    next_state=state+predicted; radii=np.asarray(uncertainty["coordinate_radii"],dtype=np.float64)
    result={"schema":"worldmodel.nonvisual-physical-transition-result.v1","status":"prediction_only","request_id":request["request_id"],"provider":PROVIDER,"package_receipt_id":receipt,"operation":"predict_joint_transition","prediction":{"next_state":[float(x) for x in next_state],"residual":[float(x) for x in predicted],"empirical_interval_lower":[float(x) for x in next_state-radii],"empirical_interval_upper":[float(x) for x in next_state+radii],"uncertainty_label":uncertainty["label"],"formal_coverage_claim":False},"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"image_inputs_processed":0,"image_outputs_generated":0,"video_inputs_processed":0,"video_outputs_generated":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY}
    result["provider_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest(); return result


__all__=["ExternalAlohaLearnedProviderError","build_external_aloha_provider_package","run_external_aloha_learned_provider"]
