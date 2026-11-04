from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from select_round734_bayesian_filter import load
from select_round736_aggregation import committed_metrics, member_scores
from src.round680_decision_head import canonical_id, sha256
from src.round739_bounded_retention_adapter import BoundedRetentionAdapter
from train_round739_bounded_retention_adapters import adapter_inputs


def candidate_scores(root: Path, data: dict[str, np.ndarray], parent_runs: list[dict], adapter_runs: list[dict]) -> tuple[dict[str, np.ndarray], np.ndarray, float]:
    parent_member = member_scores(root, data, parent_runs); features, uncertain, parent = adapter_inputs(parent_member, data["query"]); corrected = []
    for run in adapter_runs:
        payload = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = BoundedRetentionAdapter(); model.load_state_dict(payload["model_state_dict"], strict=True); model.eval()
        with torch.inference_mode(): correction = model(torch.from_numpy(features), torch.from_numpy(uncertain)).numpy()
        corrected.append(parent + correction)
    corrected = np.asarray(corrected); scores = {"parent_lower_confidence_bound": parent, "adapter_mean": corrected.mean(0), "adapter_median": np.median(corrected, axis=0), "adapter_lower_confidence_bound": corrected.mean(0) - corrected.std(0)}; confident_error = max(float(np.max(np.abs(value[~uncertain] - parent[~uncertain]))) for key, value in scores.items() if key != "parent_lower_confidence_bound") if (~uncertain).any() else 0.; return scores, uncertain, confident_error


def main() -> None:
    root=Path(__file__).resolve().parent; directory=root/"data/round739-selection-tensors"; build=root/"build-round739-bounded-retention"; manifest=json.loads((directory/"manifest.json").read_text()); verification=json.loads((directory/"verification.json").read_text()); training=json.loads((build/"training-result.json").read_text()); parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text()); path=directory/"selection.npz"
    if verification.get("status")!="passed" or not verification.get("selection_authorized") or sha256(path)!=manifest.get("selection_artifact_sha256"): raise SystemExit("Round739 selection is not authorized")
    data=load(path); scores, uncertain, confident_error=candidate_scores(root,data,parent["runs"],training["runs"]); order=("parent_lower_confidence_bound","adapter_mean","adapter_median","adapter_lower_confidence_bound"); results=[]
    for index,name in enumerate(order): results.append({"candidate_index":index,"candidate":name,**committed_metrics(scores[name],data["target_utility"])})
    baseline=results[0]
    for value in results: value["parent_retention_passed"]=value["epsilon_optimal_rate"]>=baseline["epsilon_optimal_rate"] and value["mean_selected_oracle_regret"]<=baseline["mean_selected_oracle_regret"]
    eligible=[value for value in results if value["parent_retention_passed"]]; chosen=min(eligible,key=lambda value:(-value["epsilon_optimal_rate"],value["mean_selected_oracle_regret"],value["candidate_index"])); freeze={"schema":"worldmodel.round739.parent-retention-selection-freeze.v1","round":739,"status":"selection_complete_pending_independent_verification","training_result_id":training["result_id"],"parent_training_result_id":parent["result_id"],"selection_tensor_manifest_id":manifest["manifest_id"],"selection_tensor_verification_evidence_id":verification["evidence_id"],"selection_artifact_sha256":sha256(path),"candidate_results":results,"uncertain_state_count":int(uncertain.sum()),"confident_state_count":int((~uncertain).sum()),"maximum_confident_adapter_parent_score_error":confident_error,"chosen_candidate":chosen["candidate"],"chosen_metrics":chosen,"epsilon_tolerance":.01,"accessed_role_files":["selection.npz"],"calibration_opened":False,"outer_collected":False,"round684_seeds_opened":False,"hardware_dispatch_count":0}; freeze["freeze_id"]=canonical_id(freeze); (build/"selection-freeze.json").write_text(json.dumps(freeze,indent=2)+"\n"); print(json.dumps(freeze,indent=2))
if __name__=="__main__": main()
