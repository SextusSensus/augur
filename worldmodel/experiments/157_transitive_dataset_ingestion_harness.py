"""Round 157: transitive, portable dataset dependency ingestion Gauntlet."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from materialize_round156_independent_canonical_fixture import ROLES, materialize

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "readiness.py"
EVIDENCE = ROOT / "data" / "round-157-transitive-dataset-ingestion.json"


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
    result = subprocess.run([sys.executable, str(CLI), *(str(value) for value in args)], cwd=cwd, text=True, capture_output=True, timeout=30)
    assert result.returncode == expected, result.stdout + result.stderr
    return json.loads(result.stdout if expected == 0 else result.stderr)


def create_args(project: Path, inputs: dict[str, Path]) -> list[object]:
    args: list[object] = ["create", "--project-dir", project, "--name", "portable-canonical", "--owner", "portable fixture operator", "--purpose", "Preserve canonical training inputs without their source directory"]
    for key, path in inputs.items():args.extend(("--" + key.replace("_", "-"), path))
    return args


def tree_bytes(root: Path) -> dict[str, bytes]:
    return {str(path.relative_to(root)).replace("\\", "/"): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def main() -> int:
    cases: list[Case] = []
    with tempfile.TemporaryDirectory(prefix="worldmodel-round157-") as raw:
        temporary = Path(raw).resolve()
        source = temporary / "source";inputs = materialize(source)
        manifest = load(inputs["record_derived_dataset_manifest"])
        assert manifest["schema_version"] == "worldmodel-recursive-dataset-manifest/1.1"
        assert {item["role"] for item in manifest["artifacts"]} == set(ROLES)
        assert all(not Path(item["path"]).is_absolute() and sha(source / item["path"]) == item["sha256"] for item in manifest["artifacts"])
        cases.append(Case("portable_manifest_contract", True, {"schema": manifest["schema_version"], "role_dependencies": len(manifest["artifacts"]), "all_paths_relative": True, "all_hashes_verified": True}))

        project = temporary / "operator-project"
        created = run(*create_args(project, inputs), cwd=temporary)
        assert created["inputs_ingested"] == 4 and created["dataset_dependencies_ingested"] == 3 and created["manifests_rewritten"] == 2
        ingested_manifest_path = project / "inputs" / "record_derived_dataset_manifest.json";ingested_manifest = load(ingested_manifest_path)
        ingested_policy = load(project / "inputs" / "envelope_policy_manifest.json")
        assert all(item["path"] == f"dataset_artifacts/{item['role']}.jsonl" for item in ingested_manifest["artifacts"])
        assert ingested_policy["lineage"]["record_derived_dataset_manifest"] == sha(ingested_manifest_path)
        assert all((project / "inputs" / item["path"]).read_bytes() == (source / next(original["path"] for original in manifest["artifacts"] if original["role"] == item["role"])).read_bytes() for item in ingested_manifest["artifacts"])
        cases.append(Case("transitive_ingestion", True, {"top_level_inputs": 4, "record_dependencies": 3, "manifests_rewritten": 2, "lineage_rebound": True, "record_bytes_preserved": True}))

        shutil.rmtree(source)
        assert not source.exists()
        relocated = temporary / "relocated-project";project.rename(relocated);project = relocated
        validated = run("validate", "--project", project / "project.json", cwd=temporary)
        resolved = run("resolve", "--project", project / "project.json", cwd=temporary)
        inspected = run("inspect", "--package", project / "packages" / "readiness-v0_1", cwd=temporary)
        assert validated["readiness_id"] == resolved["readiness_id"] == inspected["readiness_id"]
        cases.append(Case("source_independent_relocated_lifecycle", True, {"source_directory_removed": True, "project_relocated": True, "readiness_id": inspected["readiness_id"], "training_calls": 0}))

        source_b = temporary / "different-source-location";inputs_b = materialize(source_b);project_b = temporary / "operator-project-b"
        created_b = run(*create_args(project_b, inputs_b), cwd=temporary);assert created_b["dataset_dependencies_ingested"] == 3
        assert tree_bytes(project / "inputs") == tree_bytes(project_b / "inputs")
        resolved_b = run("resolve", "--project", project_b / "project.json", cwd=temporary)
        assert resolved_b["readiness_id"] == inspected["readiness_id"]
        assert tree_bytes(project / "packages" / "readiness-v0_1") == tree_bytes(project_b / "packages" / "readiness-v0_1")
        cases.append(Case("path_independent_reproduction", True, {"source_locations": 2, "byte_identical_ingested_inputs": True, "byte_identical_packages": True, "stable_identity": True}))

        tamper_source = temporary / "tamper-source";tamper_inputs = materialize(tamper_source);tamper_project = temporary / "tamper-project"
        run(*create_args(tamper_project, tamper_inputs), cwd=temporary)
        target = tamper_project / "inputs" / "dataset_artifacts" / "fit_observational.jsonl";target.write_bytes(target.read_bytes() + b"{}\n")
        tamper_error = run("validate", "--project", tamper_project / "project.json", cwd=temporary, expected=2)
        assert "dependency integrity failure" in tamper_error["error"]
        cases.append(Case("post_ingestion_integrity", True, {"record_tamper_rejected": True, "manifest_only_validation": False}))

        refusal_mutations = [
            ("absolute_path", lambda d:d["artifacts"][0].__setitem__("path", str((temporary / "absolute.jsonl").resolve()))),
            ("parent_traversal", lambda d:d["artifacts"][0].__setitem__("path", "../outside.jsonl")),
            ("missing_file", lambda d:d["artifacts"][0].__setitem__("path", "missing.jsonl")),
            ("hash_mismatch", lambda d:d["artifacts"][0].__setitem__("sha256", "0" * 64)),
            ("duplicate_role", lambda d:d["artifacts"][1].__setitem__("role", d["artifacts"][0]["role"])),
            ("incomplete_roles", lambda d:d["artifacts"].pop()),
        ]
        refused = []
        for index, (name, mutation) in enumerate(refusal_mutations):
            bad_source = temporary / f"bad-source-{index}";bad_inputs = materialize(bad_source);bad_manifest_path = bad_inputs["record_derived_dataset_manifest"]
            bad_manifest = load(bad_manifest_path);mutation(bad_manifest);bad_manifest_path.write_text(json.dumps(bad_manifest))
            result = run(*create_args(temporary / f"bad-project-{index}", bad_inputs), cwd=temporary, expected=2)
            assert result["ok"] is False and not (temporary / f"bad-project-{index}").exists();refused.append(name)
        cases.append(Case("dependency_refusal_matrix", True, {"refusals": refused, "projects_created": 0}))

        lineage_source = temporary / "lineage-source";lineage_inputs = materialize(lineage_source);policy_path = lineage_inputs["envelope_policy_manifest"]
        bad_policy = load(policy_path);bad_policy["lineage"]["record_derived_dataset_manifest"] = "f" * 64;policy_path.write_text(json.dumps(bad_policy))
        lineage_error = run(*create_args(temporary / "lineage-project", lineage_inputs), cwd=temporary, expected=2)
        assert "lineage does not match" in lineage_error["error"] and not (temporary / "lineage-project").exists()
        cases.append(Case("pre_ingestion_lineage_refusal", True, {"mismatched_source_policy_rejected": True, "project_created": False}))

        status = inspected["status"]
        assert status["training_recipe_ready"] and not any(status[key] for key in ("training_launch_enabled", "trained", "evaluated", "simulation_eligible", "hardware_approved"))
        help_text = subprocess.run([sys.executable, str(CLI), "--help"], text=True, capture_output=True, timeout=30).stdout
        assert "train" not in help_text
        cases.append(Case("authority_boundary", True, {"training_command_present": False, "training_calls": 0, "trained": False, "simulation_eligible": False, "hardware_approved": False}))

    passed = sum(case.passed for case in cases)
    payload = {
        "schema_version": "worldmodel-round157-evidence/1.0", "round": 157, "title": "Transitive portable dataset ingestion",
        "passed": passed == len(cases), "gates_passed": passed, "gates_total": len(cases), "training_calls": 0, "project_complete": False,
        "accepted_claim": "portable path-bearing dataset dependencies are safely ingested, lineage-bound, relocation-stable, and source-independent" if passed == len(cases) else "no transitive dataset portability authority",
        "cases": [asdict(case) for case in cases],
        "limits": ["three small JSONL artifacts, not large-corpus streaming copy", "record semantics are not re-derived by create", "no independently collected robot data", "no training, predictive evaluation, simulation eligibility, or hardware approval"],
    }
    EVIDENCE.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n");print(json.dumps(payload, indent=2, sort_keys=True));return 0 if payload["passed"] else 1


if __name__ == "__main__":raise SystemExit(main())
