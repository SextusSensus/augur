from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_aloha_insertion_tensorization import ExternalAlohaInsertionTensorizationError, tensorize_external_aloha_insertion_roles
from src.variable_scene_reasoning_contract import canonical

GATE3 = ROOT / "data/round-660-external-insertion-role-commitment-evidence.json"
ROLES = ROOT / "data/round-660-external-insertion-role-commitment-certificate.json"
SEAL = ROOT / "data/round-659-packaging-regression-seal-evidence.json"
POLICY = ROOT / "specs/round660_gate4_cross_task_tensorization_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-aloha-insertion-scripted-8ab660"
PACKAGE = ROOT / "examples/round659_external_aloha_training/package"


def build(bundle: Path, gate3: Path = GATE3, roles: Path = ROLES, seal: Path = SEAL, policy: Path = POLICY, cache: Path = CACHE, package: Path = PACKAGE):
    return tensorize_external_aloha_insertion_roles(gate3, roles, seal, policy, cache, package, bundle)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalAlohaInsertionTensorizationError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    shards = sorted((CACHE / "data/chunk-000").glob("*.parquet"))
    package_files = sorted(PACKAGE.glob("*"))
    inputs = [GATE3, ROLES, SEAL, POLICY, *shards, *package_files]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    bundle = ROOT / "build/round660-tensors"
    result = build(bundle)
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate3_evidence_and_role_commitment_receipt_are_exact", result["gate3_evidence_identity"] == "354143d828d59bd01361ec28777ac5d9c3845ca15c0587629c5ffd0925d47dc1" and result["cross_task_role_commitment_receipt_id"] == "ed7a53244ee60fc4102c28c7ee159465d42807c0b775cc2ff245bf05e93fc0fa")
    check("sealed_round659_package_and_model_are_the_only_zero_shot_model", result["round659_seal_identity"] == "d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e" and result["frozen_zero_shot_package_receipt_id"] == "5a7ba0d4981ad0d6c401224997af2390f41d71c08208df66d22d3dcaeadec6e9" and result["frozen_zero_shot_model_sha256"] == "f466acf27c3e7e25dc22aea954af6157df5161efe722980900a824efe792770f" and result["frozen_round659_package_is_only_zero_shot_model"])
    check("all_three_publisher_shards_are_reverified_at_tensorization", result["data_content_sha256"] == ["ca1ac794a57aedc45665c7406938790af55371f128dac91a5e2f117b082cc56e", "0515a20b6eb63ab586be69db89e049b3650a987872baa654f59ef72545fa2d6c", "351c78b99a4829ce3718aaf6ee91988f59c901071ed785ab0920cb597deb899f"])
    check("four_role_row_counts_match_frozen_commitment", result["role_row_counts"] == {"independent_calibration": 3990, "zero_shot_test": 7980, "adaptation_train": 4788, "adapted_test": 3192})
    check("input_target_and_metadata_dimensions_are_exact", result["input_dimension"] == 42 and result["target_dimension"] == 14 and result["metadata_dimension"] == 2)
    check("ten_artifacts_fit_the_frozen_resource_bound", result["artifact_count"] == 10 and result["bundle_bytes"] == 4004048 and result["bundle_bytes"] < 10000000)
    all_rows = [row for rows in result["artifact_certificates"].values() for row in rows]
    check("every_artifact_hash_shape_and_dtype_matches_disk", all((bundle / row["file"]).is_file() and hashlib.sha256((bundle / row["file"]).read_bytes()).hexdigest() == row["sha256"] and list(np.load(bundle / row["file"], allow_pickle=False).shape) == row["shape"] and str(np.load(bundle / row["file"], allow_pickle=False).dtype) == row["dtype"] for row in all_rows))
    calibration_x = np.load(bundle / "independent_calibration-input.npy", allow_pickle=False)
    check("action_minus_state_features_are_exact_float32_differences", np.array_equal(calibration_x[:, 28:42], calibration_x[:, 14:28] - calibration_x[:, 0:14]))
    import pyarrow as pa
    import pyarrow.parquet as pq
    source = pa.concat_tables([pq.read_table(path, columns=["observation.state"]) for path in shards])["observation.state"].to_pylist()
    semantics = True
    for role in ("independent_calibration", "adaptation_train"):
        x = np.load(bundle / f"{role}-input.npy", allow_pickle=False); y = np.load(bundle / f"{role}-target.npy", allow_pickle=False); metadata = np.load(bundle / f"{role}-metadata.npy", allow_pickle=False)
        for index in (0, len(metadata) // 2, len(metadata) - 1):
            episode, frame = map(int, metadata[index]); state = np.asarray(source[episode * 400 + frame], dtype=np.float32); next_state = np.asarray(source[episode * 400 + frame + 1], dtype=np.float32)
            semantics &= np.array_equal(x[index, :14], state) and np.array_equal(y[index], next_state - state) and frame < 399
    check("sampled_allowed_targets_are_same_episode_next_state_residuals", semantics)
    metadata_ok = True
    for role in result["role_row_counts"]:
        metadata = np.load(bundle / f"{role}-metadata.npy", allow_pickle=False)
        metadata_ok &= all((int(a[0]), int(a[1])) < (int(b[0]), int(b[1])) for a, b in zip(metadata[:-1], metadata[1:])) and int(metadata[:, 1].max()) == 398
    check("all_role_metadata_is_sorted_and_excludes_terminal_sources", metadata_ok)
    expected_inputs = {name: row["input_commitment_sha256"] for name, row in json.loads(ROLES.read_text(encoding="utf-8"))["role_certificates"].items()}
    check("all_input_commitments_are_reverified_while_both_test_targets_stay_sealed", result["role_input_commitment_sha256"] == expected_inputs and not result["zero_shot_test_target_artifact_emitted"] and not result["adapted_test_target_artifact_emitted"] and not result["zero_shot_test_targets_opened"] and not result["adapted_test_targets_opened"] and not (bundle / "zero_shot_test-target.npy").exists() and not (bundle / "adapted_test-target.npy").exists())
    unsigned = dict(result); receipt = unsigned.pop("cross_task_tensorization_receipt_id")
    check("complete_cross_task_tensorization_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm660-g4-") as temporary:
        directory = Path(temporary); first = directory / "one"; second = directory / "two"; r1 = build(first); r2 = build(second)
        same = all((first / row["file"]).read_bytes() == (second / row["file"]).read_bytes() for rows in r1["artifact_certificates"].values() for row in rows)
        output = directory / "cli.json"
        run = subprocess.run([sys.executable, str(ROOT / "tensorize_external_aloha_insertion_roles.py"), "--gate3-evidence", str(GATE3), "--role-certificate", str(ROLES), "--round659-seal", str(SEAL), "--policy", str(POLICY), "--cache-root", str(CACHE), "--package-root", str(PACKAGE), "--bundle-root", str(directory / "cli-bundle"), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_and_repeated_materialization_are_byte_deterministic", same and r1["cross_task_tensorization_receipt_id"] == r2["cross_task_tensorization_receipt_id"] == receipt and run.returncode == 0 and cli.get("cross_task_tensorization_receipt_id") == receipt and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate3 = json.loads(GATE3.read_text(encoding="utf-8")); bad_gate3["all_transition_count"] = 0; bad_gate3_path = directory / "bad-gate3.json"; bad_gate3_path.write_bytes(canonical(bad_gate3))
        bad_roles = json.loads(ROLES.read_text(encoding="utf-8")); bad_roles["target_values_emitted"] = True; bad_roles_path = directory / "bad-roles.json"; bad_roles_path.write_bytes(canonical(bad_roles))
        bad_policy = json.loads(POLICY.read_text(encoding="utf-8")); bad_policy["role_outputs"]["zero_shot_test"].append("target"); bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        check("stale_lineage_and_frozen_policy_mutations_fail_closed", refused(lambda: build(directory / "bad1", gate3=bad_gate3_path)) and refused(lambda: build(directory / "bad2", roles=bad_roles_path)) and refused(lambda: build(directory / "bad3", policy=bad_policy_path)))
        bad_cache = directory / "cache"; shutil.copytree(CACHE, bad_cache); path = bad_cache / "data/chunk-000/file-001.parquet"; path.write_bytes(path.read_bytes()[:-1] + b"0")
        bad_package = directory / "package"; shutil.copytree(PACKAGE, bad_package); model = bad_package / "model.safetensors"; model.write_bytes(model.read_bytes()[:-1] + b"0")
        check("publisher_or_frozen_model_substitution_fails_closed", refused(lambda: build(directory / "bad4", cache=bad_cache)) and refused(lambda: build(directory / "bad5", package=bad_package)))
        forbidden = directory / "forbidden"; forbidden.mkdir(); (forbidden / "zero_shot_test-target.npy").write_bytes(b"attack")
        check("forbidden_target_and_no_action_boundary_are_enforced", refused(lambda: build(forbidden)) and not result["normalization_fitted"] and not result["inference_executed"] and not result["training_executed"] and not result["visual_features_used"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round660.external-insertion-tensorization-evidence.v1", "round": 660, "gate": 4, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16,
        "gate3_evidence_identity": result["gate3_evidence_identity"], "cross_task_tensorization_receipt_id": receipt, "round659_seal_identity": result["round659_seal_identity"], "frozen_zero_shot_package_receipt_id": result["frozen_zero_shot_package_receipt_id"], "frozen_zero_shot_model_sha256": result["frozen_zero_shot_model_sha256"],
        "role_row_counts": result["role_row_counts"], "input_dimension": 42, "target_dimension": 14, "artifact_count": 10, "bundle_bytes": result["bundle_bytes"], "zero_shot_test_target_artifact_emitted": False, "adapted_test_target_artifact_emitted": False, "zero_shot_test_targets_opened": False, "adapted_test_targets_opened": False, "test_metrics_computed": False, "inference_executed": False, "training_executed": False, "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-660-external-insertion-tensorization-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-660-external-insertion-tensorization-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
