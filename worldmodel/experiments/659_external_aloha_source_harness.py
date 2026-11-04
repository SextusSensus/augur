from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_aloha_source import ExternalAlohaSourceError, verify_external_aloha_source
from src.variable_scene_reasoning_contract import canonical

PREDECESSOR = ROOT / "data/round-658-packaging-regression-seal-evidence.json"
CONTRACT = ROOT / "specs/round659_gate1_external_aloha_source_contract.json"
CACHE = ROOT / "data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"


def build(predecessor=PREDECESSOR, contract=CONTRACT, cache=CACHE):
    return verify_external_aloha_source(predecessor, contract, cache)


def refused(fn) -> bool:
    try:
        fn()
        return False
    except (ExternalAlohaSourceError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    contract_files = list(json.loads(CONTRACT.read_text())["required_files"])
    inputs = (PREDECESSOR, CONTRACT) + tuple(CACHE / name for name in contract_files)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks = []

    def check(name, passed):
        checks.append({"name": name, "passed": bool(passed)})

    check("round658_seal_is_exact_and_self_verified", result["round_658_predecessor_seal_identity"] == "ea099195af14bbab682969a4a149fb78eecab8b59803e7b9e779bfa72fd51a40")
    check("publisher_dataset_and_immutable_revision_are_exact", result["dataset_id"] == "lerobot/aloha_sim_transfer_cube_scripted" and result["revision"] == "c5467ba9059e4c65f27775ced212076980a173fb")
    check("publisher_apache_license_is_content_bound", result["license"] == "apache-2.0")
    check("six_publisher_files_and_all_bytes_are_verified", result["publisher_file_count"] == 6 and result["publisher_bytes_verified"] == 2718636 and all(len(row["sha256"]) == 64 for row in result["publisher_file_certificates"]))
    check("structured_state_and_action_dimensions_are_fourteen", result["state_dimension"] == result["action_dimension"] == 14)
    check("publisher_episode_frame_and_timing_totals_are_bound", result["episode_count"] == 50 and result["frame_count"] == 20000 and result["fps"] == 50)
    check("no_video_file_was_downloaded_or_processed", result["video_files_downloaded"] == 0 and not result["visual_processing_performed"])
    check("simulated_native_coordinate_claim_boundary_is_explicit", result["external_simulated_robotics_data"] and not result["real_robot_data"] and not result["si_units_declared"] and not result["object_state_available_nonvisually"])
    unsigned = dict(result); receipt = unsigned.pop("external_aloha_source_receipt_id")
    check("complete_source_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm659-g1-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "verify_external_aloha_source.py"), "--predecessor", str(PREDECESSOR), "--contract", str(CONTRACT), "--cache-root", str(CACHE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_remain_immutable", run.returncode == 0 and cli.get("external_aloha_source_receipt_id") == receipt == build()["external_aloha_source_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_contract = json.loads(CONTRACT.read_text()); bad_contract["source"]["revision"] = "0" * 40
        bad_contract_path = directory / "bad-contract.json"; bad_contract_path.write_bytes(canonical(bad_contract))
        check("publisher_revision_and_contract_substitution_fail_closed", refused(lambda: build(contract=bad_contract_path)))
        bad_cache = directory / "cache"; shutil.copytree(CACHE, bad_cache)
        data_path = bad_cache / "data/chunk-000/file-000.parquet"; data_path.write_bytes(data_path.read_bytes()[:-1] + b"0")
        check("tabular_data_byte_substitution_fails_closed", refused(lambda: build(cache=bad_cache)))
        shutil.rmtree(bad_cache); shutil.copytree(CACHE, bad_cache)
        info_path = bad_cache / "meta/info.json"; info = json.loads(info_path.read_text()); info["total_frames"] = 19999; info_path.write_bytes(canonical(info))
        check("publisher_metadata_substitution_fails_closed", refused(lambda: build(cache=bad_cache)))
        shutil.rmtree(bad_cache); shutil.copytree(CACHE, bad_cache)
        readme = bad_cache / "README.md"; readme.write_text(readme.read_text().replace("license: apache-2.0", "license: unknown"))
        check("license_declaration_substitution_fails_closed", refused(lambda: build(cache=bad_cache)))
        shutil.rmtree(bad_cache); shutil.copytree(CACHE, bad_cache)
        visual = bad_cache / "videos/observation.images.top/chunk-000/file-000.mp4"; visual.parent.mkdir(parents=True); visual.write_bytes(b"forbidden")
        check("downloaded_visual_asset_fails_nonvisual_contract", refused(lambda: build(cache=bad_cache)))
    check("gate1_executes_no_training_dispatch_or_physical_authority", not result["training_executed"] and not result["training_authorized"] and not result["hardware_dispatch_performed"] and not result["safety_approval_received"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round659.external-aloha-source-evidence.v1","round":659,"gate":1,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_658_predecessor_seal_identity":result["round_658_predecessor_seal_identity"],"external_aloha_source_receipt_id":receipt,"dataset_id":result["dataset_id"],"revision":result["revision"],"license":result["license"],"publisher_file_count":result["publisher_file_count"],"publisher_bytes_verified":result["publisher_bytes_verified"],"episode_count":result["episode_count"],"frame_count":result["frame_count"],"state_dimension":14,"action_dimension":14,"external_simulated_robotics_data":True,"real_robot_data":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-659-external-aloha-source-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-659-external-aloha-source-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
