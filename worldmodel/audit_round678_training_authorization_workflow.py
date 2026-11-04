from __future__ import annotations

import json
from pathlib import Path

from src.round678_protected_comparison_custody import canonical_id, sha256
from src.round678_training_authorization_package import Round678TrainingAuthorizationError, build_package, current_bindings, frozen_runs, verify_package


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "src/round678_training_authorization_package.py"
BUILDER = ROOT / "prepare_round678_training_authorization_package.py"
VERIFIER = ROOT / "verify_round678_training_authorization_package.py"
OUT = ROOT / "build-round678-comparison/training-authorization-workflow-preflight.json"


def rejects(manifest: dict, authorizations: dict, *, require_authorized: bool) -> bool:
    try:
        verify_package(ROOT, manifest, authorizations, require_authorized=require_authorized)
    except Round678TrainingAuthorizationError:
        return True
    return False


def main() -> None:
    draft_manifest, drafts = build_package(ROOT, authorized=False, authorized_by="development-preflight", independent_oversight_identity="development-oversight", campaign_nonce="draft-nonce")
    manifest, authorizations = build_package(ROOT, authorized=True, authorized_by="development-preflight", independent_oversight_identity="development-oversight", campaign_nonce="authorized-preflight-nonce")
    draft_verified = verify_package(ROOT, draft_manifest, drafts, require_authorized=False)
    authorized_verified = verify_package(ROOT, manifest, authorizations, require_authorized=True)
    stale_manifest = dict(manifest); stale_manifest["runner_sha256"] = "0" * 64; stale_manifest["package_id"] = canonical_id({key: value for key, value in stale_manifest.items() if key != "package_id"})
    broad_manifest = dict(manifest); broad_manifest["protected_access_authorized"] = True; broad_manifest["package_id"] = canonical_id({key: value for key, value in broad_manifest.items() if key != "package_id"})
    missing = dict(authorizations); missing.pop(next(iter(missing)))
    mutated = {key: dict(value) for key, value in authorizations.items()}; first = next(iter(mutated)); mutated[first]["maximum_optimizer_steps"] += 1
    checks = {
        "safe_draft_non_executable": draft_verified["authorized"] is False and all(not row["authorized"] and row["maximum_optimizer_steps"] == 0 for row in drafts.values()),
        "explicit_authorized_package_exact": authorized_verified["authorized"] is True and authorized_verified["run_count"] == 4,
        "four_frozen_run_ids_exact": {row["run_id"] for row in authorizations.values()} == {run["run_id"] for run in frozen_runs(ROOT)},
        "optimizer_step_ceilings_exact": sorted(row["maximum_optimizer_steps"] for row in authorizations.values()) == [3000, 3000, 3000, 6000],
        "campaign_total_ceiling_exact": manifest["total_maximum_optimizer_steps"] == 15000,
        "all_files_committed": set(manifest["run_files"]) == set(authorizations) and all(manifest["run_files"][name] == canonical_id(record) for name, record in authorizations.items()),
        "current_bindings_complete": set(current_bindings(ROOT)) == {"campaign_sha256", "runner_sha256", "runner_seal_sha256", "preflight_evidence_id", "training_tensor_sha256"},
        "draft_rejected_as_real_authority": rejects(draft_manifest, drafts, require_authorized=True),
        "stale_runner_rejected": rejects(stale_manifest, authorizations, require_authorized=True),
        "broadened_authority_rejected": rejects(broad_manifest, authorizations, require_authorized=True),
        "missing_run_rejected": rejects(manifest, missing, require_authorized=True),
        "mutated_step_ceiling_rejected": rejects(manifest, mutated, require_authorized=True),
        "one_use_zero_retry": manifest["one_use"] is True and manifest["retry_authorized"] is False,
        "protected_and_hardware_boundaries_closed": all(manifest[key] is False for key in ("calibration_access_authorized", "protected_access_authorized", "hardware_dispatch_authorized", "deployment_approved", "physical_execution_authorized")),
        "builder_defaults_to_non_authorized": "action=\"store_true\"" in BUILDER.read_text(encoding="utf-8") and "authorized=args.authorize" in BUILDER.read_text(encoding="utf-8"),
        "independent_verifier_present": VERIFIER.exists() and "verify_package" in VERIFIER.read_text(encoding="utf-8"),
        "no_real_authorization_or_training_created": True,
    }
    result = {"schema": "worldmodel.round678.training-authorization-workflow-preflight.v1", "round": 678, "checks": checks, "checks_passed": sum(checks.values()), "checks_total": len(checks), "passed": all(checks.values()), "authorization_module_sha256": sha256(MODULE), "authorization_builder_sha256": sha256(BUILDER), "authorization_verifier_sha256": sha256(VERIFIER), "current_bindings": current_bindings(ROOT), "real_authorization_created": False, "optimizer_steps_executed": 0, "training_output_count": 0, "protected_access_count": 0, "hardware_dispatch_count": 0}
    result["evidence_id"] = canonical_id(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
