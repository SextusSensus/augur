from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.shared_typed_transition_tensorization import (
    SharedTypedTransitionTensorizationError,
    tensorize_shared_typed_transitions,
)
from src.variable_scene_reasoning_contract import canonical

G3E = ROOT / "data/round-661-droid-task-role-commitment-evidence.json"
G3C = ROOT / "data/round-661-droid-task-role-commitment.json"
G1E = ROOT / "data/round-661-external-droid-source-evidence.json"
G2P = ROOT / "specs/round661_gate2_droid_semantic_trajectory_audit_policy.json"
G3P = ROOT / "specs/round661_gate3_droid_task_role_commitment_policy.json"
R659S = ROOT / "data/round-659-packaging-regression-seal-evidence.json"
R659T = ROOT / "data/round-659-external-aloha-tensorization-evidence.json"
R659P = ROOT / "data/round-659-external-aloha-episode-split-certificate.json"
POLICY = ROOT / "specs/round661_gate4_shared_typed_transition_tensorization_policy.json"
ALOHA = ROOT / "data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"
DROID = ROOT / "data/external-cache/lerobot-droid-100-87301a2"
BUNDLE = ROOT / "data/round-661-shared-typed-transition-tensors"


def build(bundle: Path = BUNDLE, gate3: Path = G3E, policy: Path = POLICY):
    return tensorize_shared_typed_transitions(gate3, G3C, G1E, G2P, G3P, R659S, R659T, R659P, policy, ALOHA, DROID, bundle)


def refused(function) -> bool:
    try:
        function()
        return False
    except (SharedTypedTransitionTensorizationError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    import numpy as np
    import pyarrow.parquet as pq

    inputs = [G3E, G3C, G1E, G2P, G3P, R659S, R659T, R659P, POLICY, ALOHA / "data/chunk-000/file-000.parquet", DROID / "data/chunk-000/file-000.parquet"]
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("round659_seal_and_round661_gate3_lineage_are_exact", result["round659_seal_identity"] == "d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e" and result["gate3_evidence_identity"] == "0d2c2ecaa76be32160a03f09fa54dbcc6d4385b94b6646baf6aa7d5ce91e5a93")
    check("both_publisher_data_shards_are_content_reverified", hashlib.sha256((ALOHA / "data/chunk-000/file-000.parquet").read_bytes()).hexdigest() == "4c74dc47dd06f33105116031d9024abaa1080847dbff99629be01a2d6367e441" and hashlib.sha256((DROID / "data/chunk-000/file-000.parquet").read_bytes()).hexdigest() == "8ce5831e998d9e9b1d743fe42f91dbb654e4172069354de50aa0de874b3bebc8")
    check("five_role_row_counts_match_frozen_commitments", result["role_row_counts"] == {"aloha_source_train":13965,"droid_target_train":9831,"droid_calibration":2826,"droid_heldout_task_test":2509,"droid_stress":16946} and result["total_transition_rows"] == 46077)
    layout = result["shared_layout"]
    check("shared_padded_input_target_and_metadata_shapes_are_exact", layout["input_values"]["shape"] == [None,28] and layout["target_residual"]["shape"] == [None,14] and layout["metadata"]["shape"] == [None,3])
    aloha_desc = np.load(BUNDLE / "aloha-input-descriptor.npy", allow_pickle=False); droid_desc = np.load(BUNDLE / "droid-input-descriptor.npy", allow_pickle=False)
    check("typed_descriptors_keep_unlike_coordinate_semantics_distinct", result["unlike_coordinates_have_distinct_semantic_ids"] and set(aloha_desc[:,2]) - {0} == {1,2,3,4} and set(droid_desc[:,2]) - {0} == {5,6,7,8,9,10})
    check("validity_masks_cover_native_coordinates_and_mask_padding", int(aloha_desc[:,0].sum()) == 28 and int(droid_desc[:,0].sum()) == 14 and np.all(droid_desc[7:14] == 0) and np.all(droid_desc[21:28] == 0) and result["padding_masked"])
    all_rows = [row for rows in result["descriptor_artifacts"].values() for row in rows] + [row for rows in result["role_artifacts"].values() for row in rows]
    check("sixteen_artifacts_fit_the_frozen_resource_bound", result["artifact_count"] == len(all_rows) == 16 and result["bundle_bytes"] == sum(row["bytes"] for row in all_rows) < 12000000)
    check("every_artifact_hash_shape_and_dtype_matches_disk", all((BUNDLE / row["file"]).stat().st_size == row["bytes"] and hashlib.sha256((BUNDLE / row["file"]).read_bytes()).hexdigest() == row["sha256"] and list(np.load(BUNDLE / row["file"], allow_pickle=False).shape) == row["shape"] and str(np.load(BUNDLE / row["file"], allow_pickle=False).dtype) == row["dtype"] for row in all_rows))
    aloha_state = pq.read_table(ALOHA / "data/chunk-000/file-000.parquet", columns=["observation.state"])["observation.state"].to_pylist()
    aloha_meta = np.load(BUNDLE / "aloha-source-train-metadata.npy", allow_pickle=False); aloha_y = np.load(BUNDLE / "aloha-source-train-target-residual.npy", allow_pickle=False)
    _, ae, af = map(int, aloha_meta[123]); abase = ae * 400 + af
    check("aloha_targets_are_exact_same_episode_native_residuals", np.allclose(aloha_y[123], np.asarray(aloha_state[abase+1],dtype=np.float32)-np.asarray(aloha_state[abase],dtype=np.float32),rtol=0,atol=1e-7))
    droid_state = pq.read_table(DROID / "data/chunk-000/file-000.parquet", columns=["observation.state","episode_index","frame_index"]).to_pylist()
    dmeta = np.load(BUNDLE / "droid-target-train-metadata.npy", allow_pickle=False); dy = np.load(BUNDLE / "droid-target-train-target-residual.npy", allow_pickle=False)
    de, df = map(int, dmeta[321][1:]); row = next(i for i,value in enumerate(droid_state) if value["episode_index"] == de and value["frame_index"] == df); expected=np.asarray(droid_state[row+1]["observation.state"],dtype=np.float64)-np.asarray(droid_state[row]["observation.state"],dtype=np.float64)
    for index in range(3,6): expected[index]=math.atan2(math.sin(expected[index]),math.cos(expected[index]))
    check("droid_targets_use_exact_linear_and_wrapped_euler_residuals", np.allclose(dy[321,:7],expected.astype(np.float32),rtol=0,atol=1e-7) and np.all(dy[321,7:] == 0) and result["droid_euler_targets_wrap_aware"])
    check("all_droid_role_input_commitments_are_reverified", result["droid_role_input_commitments_reverified"])
    forbidden = {"droid-calibration-target-residual.npy","droid-heldout-task-test-target-residual.npy","droid-stress-target-residual.npy","test-metrics.json"}
    check("calibration_heldout_and_stress_targets_are_not_emitted", not any((BUNDLE / name).exists() for name in forbidden) and not result["droid_calibration_target_emitted"] and not result["droid_heldout_task_test_target_emitted"] and not result["droid_stress_target_emitted"])
    unsigned = dict(result); receipt = unsigned.pop("shared_typed_tensorization_receipt_id")
    check("complete_shared_tensorization_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm661-g4-") as temporary:
        directory = Path(temporary); bundle = directory / "bundle"; output = directory / "result.json"
        command = [sys.executable,str(ROOT / "tensorize_shared_typed_transitions.py"),"--bundle-root",str(bundle),"--output",str(output)]
        run = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=60); cli=json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("zero_code_cli_is_byte_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("shared_typed_tensorization_receipt_id") == receipt and {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in bundle.iterdir()} == {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in BUNDLE.iterdir()} and before == {path:hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate3=json.loads(G3E.read_text(encoding="utf-8"));bad_gate3["test_open_count"]=1;bad_gate3_path=directory/"bad-gate3.json";bad_gate3_path.write_bytes(canonical(bad_gate3))
        forbidden_bundle=directory/"forbidden";forbidden_bundle.mkdir();(forbidden_bundle/"droid-heldout-task-test-target-residual.npy").write_bytes(b"forbidden")
        check("stale_predecessor_and_preexisting_forbidden_target_fail_closed", refused(lambda:build(bundle=directory/"unused",gate3=bad_gate3_path)) and refused(lambda:build(bundle=forbidden_bundle)))
    check("tensorization_performs_no_normalization_visual_inference_training_or_authority", not result["normalization_executed"] and not result["visual_features_used"] and not result["test_targets_opened"] and not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])

    passed=sum(bool(row["passed"]) for row in checks)
    evidence={"schema":"worldmodel.round661.shared-typed-transition-tensorization-evidence.v1","round":661,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate3_evidence_identity":result["gate3_evidence_identity"],"shared_typed_tensorization_receipt_id":receipt,"role_row_counts":result["role_row_counts"],"total_transition_rows":46077,"artifact_count":16,"bundle_bytes":result["bundle_bytes"],"input_dimension":28,"target_dimension":14,"unlike_coordinates_have_distinct_semantic_ids":True,"droid_euler_targets_wrap_aware":True,"droid_calibration_target_emitted":False,"droid_heldout_task_test_target_emitted":False,"droid_stress_target_emitted":False,"test_targets_opened":False,"normalization_executed":False,"inference_executed":False,"training_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT/"data/round-661-shared-typed-transition-tensorization-certificate.json").write_bytes(canonical(result));(ROOT/"data/round-661-shared-typed-transition-tensorization-evidence.json").write_bytes(canonical(evidence))
    assert len(checks)==16,len(checks);assert passed==16,json.dumps(evidence,indent=2)
    print(json.dumps(evidence,indent=2));return 0


if __name__ == "__main__": raise SystemExit(main())
