"""Round 156: independently authored canonical-input readiness Gauntlet."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from materialize_round156_independent_canonical_fixture import DEFAULT_OUTPUT, ROLES, materialize

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "readiness.py"
EVIDENCE = ROOT / "data" / "round-156-independent-canonical-expressivity.json"
REFERENCE_HASHES = {
    "40d092f299421a977ebc36aa86ff6bbff69c1678f0fa046da4f2c42af5ff5048",
    "313b906f2ed8833da20a7844ea390423301f3555ef6eadc8956f4a7f619e4327",
    "989f543c13abf59fdcfd2689459106185f99ffec7cdb31071aeb4f7e7d8d082b",
    "0cbca825817c27dcedfd57abe36996556fbaad81da82af6ddb37c98423efbff4",
}


@dataclass
class Case:
    name: str
    passed: bool
    evidence: dict


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def run(*args: object, cwd: Path, expected: int = 0) -> dict:
    result = subprocess.run([sys.executable, str(CLI), *(str(arg) for arg in args)], cwd=cwd, text=True, capture_output=True, timeout=30)
    assert result.returncode == expected, result.stdout + result.stderr
    return json.loads(result.stdout if expected == 0 else result.stderr)


def create_args(project: Path, artifacts: dict[str, Path]) -> list[object]:
    args: list[object] = ["create", "--project-dir", project, "--name", "independent-mini", "--owner", "canonical fixture operator", "--purpose", "Test new canonical physical inputs without training"]
    for key, value in artifacts.items():args.extend(("--" + key.replace("_", "-"), value))
    return args


def package_bytes(path: Path) -> dict[str, bytes]:
    return {item.name: item.read_bytes() for item in path.iterdir() if item.is_file()}


def mutate_artifact(source: Path, target: Path, mutation) -> Path:
    doc = load(source);mutation(doc);target.write_text(json.dumps(doc));return target


def main() -> int:
    cases: list[Case] = []
    materialized = materialize()
    source_hash_before = {str(path): sha(path) for path in (ROOT / "readiness.py", ROOT / "src" / "integrated_readiness.py")}
    with tempfile.TemporaryDirectory(prefix="worldmodel-round156-") as raw:
        temporary = Path(raw).resolve()
        copy_a = materialize(temporary / "fixture-a");copy_b = materialize(temporary / "fixture-b")
        names = sorted(path.name for path in (temporary / "fixture-a").iterdir())
        assert all((temporary / "fixture-a" / name).read_bytes() == (temporary / "fixture-b" / name).read_bytes() == (DEFAULT_OUTPUT / name).read_bytes() for name in names)
        cases.append(Case("independent_fixture_reproduction", True, {"files": len(names), "fresh_copies": 2, "byte_identical": True}))

        fixture_hashes = {sha(path) for path in materialized.values()}
        plan, dataset, policy, embodiment = (load(materialized[key]) for key in ("resolved_recipe_plan", "record_derived_dataset_manifest", "envelope_policy_manifest", "embodiment_manifest"))
        assert not fixture_hashes & REFERENCE_HASHES
        assert plan["run_id"] != "5ab18327c029d46f" and dataset["dataset"]["id"] != "round152-record-derived-structured-physical"
        assert embodiment["embodiment"]["id"] != "reference-planar-pusher" and embodiment["embodiment"]["degrees_of_freedom"] == 3
        cases.append(Case("reference_independence", True, {"four_artifact_hashes_new": True, "new_recipe_run": True, "new_dataset_identity": True, "new_embodiment_identity": True}))

        rows = []
        per_role = {}
        for role in ROLES:
            path = DEFAULT_OUTPUT / f"{role}.jsonl";assert sha(path) == next(item["sha256"] for item in dataset["artifacts"] if item["role"] == role)
            role_rows = [json.loads(line) for line in path.read_text().splitlines()];per_role[role] = len(role_rows);rows.extend(role_rows)
            assert len(role_rows) == dataset["roles"][role] and all(row["role"] == role for row in role_rows)
        required = set(dataset["required_fields"])
        assert all(required <= set(row) and all(math.isfinite(float(value)) for key in ("robot_position_m", "object_position_m", "object_velocity_m_s", "action_vector_m_s") for value in row[key]) for row in rows)
        assert sum(row["contact_occurred"] for row in rows) == dataset["coverage"]["contact_records"]
        assert sum(not row["contact_occurred"] for row in rows) == dataset["coverage"]["noncontact_records"]
        assert sorted({row["branch_depth"] for row in rows}) == dataset["coverage"]["branch_depths"]
        cases.append(Case("record_level_manifest_audit", True, {"records": len(rows), "role_counts": per_role, "artifact_hashes_verified": 3, "contact_regimes": 2, "recursive_depths": 9}))

        project_a = temporary / "operator-a";run(*create_args(project_a, materialized), cwd=temporary)
        validated = run("validate", "--project", project_a / "project.json", cwd=temporary)
        resolved = run("resolve", "--project", project_a / "project.json", cwd=temporary)
        inspected = run("inspect", "--package", project_a / "packages" / "readiness-v0_1", cwd=temporary)
        assert validated["readiness_id"] == resolved["readiness_id"] == inspected["readiness_id"]
        assert inspected["learning_support"] == {"fit_records": 252, "calibration_records": 126, "deployment_supported_records": 378, "extreme_outcome_training_only_records": 0, "retain_extreme_outcomes": True, "values_clipped": 0, "labels_rewritten": 0}
        cases.append(Case("new_input_readiness_lifecycle", True, {"readiness_id": inspected["readiness_id"], "fit_records": 252, "calibration_records": 126, "extreme_outcomes": 0, "training_calls": 0}))

        project_b = temporary / "operator-b";run(*create_args(project_b, copy_a), cwd=temporary);run("resolve", "--project", project_b / "project.json", cwd=temporary)
        assert package_bytes(project_a / "packages" / "readiness-v0_1") == package_bytes(project_b / "packages" / "readiness-v0_1")
        cases.append(Case("new_input_package_reproduction", True, {"fresh_operator_projects": 2, "stable_identity": True, "byte_identical_packages": True}))

        mutations = [
            ("resolved_recipe_plan", lambda d:d["data_roles"].__setitem__("future_reserved_mechanisms", [])),
            ("record_derived_dataset_manifest", lambda d:d["roles"].__setitem__("calibration", 125)),
            ("envelope_policy_manifest", lambda d:d["counts"]["all"].__setitem__("deployment_supported", 377)),
            ("envelope_policy_manifest", lambda d:d["counts"]["all"].__setitem__("extreme_outcome_training_only", 1)),
            ("envelope_policy_manifest", lambda d:d["policy"].__setitem__("command_speed_limit_m_s", 0.7)),
            ("envelope_policy_manifest", lambda d:d["lineage"].__setitem__("record_derived_dataset_manifest", "0"*64)),
            ("embodiment_manifest", lambda d:d["action_interface"].__setitem__("control_mode", "joint_torque")),
            ("embodiment_manifest", lambda d:d["adapter"].__setitem__("contains_world_dynamics", True)),
        ]
        rejected = 0
        for index, (key, mutation) in enumerate(mutations):
            changed = materialize(temporary / f"mutation-source-{index}");mutate_artifact(changed[key], changed[key], mutation)
            project = temporary / f"rejected-{index}"
            creation = subprocess.run([sys.executable, str(CLI), *(str(arg) for arg in create_args(project, changed))], cwd=temporary, text=True, capture_output=True, timeout=30)
            if creation.returncode == 2:error = json.loads(creation.stderr)
            else:
                assert creation.returncode == 0, creation.stdout + creation.stderr
                error = run("validate", "--project", project / "project.json", cwd=temporary, expected=2)
            assert error["ok"] is False;rejected += 1
        cases.append(Case("semantic_refusal_matrix", True, {"mutations_rejected": rejected, "recipe": 1, "dataset": 1, "policy": 4, "embodiment": 2}))

        status = inspected["status"]
        assert status["training_recipe_ready"] and not any(status[key] for key in ("training_launch_enabled", "trained", "evaluated", "simulation_eligible", "hardware_approved"))
        assert source_hash_before == {str(path): sha(path) for path in (ROOT / "readiness.py", ROOT / "src" / "integrated_readiness.py")}
        cases.append(Case("authority_boundary", True, {"training_launch_enabled": False, "trained": False, "simulation_eligible": False, "hardware_approved": False, "operator_source_changes": 0}))

        reference = run("validate", "--project", ROOT / "configs" / "round154_integrated_training_readiness.json", cwd=temporary)
        assert reference["readiness_id"] == "7469c401e22dd29e"
        cases.append(Case("reference_regression", True, {"round154_readiness_id": reference["readiness_id"], "identity_unchanged": True}))

    passed = sum(case.passed for case in cases)
    payload = {
        "schema_version": "worldmodel-round156-evidence/1.0", "round": 156, "title": "Independent canonical-input contract expressivity",
        "passed": passed == len(cases), "gates_passed": passed, "gates_total": len(cases), "training_calls": 0, "project_complete": False,
        "accepted_claim": "a new record-backed canonical planar dataset, recipe, policy, and embodiment resolve without source edits or training" if passed == len(cases) else "no independent canonical-input readiness authority",
        "cases": [asdict(case) for case in cases],
        "limits": ["analytical generated fixture, not independently collected robot data", "canonical planar Cartesian action slice, not arbitrary action-space support", "three small role artifacts rather than a large-corpus portability test", "no model training, predictive evaluation, simulation eligibility, or hardware approval"],
    }
    EVIDENCE.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n");print(json.dumps(payload, indent=2, sort_keys=True));return 0 if payload["passed"] else 1


if __name__ == "__main__":raise SystemExit(main())
