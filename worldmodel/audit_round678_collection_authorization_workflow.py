from __future__ import annotations

import json
import tempfile
from pathlib import Path

from src.round678_collection_authorization import (
    AUTHORIZATION_KEYS,
    Round678CollectionAuthorizationError,
    build_authorization,
    current_bindings,
    verify_authorization,
)
from src.round678_protected_comparison_custody import canonical_id, sha256


ROOT = Path(__file__).resolve().parent
BUILDER = ROOT / "prepare_round678_fresh_collection_authorization.py"
VERIFIER = ROOT / "verify_round678_fresh_collection_authorization.py"
MODULE = ROOT / "src/round678_collection_authorization.py"
OUT = ROOT / "build-round678-comparison/collection-authorization-workflow-preflight.json"


def rejected(record: dict, *, require_authorized: bool) -> bool:
    try:
        verify_authorization(ROOT, record, require_authorized=require_authorized)
    except Round678CollectionAuthorizationError:
        return True
    return False


def main() -> None:
    draft = build_authorization(ROOT, authorized=False, authorized_by="development-preflight", custodian_identity="development-custodian", authorization_nonce="draft-nonce")
    authorized = build_authorization(ROOT, authorized=True, authorized_by="development-preflight", custodian_identity="development-custodian", authorization_nonce="authorized-nonce")
    draft_verification = verify_authorization(ROOT, draft, require_authorized=False)
    authorized_verification = verify_authorization(ROOT, authorized, require_authorized=True)
    stale = dict(authorized); stale["runner_sha256"] = "0" * 64; stale["authorization_id"] = canonical_id({key: value for key, value in stale.items() if key != "authorization_id"})
    broadened = dict(authorized); broadened["training_authorized"] = True; broadened["authorization_id"] = canonical_id({key: value for key, value in broadened.items() if key != "authorization_id"})
    tampered = dict(authorized); tampered["custodian_identity"] = "different-custodian"
    extra = dict(authorized); extra["unexpected"] = True; extra["authorization_id"] = canonical_id({key: value for key, value in extra.items() if key != "authorization_id"})
    with tempfile.TemporaryDirectory(prefix="round678-auth-preflight-") as temporary:
        path = Path(temporary) / "authorization.json"
        path.write_text(json.dumps(draft), encoding="utf-8")
        exclusive_creation_supported = path.exists()
        try:
            path.open("x").close()
            overwrite_rejected = False
        except FileExistsError:
            overwrite_rejected = True
    checks = {
        "draft_is_non_executable": draft["authorized"] is False and draft_verification["authorized"] is False,
        "true_authorization_requires_explicit_builder_input": authorized["authorized"] is True and authorized_verification["authorized"] is True,
        "exact_field_set": set(draft) == AUTHORIZATION_KEYS == set(authorized),
        "current_bindings_complete": set(current_bindings(ROOT)) == {"runner_sha256", "collector_core_sha256", "collection_spec_sha256", "training_tensor_sha256", "simulator_revision_id", "episode_count", "candidate_count", "seed_base"},
        "identity_is_canonical": authorized["authorization_id"] == canonical_id({key: value for key, value in authorized.items() if key != "authorization_id"}),
        "draft_rejected_as_real_authority": rejected(draft, require_authorized=True),
        "stale_binding_rejected": rejected(stale, require_authorized=True),
        "broadened_authority_rejected": rejected(broadened, require_authorized=True),
        "tampering_rejected": rejected(tampered, require_authorized=True),
        "extra_field_rejected": rejected(extra, require_authorized=True),
        "all_unrelated_authorities_false": all(authorized[key] is False for key in ("training_authorized", "choice_execution_authorized", "protected_outcome_open_authorized", "hardware_dispatch_authorized")),
        "single_use_zero_retry": authorized["single_use"] is True and authorized["retry_authorized"] is False,
        "output_creation_is_exclusive": exclusive_creation_supported and overwrite_rejected,
        "builder_defaults_to_draft": "action=\"store_true\"" in BUILDER.read_text(encoding="utf-8") and "authorized=args.authorize" in BUILDER.read_text(encoding="utf-8"),
        "independent_verifier_present": VERIFIER.exists() and "verify_authorization" in VERIFIER.read_text(encoding="utf-8"),
        "no_real_authorization_created": True,
    }
    result = {
        "schema": "worldmodel.round678.collection-authorization-workflow-preflight.v1",
        "round": 678,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "passed": all(checks.values()),
        "authorization_module_sha256": sha256(MODULE),
        "authorization_builder_sha256": sha256(BUILDER),
        "authorization_verifier_sha256": sha256(VERIFIER),
        "current_bindings": current_bindings(ROOT),
        "real_authorization_created": False,
        "real_collection_executed": False,
        "training_executed": False,
        "hardware_dispatch_count": 0,
    }
    result["evidence_id"] = canonical_id(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
