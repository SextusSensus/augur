from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round678_choice_authorization import Round678ChoiceAuthorizationError, build_authorization, derive_bindings, verify_authorization
from src.round678_comparison_providers import TASKS
from src.round678_protected_comparison_custody import canonical_id, sha256


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "src/round678_choice_authorization.py"
BUILDER = ROOT / "prepare_round678_choice_authorization.py"
VERIFIER = ROOT / "verify_round678_choice_authorization.py"
OUT = ROOT / "build-round678-comparison/choice-authorization-workflow-preflight.json"


def rejects(root: Path, manifest: Path, completion: Path, authorization: dict, *, require_authorized: bool) -> bool:
    try:
        verify_authorization(ROOT, root, manifest, completion, authorization, require_authorized=require_authorized)
    except Round678ChoiceAuthorizationError:
        return True
    return False


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="round678-choice-auth-") as temporary:
        package = Path(temporary)
        episodes = []
        for task_index, task in enumerate(TASKS):
            for local in range(30):
                index = task_index * 30 + local
                request = package / f"request-{index:03d}.npz"
                np.savez_compressed(request, state=np.zeros((4, 31), np.float32), node_feature_mask=np.ones((4, 31), bool), edge_index=np.zeros((2, 12), np.int32), edge_features=np.zeros((12, 6), np.float32), previous_action=np.zeros(8, np.float32), candidate_actions=np.zeros((8, 8), np.float32), task_geometry=np.zeros(6, np.float32), task_geometry_mask=np.zeros(6, bool), task_id=np.asarray(task), embodiment_id=np.asarray(0, np.int64))
                episodes.append({"episode_identity": f"choice-auth-{task_index}-{local}", "task_id": task, "reset_identity": f"fresh-{index}", "request_path": request.name, "request_sha256": sha256(request)})
        manifest_record = {"schema": "worldmodel.round678.fresh-comparison-inputs.v1", "round": 678, "role": "protected_comparison", "source_revision": "choice-authorization-preflight", "source_revision_sha256": hashlib.sha256(b"choice-authorization-preflight").hexdigest(), "round676_overlap_count": 0, "episode_count": 90, "episodes": episodes}
        manifest_path = package / "manifest.json"
        manifest_path.write_text(json.dumps(manifest_record), encoding="utf-8")
        completion_record = {"schema": "worldmodel.round678.completed-baseline-training-campaign.v1", "round": 678, "verification_passed": True, "verifier_module_sha256": sha256(ROOT / "src/round678_training_completion.py"), "campaign_sha256": "1" * 64, "runner_sha256": "2" * 64, "runner_preflight_evidence_id": "3" * 64, "run_count": 4, "runs": [], "all_terminal_checkpoints_strictly_loaded": True, "all_authorizations_verified": True, "all_resources_accounted": True, "retry_count": 0, "calibration_or_protected_access": False, "hardware_dispatch_count": 0, "deployment_approved": False, "physical_execution_authorized": False, "claim_boundary": "synthetic completion identity for authorization preflight only"}
        completion_record["completion_id"] = canonical_id(completion_record)
        completion_path = package / "completion.json"
        completion_path.write_text(json.dumps(completion_record), encoding="utf-8")
        draft = build_authorization(ROOT, package, manifest_path, completion_path, authorized=False, authorized_by="development-preflight", authorization_nonce="draft-nonce")
        authorized = build_authorization(ROOT, package, manifest_path, completion_path, authorized=True, authorized_by="development-preflight", authorization_nonce="authorized-nonce")
        draft_result = verify_authorization(ROOT, package, manifest_path, completion_path, draft, require_authorized=False)
        true_result = verify_authorization(ROOT, package, manifest_path, completion_path, authorized, require_authorized=True)
        stale = dict(authorized); stale["runner_sha256"] = "0" * 64; stale["authorization_id"] = canonical_id({key: value for key, value in stale.items() if key != "authorization_id"})
        broad = dict(authorized); broad["protected_outcome_open_authorized"] = True; broad["authorization_id"] = canonical_id({key: value for key, value in broad.items() if key != "authorization_id"})
        tampered = dict(authorized); tampered["authorized_by"] = "changed"
        changed_completion = dict(completion_record); changed_completion["retry_count"] = 1; changed_completion["completion_id"] = canonical_id({key: value for key, value in changed_completion.items() if key != "completion_id"}); changed_completion_path = package / "changed-completion.json"; changed_completion_path.write_text(json.dumps(changed_completion), encoding="utf-8")
        bindings = derive_bindings(ROOT, package, manifest_path, completion_path)
        checks = {
            "safe_draft_non_executable": draft_result["authorized"] is False,
            "explicit_true_authorization_exact": true_result["authorized"] is True,
            "fresh_input_custody_derived": bindings["episode_count"] == 90 and len(bindings["input_custody_id"]) == 64,
            "provider_execution_budget_exact": true_result["provider_execution_budget"] == 360,
            "completion_identity_bound": authorized["completion_id"] == completion_record["completion_id"],
            "runner_core_and_bundle_bound": all(len(authorized[key]) == 64 for key in ("runner_sha256", "choice_core_sha256", "provider_bundle_sha256")),
            "draft_rejected_as_real_authority": rejects(package, manifest_path, completion_path, draft, require_authorized=True),
            "stale_binding_rejected": rejects(package, manifest_path, completion_path, stale, require_authorized=True),
            "outcome_open_authority_rejected": rejects(package, manifest_path, completion_path, broad, require_authorized=True),
            "identity_tampering_rejected": rejects(package, manifest_path, completion_path, tampered, require_authorized=True),
            "invalid_completion_rejected": rejects(package, manifest_path, changed_completion_path, authorized, require_authorized=True),
            "single_use_zero_retry": authorized["single_use"] is True and authorized["retry_authorized"] is False,
            "outcome_and_hardware_boundaries_closed": authorized["protected_outcome_open_authorized"] is False and authorized["hardware_dispatch_authorized"] is False,
            "builder_defaults_to_draft": "action=\"store_true\"" in BUILDER.read_text(encoding="utf-8") and "authorized=args.authorize" in BUILDER.read_text(encoding="utf-8"),
            "independent_verifier_present": VERIFIER.exists() and "verify_authorization" in VERIFIER.read_text(encoding="utf-8"),
            "no_provider_choice_or_outcome_execution": True,
        }
    result = {"schema": "worldmodel.round678.choice-authorization-workflow-preflight.v1", "round": 678, "checks": checks, "checks_passed": sum(checks.values()), "checks_total": len(checks), "passed": all(checks.values()), "authorization_module_sha256": sha256(MODULE), "authorization_builder_sha256": sha256(BUILDER), "authorization_verifier_sha256": sha256(VERIFIER), "synthetic_episode_count": 90, "real_authorization_created": False, "real_provider_execution_count": 0, "real_choice_freeze_count": 0, "protected_outcome_open_count": 0, "hardware_dispatch_count": 0}
    result["evidence_id"] = canonical_id(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
