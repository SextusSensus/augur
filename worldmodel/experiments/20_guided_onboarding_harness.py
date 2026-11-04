"""Round 20 hermetic Gauntlet for the guided onboarding mechanism."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "onboard.py"
EVIDENCE = ROOT / "data" / "round-20-guided-onboarding.json"
ROUND19_CHECKPOINT = ROOT / "checkpoints" / "round-19-vector-dynamics-v0_1.json"


def _run(*arguments: str, expected: int = 0) -> tuple[dict[str, Any], subprocess.CompletedProcess[str]]:
    result = subprocess.run(
        [sys.executable, str(CLI), *arguments], cwd=ROOT,
        text=True, capture_output=True, timeout=120, check=False,
    )
    if result.returncode != expected:
        raise AssertionError(
            f"CLI returned {result.returncode}, expected {expected}: {result.stdout}\n{result.stderr}"
        )
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"CLI did not return JSON: {result.stdout}") from exc
    return payload, result


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): _digest(path)
        for path in sorted(item for item in directory.rglob("*") if item.is_file())
    }


def _portable(value: Any, project_root: Path) -> Any:
    """Remove temporary-machine paths from persisted evidence."""
    if isinstance(value, str):
        return value.replace(str(project_root), "$PROJECT")
    if isinstance(value, list):
        return [_portable(item, project_root) for item in value]
    if isinstance(value, dict):
        return {key: _portable(item, project_root) for key, item in value.items()}
    return value


def _refusal(name: str, *arguments: str) -> dict[str, str]:
    payload, _ = _run(*arguments, expected=2)
    if payload.get("status") != "refused" or not payload.get("error"):
        raise AssertionError(f"{name} did not return an actionable refusal")
    return {"case": name, "status": "pass", "message": payload["error"]}


def main() -> int:
    catalog, _ = _run("catalog")
    template = catalog["templates"][0]
    with tempfile.TemporaryDirectory(prefix="worldmodel-round20-a-") as first_temp, tempfile.TemporaryDirectory(prefix="worldmodel-round20-b-") as second_temp:
        first = Path(first_temp) / "pilot"
        second = Path(second_temp) / "pilot"
        create_a, _ = _run("create", "--template", template["id"], "--name", "fresh-user-pilot", "--owner", "independent-user", "--project-dir", str(first))
        create_b, _ = _run("create", "--template", template["id"], "--name", "fresh-user-pilot", "--owner", "independent-user", "--project-dir", str(second))
        project_a, project_b = first / "project.json", second / "project.json"
        project_bytes_match = project_a.read_bytes() == project_b.read_bytes()
        validation_a, _ = _run("validate", "--project", str(project_a))
        validation_b, _ = _run("validate", "--project", str(project_b))
        trained_a, _ = _run("train", "--project", str(project_a))
        trained_b, _ = _run("train", "--project", str(project_b))
        inspected_a, _ = _run("inspect", "--project", str(project_a))
        inspected_b, _ = _run("inspect", "--project", str(project_b))
        package_a, package_b = first / "package", second / "package"
        package_match = _tree(package_a) == _tree(package_b)

        round19 = json.loads(ROUND19_CHECKPOINT.read_text(encoding="utf-8"))
        exported_model = json.loads((package_a / "model" / "weights.json").read_text(encoding="utf-8"))
        model_match = exported_model == round19["model"]
        expected_metrics = {
            "action_conditioned": {"all_rmse_native": 2.126293472664054, "dynamic_rmse_native": 2.8878099753776567},
            "action_ablated": {"all_rmse_native": 2.2121082663501896, "dynamic_rmse_native": 3.0990054385653676},
            "persistence": {"all_rmse_native": 2.49691562772905, "dynamic_rmse_native": 3.738159894082855},
        }
        metric_match = all(
            inspected_a["metrics"][name][metric] == value
            for name, values in expected_metrics.items() for metric, value in values.items()
        )

        refusals = [_refusal("overwrite_package", "train", "--project", str(project_a))]
        unknown_dir = Path(first_temp) / "unknown"
        refusals.append(_refusal(
            "unknown_template", "create", "--template", "unknown-template",
            "--name", "unknown", "--owner", "tester", "--project-dir", str(unknown_dir),
        ))
        original = project_a.read_bytes()
        project_a.write_text("{not-json", encoding="utf-8")
        refusals.append(_refusal("corrupted_project", "validate", "--project", str(project_a)))
        project_a.write_bytes(original)
        changed = json.loads(original)
        changed["source"]["sha256"] = "0" * 64
        project_a.write_text(json.dumps(changed), encoding="utf-8")
        refusals.append(_refusal("changed_source_hash", "validate", "--project", str(project_a)))
        project_a.write_bytes(original)
        changed = json.loads(original)
        changed["recipe"]["model_width"] = 512
        project_a.write_text(json.dumps(changed), encoding="utf-8")
        refusals.append(_refusal("unsupported_override", "validate", "--project", str(project_a)))
        project_a.write_bytes(original)
        changed = json.loads(original)
        changed["paths"]["cache"] = "../escaped.parquet"
        project_a.write_text(json.dumps(changed), encoding="utf-8")
        refusals.append(_refusal("path_traversal", "validate", "--project", str(project_a)))
        project_a.write_bytes(original)

        required_files = {
            "configuration/resolved_project.json", "model/weights.json",
            "evidence/dataset_validation.json", "evidence/evaluation.json",
            "status.json", "MODEL_CARD.md", "INTEGRATION.md", "artifact_manifest.json",
        }
        actual_files = {path.relative_to(package_a).as_posix() for path in package_a.rglob("*") if path.is_file()}
        gates = {
            "catalog_discloses_template_and_limits": (
                template["id"] == "lerobot-pusht-keypoints-v1"
                and template["visual_input_required"] is False
                and len(template["limitations"]) >= 6
            ),
            "deterministic_generated_project": create_a["status"] == "created" and create_b["status"] == "created" and project_bytes_match,
            "pinned_data_validation": (
                validation_a["status"] == validation_b["status"] == "validated"
                and validation_a["dataset"]["source_sha256"] == template_source_hash()
                and validation_a["dataset"]["split_episode_counts"] == {"train": 144, "validation": 31, "test": 31}
            ),
            "complete_export_package": required_files <= actual_files and trained_a["artifact_count"] == trained_b["artifact_count"] == 7,
            "inspectable_status_and_metrics": (
                inspected_a == trained_a
                and inspected_b == trained_b
                and inspected_a["status"]["trained"]
                and inspected_a["status"]["evaluated"]
                and inspected_a["status"]["simulation_eligible"]
                and not inspected_a["status"]["hardware_approved"]
            ),
            "round19_scientific_equivalence": model_match and metric_match,
            "relocation_preserves_scientific_artifacts": package_match and inspected_a["status"]["run_id"] == inspected_b["status"]["run_id"],
            "overwrite_refused": refusals[0]["status"] == "pass",
            "invalid_use_refused": len(refusals) == 6 and all(case["status"] == "pass" for case in refusals),
            "reasoning_only": (
                validation_a["dataset"]["visual_fields_read"] == []
                and inspected_a["gates"]["reasoning_only"]
            ),
        }
        evidence = {
            "schema_version": "worldmodel-round20-evidence/1.0",
            "round": 20,
            "title": "Guided no-code onboarding mechanism",
            "passed": all(gates.values()),
            "automated_gate": "pilot-ready" if all(gates.values()) else "failed",
            "independent_human_gate": "not-run",
            "project_complete": False,
            "gates": gates,
            "workflow": {
                "commands": ["catalog", "create", "validate", "train", "inspect"],
                "handwritten_configuration_required": False,
                "source_or_model_code_edits_required": False,
                "first_project": _portable(create_a, first),
                "validation": _portable(validation_a, first),
                "inspection": _portable(inspected_a, first),
            },
            "determinism": {
                "project_sha256": _digest(project_a),
                "package_tree_sha256": hashlib.sha256(json.dumps(_tree(package_a), sort_keys=True).encode()).hexdigest(),
                "relocated_package_match": package_match,
                "run_id": inspected_a["status"]["run_id"],
            },
            "round19_equivalence": {"model_bytes_equivalent": model_match, "metrics_equivalent": metric_match},
            "refusals": refusals,
            "limits": [
                "automated mechanism evidence is not an independent-user pilot",
                "one supported simulated template only",
                "no arbitrary dataset mapping or semantic discovery",
                "no real-robot or hardware safety evidence",
            ],
        }
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["passed"] else 1


def template_source_hash() -> str:
    return "8b4d978eeeb99254ddead01e79ee70d95a0416e27438ca9438c89a1682598ae0"


if __name__ == "__main__":
    raise SystemExit(main())
