"""Round 155: operator-isolated, source-unmodified readiness pilot."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "readiness.py"
EVIDENCE = ROOT / "data" / "round-155-operator-isolated-readiness-pilot.json"
INPUTS = {
    "resolved_recipe_plan": ROOT / "packages" / "round-150-resolved-training-plan-v0_1" / "resolved_training_plan.json",
    "record_derived_dataset_manifest": ROOT / "data" / "round-152-record-derived-dataset-manifest.json",
    "envelope_policy_manifest": ROOT / "data" / "round-153-out-of-envelope-policy-manifest.json",
    "embodiment_manifest": ROOT / "examples" / "round151_recursive_onboarding" / "embodiment_manifest.json",
}
SOURCE_FILES = (ROOT / "readiness.py", ROOT / "src" / "integrated_readiness.py")


@dataclass
class Case:
    name: str
    passed: bool
    details: dict


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*args: object, cwd: Path, expected: int = 0) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        [sys.executable, str(CLI), *(str(arg) for arg in args)],
        cwd=cwd,
        text=True,
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == expected, result.stdout + result.stderr
    return result


def create_args(project_dir: Path, inputs: dict[str, Path] = INPUTS) -> list[object]:
    args: list[object] = [
        "create", "--project-dir", project_dir,
        "--name", "operator-pilot", "--owner", "independent operator fixture",
        "--purpose", "Prepare recursive physical reasoning without training",
    ]
    for key, path in inputs.items():
        args.extend(("--" + key.replace("_", "-"), path))
    return args


def package_bytes(path: Path) -> dict[str, bytes]:
    return {item.name: item.read_bytes() for item in path.iterdir() if item.is_file()}


def main() -> int:
    cases: list[Case] = []
    source_before = {str(path): sha(path) for path in SOURCE_FILES}
    with tempfile.TemporaryDirectory(prefix="worldmodel-operator-pilot-") as raw:
        external_root = Path(raw).resolve()

        help_result = run("--help", cwd=external_root)
        help_text = help_result.stdout
        commands = {"create", "validate", "resolve", "inspect"}
        assert all(command in help_text for command in commands) and "train" not in help_text
        cases.append(Case("guided_command_surface", True, {"commands": sorted(commands), "training_command_present": False}))

        project_a = external_root / "company-a"
        created_a = json.loads(run(*create_args(project_a), cwd=external_root).stdout)
        assert created_a["inputs_ingested"] == 4 and created_a["training_started"] is False
        project_doc = json.loads((project_a / "project.json").read_text())
        assert all(not Path(project_doc[key]["path"]).is_absolute() for key in INPUTS)
        assert all((project_a / project_doc[key]["path"]).read_bytes() == source.read_bytes() for key, source in INPUTS.items())
        cases.append(Case("automatic_input_ingestion", True, {"inputs_ingested": 4, "relative_project_paths": True, "manual_hash_entry_required": False}))

        relocated = external_root / "relocated-company-a"
        project_a.rename(relocated)
        project_path_a = relocated / "project.json"
        validated_a = json.loads(run("validate", "--project", project_path_a, cwd=external_root).stdout)
        resolved_a = json.loads(run("resolve", "--project", project_path_a, cwd=external_root).stdout)
        package_a = relocated / "packages" / "readiness-v0_1"
        inspected_a = json.loads(run("inspect", "--package", package_a, cwd=external_root).stdout)
        assert validated_a["readiness_id"] == resolved_a["readiness_id"] == inspected_a["readiness_id"]
        cases.append(Case("relocated_external_lifecycle", True, {"readiness_id": inspected_a["readiness_id"], "artifacts_verified": inspected_a["artifacts_verified"], "repository_output_used": False}))

        project_b = external_root / "company-b"
        run(*create_args(project_b), cwd=external_root)
        run("validate", "--project", project_b / "project.json", cwd=external_root)
        resolved_b = json.loads(run("resolve", "--project", project_b / "project.json", cwd=external_root).stdout)
        package_b = project_b / "packages" / "readiness-v0_1"
        assert resolved_b["readiness_id"] == inspected_a["readiness_id"]
        assert package_bytes(package_a) == package_bytes(package_b)
        cases.append(Case("independent_reproduction", True, {"fresh_projects": 2, "byte_identical_packages": True, "stable_identity": True}))

        bad_embodiment = external_root / "bad-embodiment.json"
        bad = json.loads(INPUTS["embodiment_manifest"].read_text())
        bad["adapter"]["contains_planning_logic"] = True
        bad_embodiment.write_text(json.dumps(bad))
        bad_inputs = dict(INPUTS); bad_inputs["embodiment_manifest"] = bad_embodiment
        bad_project = external_root / "bad-company"
        run(*create_args(bad_project, bad_inputs), cwd=external_root)
        rejected = run("validate", "--project", bad_project / "project.json", cwd=external_root, expected=2)
        error = json.loads(rejected.stderr)
        assert error["ok"] is False and "adapter or safety ownership incompatible" in error["error"] and "Traceback" not in rejected.stderr
        cases.append(Case("actionable_semantic_refusal", True, {"structured_error": True, "traceback_exposed": False, "unsafe_adapter_rejected": True}))

        existing_create = run(*create_args(project_b), cwd=external_root, expected=2)
        existing_resolve = run("resolve", "--project", project_b / "project.json", cwd=external_root, expected=2)
        assert "already exists" in json.loads(existing_create.stderr)["error"]
        assert "overwrite disabled" in json.loads(existing_resolve.stderr)["error"]
        cases.append(Case("non_overwrite_boundary", True, {"existing_project_rejected": True, "existing_package_rejected": True}))

        escape_project = external_root / "escape-company"
        run(*create_args(escape_project), cwd=external_root)
        escape_doc_path = escape_project / "project.json"
        escape_doc = json.loads(escape_doc_path.read_text())
        escape_doc["export"]["directory"] = "../escaped-package"
        escape_doc_path.write_text(json.dumps(escape_doc))
        escape = run("resolve", "--project", escape_doc_path, cwd=external_root, expected=2)
        assert "escapes project directory" in json.loads(escape.stderr)["error"]
        assert not (external_root / "escaped-package").exists()
        cases.append(Case("project_ownership_boundary", True, {"parent_escape_rejected": True, "outside_output_created": False}))

        status = inspected_a["status"]
        assert status["training_recipe_ready"] is True
        assert not any(status[key] for key in ("training_launch_enabled", "trained", "evaluated", "simulation_eligible", "hardware_approved"))
        assert inspected_a["learning_support"]["values_clipped"] == inspected_a["learning_support"]["labels_rewritten"] == 0
        source_after = {str(path): sha(path) for path in SOURCE_FILES}
        assert source_after == source_before
        cases.append(Case("no_training_or_source_edit_boundary", True, {"training_calls": 0, "source_files_unchanged": True, "training_launch_enabled": False, "hardware_approved": False}))

    passed = sum(case.passed for case in cases)
    evidence = {
        "schema_version": "worldmodel-round155-evidence/1.0",
        "round": 155,
        "title": "Operator-isolated self-service readiness pilot",
        "passed": passed == len(cases),
        "gates_passed": passed,
        "gates_total": len(cases),
        "training_calls": 0,
        "source_changes_by_operator": 0,
        "project_complete": False,
        "accepted_claim": "operator-isolated create/validate/resolve/inspect mechanics with copied compatible fixtures and no training" if passed == len(cases) else "no self-service readiness authority",
        "cases": [asdict(case) for case in cases],
        "limits": [
            "the operator is an automated non-interactive fixture, not an independent human",
            "the supplied artifacts are relocated accepted fixtures, not a new company dataset or embodiment",
            "training launch remains intentionally disabled",
            "no trained model, scientific evaluation, simulation eligibility, or hardware approval",
        ],
    }
    EVIDENCE.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
