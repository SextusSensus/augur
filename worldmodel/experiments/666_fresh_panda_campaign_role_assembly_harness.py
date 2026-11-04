from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.variable_scene_reasoning_contract import canonical


GATE2 = ROOT / "data/round-666-fresh-panda-heldout-collection-evidence.json"
POLICY = ROOT / "specs/round666_gate3_fresh_campaign_role_assembly_policy.json"
RETAINED_DATASET = ROOT / "data/round-665-panda-push-trajectories.npz"
FRESH_DATASET = ROOT / "data/round-666-fresh-heldout-trajectories.npz"
OLD_ROLES = ROOT / "data/round-665-panda-push-episode-role-commitment.json"
OLD_TYPED = ROOT / "data/round-665-panda-push-typed-transition-manifest.json"
OLD_TYPED_DIR = ROOT / "data/round665-panda-push-typed"
MANIFEST = ROOT / "data/round-666-fresh-panda-campaign-role-manifest.json"
FRESH_INPUTS = ROOT / "data/round666-fresh-campaign/fresh_heldout_inputs.npz"

GATE2_ID = "5e3a863083cee7f3e4cc90caa01e1b593286ba707daf7b988d0a471b4ab7d46b"
POLICY_SHA = "157307366e12a751031260130edafff67fe6b468522ce792a845ffda00d9d592"
RECEIPT_ID = "bd9f4a201447e9dc359a76fa3f6575c9907b1df22729e575dc1e4f3a2c4878ed"
FRESH_INPUTS_SHA = "0afcc7f7e386fe37ed94bc90b8ab80ddba4df6c70fc98bd384375affee6fca67"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    source_inputs = (
        GATE2,
        POLICY,
        RETAINED_DATASET,
        FRESH_DATASET,
        OLD_ROLES,
        OLD_TYPED,
        MANIFEST,
        FRESH_INPUTS,
    )
    before = {str(path): sha256(path) for path in source_inputs}
    result = json.loads(MANIFEST.read_text(encoding="utf-8"))
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("gate2_evidence_identity_is_exact", result["gate2_evidence_identity"] == GATE2_ID)
    check("frozen_role_policy_is_exact", result["policy_sha256"] == POLICY_SHA and sha256(POLICY) == POLICY_SHA)
    check("fresh_campaign_receipt_is_exact", result["fresh_campaign_role_receipt_id"] == RECEIPT_ID)
    unsigned = dict(result)
    stored_receipt = unsigned.pop("fresh_campaign_role_receipt_id")
    check("complete_manifest_is_content_addressed", stored_receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    check("role_counts_are_exact", result["role_counts"] == {"train": 192, "calibration": 48, "heldout": 48, "stress": 32})
    check("training_role_is_retained", result["role_sources"]["train"] == "retained")
    check("calibration_uses_previously_unopened_role", result["role_sources"]["calibration"] == "retained previously-unopened heldout")
    check("heldout_uses_only_fresh_seed_range", result["role_sources"]["heldout"] == "fresh seeds 666000-666047")
    check("stress_role_is_retained", result["role_sources"]["stress"] == "retained")
    check("contaminated_calibration_is_excluded", result["excluded_contaminated_calibration_role_id_sha256"] == "e199108168f3d47e97645e9959cc4d3208d5574f4f48e9cb534432ecc00d4bcb")
    check("three_target_commitments_are_exact", result["target_commitments"] == {"calibration": "a3edad87212ca1b0b6095b0df7b4d914059d36a17f7972498bf5a4ef0243d3d3", "heldout": "bad69c6219cab5b1b10f723d7d8f15618763c234faef6692df6626aa1888a4bf", "stress": "3e6ef11c97115a3006f188553d496b1754a9720d5f04b1476c349bba5e3c7cd4"})
    check("fresh_heldout_inputs_are_content_addressed", result["fresh_heldout_inputs"]["sha256"] == FRESH_INPUTS_SHA and sha256(FRESH_INPUTS) == FRESH_INPUTS_SHA)
    check("all_protected_targets_remain_closed", not result["calibration_targets_opened"] and not result["heldout_targets_opened"] and not result["stress_targets_opened"])
    check("no_training_or_inference_claim_is_made", not result["training_executed"] and result["status"] == "fresh_disjoint_campaign_roles_committed_targets_sealed")
    check("no_hardware_or_deployment_authority_is_claimed", not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])

    with tempfile.TemporaryDirectory(prefix="wm666-g3-") as temporary:
        temp_root = Path(temporary)
        output_dir = temp_root / "typed"
        output = temp_root / "manifest.json"
        run = subprocess.run(
            [
                sys.executable,
                str(ROOT / "assemble_fresh_panda_campaign_roles.py"),
                "--output-dir",
                str(output_dir),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        check(
            "full_reassembly_is_byte_identical_and_sources_immutable",
            run.returncode == 0
            and output.read_bytes() == MANIFEST.read_bytes()
            and (output_dir / "fresh_heldout_inputs.npz").read_bytes() == FRESH_INPUTS.read_bytes()
            and before == {str(path): sha256(path) for path in source_inputs},
        )

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round666.fresh-panda-campaign-role-assembly-evidence.v1",
        "round": 666,
        "gate": 3,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate2_evidence_identity": GATE2_ID,
        "fresh_campaign_role_receipt_id": RECEIPT_ID,
        "calibration_targets_opened": False,
        "heldout_targets_opened": False,
        "stress_targets_opened": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    evidence_path = ROOT / "data/round-666-fresh-panda-campaign-role-assembly-evidence.json"
    evidence_path.write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
