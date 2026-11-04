from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from calibrate_round729_analytic_fallback import load
from materialize_round734_latent_rollout_tensors import role_tensors
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; source_dir = root / "data/round729-role-separated-dynamics-tensors"; output = root / "data/round734-latent-rollout-tensors"; manifest = json.loads((output / "manifest.json").read_text()); stored_id = manifest.pop("manifest_id"); training = json.loads((source_build / "training-result.json").read_text()); capacity = json.loads((source_build / "capacity-verification.json").read_text()); source_manifest = json.loads((source_dir / "manifest.json").read_text()); exact = {}
    for role in ("selection", "calibration"):
        expected = role_tensors(root, load(source_dir / f"{role}.npz"), training["runs"])
        with np.load(output / f"{role}.npz", allow_pickle=False) as archive: saved = {key: archive[key].copy() for key in archive.files}
        exact[role] = bool(sha256(output / f"{role}.npz") == manifest["artifacts"][role]["sha256"] and set(saved) == set(expected) and all(np.array_equal(saved[key], expected[key]) for key in expected))
    checks = {"schema_status": manifest.get("schema") == "worldmodel.round734.latent-rollout-tensors.v1" and manifest.get("status") == "complete_pending_independent_verification", "manifest_identity": stored_id == canonical_id(manifest), "training_bound": manifest.get("round731_training_result_id") == training.get("result_id"), "capacity_bound": manifest.get("round731_capacity_verification_evidence_id") == capacity.get("evidence_id") and capacity.get("status") == "passed",
        "source_bound": manifest.get("source_tensor_manifest_id") == source_manifest.get("manifest_id"), "preregistration": manifest.get("preregistration_sha256") == sha256(root / "specs/round734_bayesian_contact_mode_filter_preregistration.json"), "inventory": manifest.get("member_count") == manifest.get("mode_count") == 3 and manifest.get("candidate_count") == 8 and manifest.get("state_width") == 124,
        "selection_exact": exact["selection"], "calibration_exact": exact["calibration"], "role_firewall": manifest.get("roles_accessed") == ["selection", "calibration"] and manifest.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": manifest.get("round684_seeds_opened") is False and manifest.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round734.latent-rollout-tensors-verification.v1", "round": 734, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "manifest_id": stored_id, "belief_selection_authorized": all(checks.values()), "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (output / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
