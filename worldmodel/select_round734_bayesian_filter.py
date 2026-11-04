from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round680_decision_head import canonical_id, sha256
from src.round734_bayesian_contact_mode_filter import evaluate_filter


def load(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive: return {key: archive[key].copy() for key in archive.files}


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round734-latent-rollout-tensors"; output = root / "build-round734-bayesian-filter"; output.mkdir(exist_ok=True); manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); path = directory / "selection.npz"
    if verification.get("status") != "passed" or not verification.get("belief_selection_authorized") or sha256(path) != manifest["artifacts"]["selection"]["sha256"]: raise SystemExit("Round734 selection is not authorized")
    data = load(path); results = []; grid_index = 0
    for temperature in (0.1, 0.25, 0.5, 1.0, 2.0):
        for persistence in (0.0, 0.5, 1.0):
            results.append({"grid_index": grid_index, **evaluate_filter(data, temperature, persistence)}); grid_index += 1
    chosen = min(results, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["grid_index"])); freeze = {"schema": "worldmodel.round734.bayesian-filter-selection-freeze.v1", "round": 734, "status": "selection_complete_pending_independent_verification", "tensor_manifest_id": manifest["manifest_id"], "tensor_verification_evidence_id": verification["evidence_id"], "selection_artifact_sha256": sha256(path),
        "preregistration_sha256": sha256(root / "specs/round734_bayesian_contact_mode_filter_preregistration.json"), "grid_results": results, "chosen_grid_index": chosen["grid_index"], "chosen_temperature": chosen["temperature"], "chosen_persistence": chosen["persistence"], "chosen_selection_metrics": chosen,
        "accessed_role_files": ["selection.npz"], "forbidden_role_files_accessed": [], "calibration_opened": False, "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; freeze["freeze_id"] = canonical_id(freeze); (output / "selection-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_temperature": chosen["temperature"], "chosen_persistence": chosen["persistence"], "selection_metrics": chosen, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
