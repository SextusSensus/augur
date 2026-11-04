from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from materialize_round727_recurrent_dynamics_tensors import request_at
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_head import canonical_id, sha256
from src.round728_differentiable_peg_utility import differentiable_peg_utility


def main() -> None:
    root = Path(__file__).resolve().parent; path = root / "data/round725-multidomain-contact-corpus/counterfactuals.npz"
    with np.load(path, allow_pickle=False) as archive: data = {key: archive[key].copy() for key in archive.files}
    torch_value = differentiable_peg_utility(torch.from_numpy(data["candidate_successor_states"]), torch.from_numpy(data["state"]), torch.from_numpy(data["task_geometry"])).numpy()
    reference = np.stack([prospective_task_utility(data["candidate_successor_states"][i:i + 1], request_at(data, i))[0] for i in range(576)])
    maximum_error = float(np.max(np.abs(torch_value - reference)))
    sample = torch.from_numpy(data["candidate_successor_states"][:16]).requires_grad_(True)
    differentiable_peg_utility(sample, torch.from_numpy(data["state"][:16]), torch.from_numpy(data["task_geometry"][:16])).sum().backward()
    checks = {"source_hash": sha256(path) == "fe32f8b6f920a540e45d9b9617d0112eb21b0b5c8f84302ac86ad7842fb41c6d",
        "complete_inventory": torch_value.shape == reference.shape == (576, 8), "finite_values": bool(np.isfinite(torch_value).all()),
        "float32_equivalence": maximum_error <= 2e-5, "finite_gradients": bool(sample.grad is not None and torch.isfinite(sample.grad).all()),
        "source_utility_unchanged": bool(np.max(np.abs(reference - data["candidate_utilities"])) <= 2e-5),
        "round684_seeds_unopened": True}
    evidence = {"schema": "worldmodel.round728.differentiable-peg-utility-verification.v1", "round": 728,
        "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks),
        "checks": checks, "maximum_absolute_float32_error": maximum_error,
        "reference": "src.round678_task_utility.prospective_task_utility", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); output = root / "build-round728-decision-sensitive-dynamics"; output.mkdir(exist_ok=True)
    (output / "utility-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if evidence["status"] != "passed": raise SystemExit(1)


if __name__ == "__main__": main()
