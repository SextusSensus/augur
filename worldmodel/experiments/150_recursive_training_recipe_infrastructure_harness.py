"""Round 150: validate user-runnable recipe infrastructure without training."""
from __future__ import annotations

import hashlib
import inspect
import json
import tempfile
import traceback
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs" / "round150_recursive_training_project.json"
PACKAGE = ROOT / "packages" / "round-150-resolved-training-plan-v0_1"
EVIDENCE = ROOT / "data" / "round-150-recursive-training-recipe-infrastructure.json"

import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError  # noqa: E402
from src.recursive_training_recipe import resolve_training_plan, validate_project  # noqa: E402


@dataclass(frozen=True)
class Case:
    name: str
    passed: bool
    evidence: dict
    error: str | None = None


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rejected(call):
    try:
        call()
    except ContractValidationError:
        return True
    return False


def clean_package():
    plan, report, status, manifest = (load(PACKAGE / name) for name in (
        "resolved_training_plan.json", "validation_report.json", "status.json", "artifact_manifest.json"
    ))
    assert plan["run_id"] == report["run_id"] == "5ab18327c029d46f"
    assert status == {"resolved": True, "validated": True, "trained": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False}
    assert report["training_calls"] == report["opened_transfer_reads"] == report["future_reserved_reads"] == 0
    assert plan["data_roles"]["fit_on_policy_interventions"] == 87480
    assert plan["data_roles"]["calibration_transitions"] == 75600
    return {"run_id": plan["run_id"], "status": status, "data_roles": plan["data_roles"], "validation": report, "manifest_files": len(manifest["files"])}


def integrity():
    manifest = load(PACKAGE / "artifact_manifest.json")
    for name, expected in manifest["files"].items():
        assert digest(PACKAGE / name) == expected
    config = load(CONFIG)
    verified = 0
    for artifact in config["inputs"].values():
        path = (CONFIG.parent / artifact["path"]).resolve()
        assert digest(path) == artifact["sha256"]
        verified += 1
    return {"package_artifacts_verified": len(manifest["files"]), "input_artifacts_verified": verified}


def relocated_reproduction():
    source = load(CONFIG)
    source["inputs"] = {name: {**value, "path": str((CONFIG.parent / value["path"]).resolve())} for name, value in source["inputs"].items()}
    copies = []
    with tempfile.TemporaryDirectory(prefix="round150-a-", dir=ROOT) as a, tempfile.TemporaryDirectory(prefix="round150-b-", dir=ROOT) as b:
        for directory in (Path(a), Path(b)):
            payload = json.loads(json.dumps(source)); payload["export"]["directory"] = "package"
            project = directory / "project.json"; project.write_text(json.dumps(payload), encoding="utf-8")
            result = resolve_training_plan(project); package = directory / "package"
            copies.append((result, {p.name: p.read_bytes() for p in package.iterdir()}))
        assert copies[0][0]["run_id"] == copies[1][0]["run_id"] == "5ab18327c029d46f"
        assert copies[0][1] == copies[1][1]
    return {"fresh_relocated_runs": 2, "run_id": copies[0][0]["run_id"], "packages_byte_identical": True}


def schema_refusals():
    base = load(CONFIG); variants = []
    bad = json.loads(json.dumps(base)); bad["unknown"] = 1; variants.append(bad)
    bad = json.loads(json.dumps(base)); bad["recipe"]["id"] = "arbitrary-code"; variants.append(bad)
    bad = json.loads(json.dumps(base)); bad["execution"]["action"] = "train"; variants.append(bad)
    bad = json.loads(json.dumps(base)); bad["execution"]["random_seeds"] = [17, 17]; variants.append(bad)
    bad = json.loads(json.dumps(base)); bad["export"]["overwrite"] = True; variants.append(bad)
    assert all(rejected(lambda value=value: validate_project(value)) for value in variants)
    return {"invalid_projects_rejected": len(variants), "training_action_rejected": True, "arbitrary_recipe_rejected": True}


def artifact_refusals():
    base = load(CONFIG)
    with tempfile.TemporaryDirectory(prefix="round150-artifact-", dir=ROOT) as directory:
        directory = Path(directory)
        bad_hash = json.loads(json.dumps(base)); bad_hash["inputs"]["round149_population"]["sha256"] = "0" * 64; bad_hash["export"]["directory"] = "package-a"
        missing = json.loads(json.dumps(base)); missing["inputs"]["round149_population"]["path"] = "missing.json"; missing["export"]["directory"] = "package-b"
        for index, value in enumerate((bad_hash, missing)):
            for artifact in value["inputs"].values():
                if artifact["path"] != "missing.json": artifact["path"] = str((CONFIG.parent / artifact["path"]).resolve())
            (directory / f"p{index}.json").write_text(json.dumps(value), encoding="utf-8")
        assert rejected(lambda: resolve_training_plan(directory / "p0.json"))
        assert rejected(lambda: resolve_training_plan(directory / "p1.json"))
    return {"hash_mismatch_rejected": True, "missing_artifact_rejected": True}


def role_leakage_refusal():
    base = load(CONFIG)
    with tempfile.TemporaryDirectory(prefix="round150-role-", dir=ROOT) as directory:
        directory = Path(directory); manifest = load((CONFIG.parent / base["inputs"]["round145_manifest"]["path"]).resolve())
        manifest["roles"]["0"]["calibration"].append(manifest["roles"]["0"]["fit"].pop())
        altered = directory / "altered-manifest.json"; altered.write_text(json.dumps(manifest), encoding="utf-8")
        for artifact in base["inputs"].values(): artifact["path"] = str((CONFIG.parent / artifact["path"]).resolve())
        base["inputs"]["round145_manifest"] = {"path": str(altered), "sha256": digest(altered)}
        base["export"]["directory"] = "package"
        project = directory / "project.json"; project.write_text(json.dumps(base), encoding="utf-8")
        assert rejected(lambda: resolve_training_plan(project))
    return {"fit_calibration_role_mutation_rejected": True}


def evidence_leakage_refusal():
    base = load(CONFIG)
    with tempfile.TemporaryDirectory(prefix="round150-evidence-", dir=ROOT) as directory:
        directory = Path(directory); evidence = load((CONFIG.parent / base["inputs"]["round149_evidence"]["path"]).resolve())
        evidence["audit"]["opened_transfer_target_reads"] = 1
        altered = directory / "altered-evidence.json"; altered.write_text(json.dumps(evidence), encoding="utf-8")
        for artifact in base["inputs"].values(): artifact["path"] = str((CONFIG.parent / artifact["path"]).resolve())
        base["inputs"]["round149_evidence"] = {"path": str(altered), "sha256": digest(altered)}
        base["export"]["directory"] = "package"
        project = directory / "project.json"; project.write_text(json.dumps(base), encoding="utf-8")
        assert rejected(lambda: resolve_training_plan(project))
    return {"opened_transfer_read_rejected_even_with_matching_artifact_hash": True}


def execution_boundary():
    source = inspect.getsource(resolve_training_plan)
    module_source = (ROOT / "src" / "recursive_training_recipe.py").read_text(encoding="utf-8")
    cli_source = (ROOT / "prepare_recursive_training.py").read_text(encoding="utf-8")
    forbidden = ("select_model(", "fit(", "train_project(", "run_training_project(")
    assert not any(token in module_source for token in forbidden)
    assert "resolve_training_plan(args.project)" in cli_source
    assert rejected(lambda: resolve_training_plan(CONFIG))
    return {"fitter_symbols_present": False, "cli_uses_resolver": True, "existing_output_overwrite_rejected": True, "training_calls": 0}


CASES = (
    ("clean_package", clean_package),
    ("integrity", integrity),
    ("relocated_reproduction", relocated_reproduction),
    ("schema_refusals", schema_refusals),
    ("artifact_refusals", artifact_refusals),
    ("role_leakage_refusal", role_leakage_refusal),
    ("evidence_leakage_refusal", evidence_leakage_refusal),
    ("execution_boundary", execution_boundary),
)


def main():
    results = []
    for name, function in CASES:
        try:
            results.append(Case(name, True, function()))
        except Exception as exc:
            results.append(Case(name, False, {}, f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"))
    passed = sum(result.passed for result in results)
    payload = {
        "schema_version": "worldmodel-round150-evidence/1.0",
        "round": 150,
        "title": "User-runnable recursive training recipe infrastructure",
        "passed": passed == len(results),
        "gates_passed": passed,
        "gates_total": len(results),
        "project_complete": False,
        "training_calls": 0,
        "accepted_claim": "deterministic leakage-safe resolve-only recursive training infrastructure" if passed == len(results) else "no recursive training infrastructure authority",
        "cases": [asdict(result) for result in results],
        "limits": ["no model fitted", "no scientific recursive-repair result", "no graphical interface", "no independent human pilot", "no simulation or hardware eligibility"],
    }
    EVIDENCE.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
