"""Compile a checksum-bound no-code training job without fitting weights."""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "worldmodel-unified-training-job/1.0"
RECIPES = {
    ("learned-physical-transition", "1.0.0"): ROOT / "recipes" / "learned_physical_transition_v1.json",
    ("hybrid-analytic-residual", "1.0.0"): ROOT / "recipes" / "hybrid_analytic_residual_v1.json",
}
ROLES = ("train", "validation", "calibration", "test")


def _bytes(value: Any) -> bytes:
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _object(value: Any, fields: set[str], label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or set(value) != fields:
        raise ContractValidationError(f"{label} fields differ")
    return value


def _artifact(value: Any, label: str) -> Mapping[str, str]:
    value = _object(value, {"path", "sha256"}, label)
    if not isinstance(value["path"], str) or not value["path"] or not re.fullmatch(r"[0-9a-f]{64}", value["sha256"]):
        raise ContractValidationError(f"{label} artifact reference invalid")
    return value


def _resolve(project: Path, reference: Mapping[str, str], label: str) -> Path:
    candidate = Path(reference["path"])
    path = candidate.resolve() if candidate.is_absolute() else (project.parent / candidate).resolve()
    if not path.is_file() or _sha(path) != reference["sha256"]:
        raise ContractValidationError(f"{label} missing or checksum mismatch")
    return path


def _read_json(path: Path, label: str) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError(f"{label} is not readable valid JSON") from exc
    if not isinstance(value, Mapping):
        raise ContractValidationError(f"{label} must be an object")
    return value


def _validate_rows(path: Path, recipe: Mapping[str, Any], expected: Mapping[str, int]) -> dict[str, Any]:
    counts = {role: 0 for role in ROLES}; seen: set[str] = set(); contact = {role: 0 for role in ROLES}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ContractValidationError("dataset artifact is unreadable") from exc
    for line_number, line in enumerate(lines, 1):
        try: row = json.loads(line)
        except json.JSONDecodeError as exc: raise ContractValidationError(f"dataset row {line_number} is invalid JSON") from exc
        if not isinstance(row, Mapping) or set(row) != set(recipe["required_fields"]):
            raise ContractValidationError(f"dataset row {line_number} fields differ")
        row_id, role = row["row_id"], row["role"]
        if not isinstance(row_id, str) or not row_id or row_id in seen or role not in ROLES:
            raise ContractValidationError("dataset row IDs or roles invalid")
        seen.add(row_id); counts[role] += 1; contact[role] += int(row["contact"] is True)
        for key, dimension in (("state", recipe["state_dimension"]), ("action", recipe["action_dimension"]), ("next_state", recipe["state_dimension"])):
            vector = row[key]
            if not isinstance(vector, list) or len(vector) != dimension or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in vector):
                raise ContractValidationError(f"dataset row {line_number} {key} invalid")
        if not isinstance(row["contact"], bool): raise ContractValidationError("dataset contact labels invalid")
    if counts != dict(expected) or any(not counts[role] for role in ROLES):
        raise ContractValidationError("dataset split-role counts differ or a role is empty")
    return {"row_count":len(lines),"role_counts":counts,"unique_row_ids":True,"contact_counts":contact,
            "test_forbidden_from":["fit","selection","calibration"]}


def compile_training_job(project_path: Path) -> dict[str, Any]:
    project_path = project_path.resolve(); payload = _read_json(project_path, "training project")
    _object(payload, {"schema_version","project","dataset_manifest","embodiment_manifest","recipe","execution","export"}, "training project")
    if payload["schema_version"] != SCHEMA: raise ContractValidationError("unsupported training job schema")
    identity = _object(payload["project"], {"name","owner","purpose"}, "project identity")
    if not isinstance(identity["name"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", identity["name"]): raise ContractValidationError("project name invalid")
    if not all(isinstance(identity[k], str) and identity[k].strip() for k in ("owner","purpose")): raise ContractValidationError("project owner or purpose invalid")
    dataset_ref = _artifact(payload["dataset_manifest"], "dataset manifest")
    embodiment_ref = _artifact(payload["embodiment_manifest"], "embodiment manifest")
    selection = _object(payload["recipe"], {"id","version"}, "recipe selection")
    recipe_path = RECIPES.get((selection["id"], selection["version"]));
    if recipe_path is None: raise ContractValidationError("unsupported training recipe")
    execution = _object(payload["execution"], {"action","compute_profile","random_seeds","maximum_wall_hours","maximum_memory_gb"}, "execution")
    if execution["action"] != "plan-only" or execution["compute_profile"] not in {"cpu","single-gpu","multi-gpu"}: raise ContractValidationError("unsupported execution request")
    seeds = execution["random_seeds"]
    if not isinstance(seeds,list) or len(seeds)<2 or len(set(seeds))!=len(seeds) or not all(isinstance(x,int) and not isinstance(x,bool) and x>=0 for x in seeds): raise ContractValidationError("at least two unique random seeds required")
    for key in ("maximum_wall_hours","maximum_memory_gb"):
        if not isinstance(execution[key],(int,float)) or isinstance(execution[key],bool) or not math.isfinite(execution[key]) or execution[key]<=0: raise ContractValidationError("resource limits invalid")
    export = _object(payload["export"], {"directory","overwrite"}, "export")
    if not isinstance(export["directory"],str) or not export["directory"] or export["overwrite"] is not False: raise ContractValidationError("export request invalid")
    output_rel=Path(export["directory"])
    if output_rel.is_absolute(): raise ContractValidationError("export directory must be relative")
    output=(project_path.parent/output_rel).resolve()
    if ROOT.resolve()!=output and ROOT.resolve() not in output.parents: raise ContractValidationError("export directory escapes workspace")
    if output.exists(): raise ContractValidationError("export directory already exists")
    dataset_path=_resolve(project_path,dataset_ref,"dataset manifest"); embodiment_path=_resolve(project_path,embodiment_ref,"embodiment manifest")
    dataset=_read_json(dataset_path,"dataset manifest"); embodiment=_read_json(embodiment_path,"embodiment manifest"); recipe=_read_json(recipe_path,"recipe")
    if dataset.get("schema_version")!="worldmodel-user-structured-dataset/1.0" or embodiment.get("schema_version")!="worldmodel-user-embodiment/1.0" or recipe.get("schema_version")!="worldmodel-training-recipe/1.0": raise ContractValidationError("input schema incompatible")
    artifact=_object(dataset.get("artifact"),{"path","sha256","format"},"dataset artifact")
    if artifact["format"]!="jsonl": raise ContractValidationError("dataset format unsupported")
    data_path=_resolve(dataset_path,{"path":artifact["path"],"sha256":artifact["sha256"]},"dataset artifact")
    semantics=dataset.get("semantics",{}); state=embodiment.get("state_interface",{}); action=embodiment.get("action_interface",{})
    compatible=(semantics.get("frame")==state.get("frame")==action.get("frame")=="world" and semantics.get("length_unit")==state.get("position_unit")=="m" and semantics.get("velocity_unit")==state.get("velocity_unit")==action.get("velocity_unit")=="m/s" and action.get("control_mode")==recipe.get("control_mode") and state.get("state_dimension")==recipe.get("state_dimension") and action.get("action_dimension")==recipe.get("action_dimension") and semantics.get("control_dt_s")==1/action.get("control_hz"))
    if not compatible: raise ContractValidationError("dataset, embodiment, and recipe semantics incompatible")
    roles=dataset.get("roles")
    if not isinstance(roles,Mapping) or set(roles)!=set(ROLES) or not all(isinstance(roles[x],int) and roles[x]>0 for x in ROLES): raise ContractValidationError("dataset roles invalid")
    role_report=_validate_rows(data_path,recipe,roles); rows=role_report["row_count"]; rm=recipe["resource_model"]
    million=rows/1_000_000; memory=rm["base_memory_gb"]+rm["memory_gb_per_million_rows"]*million
    hours=rm[("gpu_hours_per_million_rows" if execution["compute_profile"]!="cpu" else "cpu_hours_per_million_rows")]*million*len(seeds)
    if memory>execution["maximum_memory_gb"] or hours>execution["maximum_wall_hours"]: raise ContractValidationError("declared compute limits cannot accommodate estimated job")
    scientific={"schema_version":"worldmodel-resolved-training-job/1.0","project":dict(identity),
      "inputs":{"dataset_manifest_sha256":dataset_ref["sha256"],"dataset_artifact_sha256":artifact["sha256"],"embodiment_manifest_sha256":embodiment_ref["sha256"],"recipe_sha256":_sha(recipe_path)},
      "recipe":recipe,"execution":dict(execution),"data_roles":role_report,
      "compatibility":{"compatible":True,"frame":"world","length_unit":"m","velocity_unit":"m/s","control_mode":recipe["control_mode"],"state_dimension":recipe["state_dimension"],"action_dimension":recipe["action_dimension"]},
      "resources":{"estimated_peak_memory_gb":memory,"estimated_compute_hours":hours,"row_count":rows},
      "status":{"planned":True,"validated":True,"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
    job_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16]; resolved={**scientific,"job_id":job_id}
    files={"resolved_training_job.json":resolved,"data_role_report.json":role_report,"compatibility_report.json":resolved["compatibility"],"resource_estimate.json":resolved["resources"],"status.json":resolved["status"]}
    temp=output.with_name(output.name+f".tmp-{job_id}")
    if temp.exists(): raise ContractValidationError("temporary export directory already exists")
    try:
        temp.mkdir(parents=True)
        for name,value in files.items(): (temp/name).write_bytes(_bytes(value))
        manifest={"schema_version":"worldmodel-training-job-manifest/1.0","job_id":job_id,"files":{name:_sha(temp/name) for name in sorted(files)}}
        (temp/"artifact_manifest.json").write_bytes(_bytes(manifest)); temp.rename(output)
    except Exception:
        if temp.exists(): shutil.rmtree(temp)
        raise
    return {"job_id":job_id,"output":str(output),"artifact_count":6,"status":resolved["status"]}


__all__=["SCHEMA","compile_training_job"]
