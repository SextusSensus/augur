#!/usr/bin/env python3
"""Gate-1 causal-pair topology, hidden-target, lifecycle, and tamper audit."""
from __future__ import annotations
import argparse, copy, hashlib, json, shutil, sys, tempfile
from pathlib import Path
from typing import Any, Callable
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.body_conditioned_causal_episode_manifest import build_causal_episode_manifest, inspect_causal_episode_manifest, validate_causal_episode_manifest
from src.contracts import ContractValidationError
SOURCE = ROOT / "examples/round638_causal_episode_manifest/manifest.json"
PACKAGE = ROOT / "packages/round-638-causal-episode-manifest"

def refused(fn: Callable[[], Any]) -> bool:
    try: fn()
    except (ContractValidationError, KeyError, TypeError, ValueError): return True
    return False

def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path); args = parser.parse_args()
    current = inspect_causal_episode_manifest(PACKAGE); manifest = current["manifest"]; summary = current["summary"]
    controls: dict[str, bool] = {}
    mutations: dict[str, dict[str, Any]] = {}
    missing = copy.deepcopy(manifest); missing["cases"].pop(); mutations["case_omission_refused"] = missing
    duplicate = copy.deepcopy(manifest); duplicate["cases"][1]["case_id"] = duplicate["cases"][0]["case_id"]; mutations["case_duplication_refused"] = duplicate
    pair = copy.deepcopy(manifest); pair["cases"][0]["paired_case_id"] = pair["cases"][2]["case_id"]; mutations["cross_group_pair_refused"] = pair
    history = copy.deepcopy(manifest); history["cases"][0]["shared_history_receipt"] = "a" * 64; mutations["shared_history_mismatch_refused"] = history
    action = copy.deepcopy(manifest); action["cases"][1]["action_sequence_receipt"] = action["cases"][0]["action_sequence_receipt"]; mutations["duplicate_action_refused"] = action
    horizons = copy.deepcopy(manifest); horizons["horizons"] = [1, 8]; mutations["horizon_omission_refused"] = horizons
    target = copy.deepcopy(manifest); target["cases"][0]["target_commitments"].pop("8"); mutations["target_commitment_omission_refused"] = target
    overlap = copy.deepcopy(manifest); [c.update(role="test") for c in overlap["cases"] if c["causal_group_id"] == "arm-contact-cal"]; mutations["lifecycle_coverage_refused"] = overlap
    authority = copy.deepcopy(manifest); authority["authority"]["training_permitted"] = True; mutations["training_authority_refused"] = authority
    predecessor = copy.deepcopy(manifest); predecessor["predecessor_evidence_identity"] = "0" * 64; mutations["predecessor_substitution_refused"] = predecessor
    for name, value in mutations.items(): controls[name] = refused(lambda value=value: validate_causal_episode_manifest(value))
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="round638-causal-") as directory:
        temp = Path(directory); a = temp / "a"; b = temp / "b"
        build_causal_episode_manifest(SOURCE, a); build_causal_episode_manifest(SOURCE, b)
        names = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
        deterministic = all((a/n).read_bytes() == (b/n).read_bytes() == (PACKAGE/n).read_bytes() for n in names)
        damaged = temp / "damaged"; shutil.copytree(PACKAGE, damaged); (damaged/"summary.json").write_bytes(b"bad")
        controls["package_tamper_refused"] = refused(lambda: inspect_causal_episode_manifest(damaged))
        relocated = temp / "deep" / "relocated"; relocated.parent.mkdir(parents=True); shutil.copytree(PACKAGE, relocated)
        controls["relocation_verified"] = inspect_causal_episode_manifest(relocated)["summary"] == summary
    checks = {
        "exact_eight_cases": summary["case_count"] == 8,
        "four_complete_causal_pairs": summary["causal_pair_count"] == 4,
        "disjoint_calibration_test_counts": summary["calibration_case_count"] == 4 and summary["test_case_count"] == 4,
        "three_required_horizons": summary["horizons"] == [1, 4, 8],
        "all_twenty_four_targets_committed": summary["hidden_target_commitment_count"] == 24,
        "zero_target_bytes_disclosed": summary["target_bytes_in_package"] == 0 and not manifest["authority"]["targets_disclosed"],
        "pair_topology_attacks_refused": all(controls[k] for k in ("case_omission_refused", "case_duplication_refused", "cross_group_pair_refused", "shared_history_mismatch_refused", "duplicate_action_refused")),
        "horizon_and_target_attacks_refused": controls["horizon_omission_refused"] and controls["target_commitment_omission_refused"],
        "lifecycle_attack_refused": controls["lifecycle_coverage_refused"],
        "predecessor_substitution_refused": controls["predecessor_substitution_refused"],
        "training_authority_refused": controls["training_authority_refused"],
        "package_tamper_refused": controls["package_tamper_refused"],
        "byte_deterministic_package": deterministic,
        "deep_relocation_verified": controls["relocation_verified"],
        "development_fixture_only": summary["fixture_only"],
        "no_external_training_hardware_deployment_authority": not any(summary[k] for k in ("actual_external_evaluation_performed", "actual_training_executed", "hardware_dispatch_performed", "deployment_approved", "physical_execution_authorized")),
    }
    if not all(checks.values()): raise AssertionError({k:v for k,v in checks.items() if not v})
    result = {"schema":"worldmodel.round638.causal-episode-manifest-evidence.v1","status":"pass","seal_gate":1,"seal_gate_closed":True,"manifest_identity":summary["manifest_identity"],"case_count":8,"causal_pair_count":4,"horizons":[1,4,8],"hidden_target_commitment_count":24,"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_external_evaluation_performed":False,"actual_training_executed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["evidence_identity"] = hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output: args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(text)
    else: print(text, end="")
    return 0

if __name__ == "__main__": raise SystemExit(main())
