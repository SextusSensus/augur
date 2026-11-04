from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import numpy as np

from src.round673_functional_rollout import load_tasks
from src.round674_development_calibration import _cell, _compile_sequences
from src.round674_evaluator import restore_frozen_model
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
CANDIDATE = ROOT / "specs/round674_gate3_development_calibration_candidate.json"
CUSTODY = ROOT / "data/round-674-evaluation-custody.json"
IMPLEMENTATION = ROOT / "src/round674_development_calibration.py"
OUT = ROOT / "data/round-674-development-calibration-static-preflight-evidence.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    policy = json.loads(CANDIDATE.read_text()); custody = json.loads(CUSTODY.read_text()); checks = []
    def check(name, passed, detail): checks.append({"name":name,"passed":bool(passed),"detail":detail})
    check("candidate_schema_status", policy["schema"] == "worldmodel.round674.development-calibration-candidate.v1" and policy["status"] == "frozen-before-calibration-implementation-preflight-or-open", policy["status"])
    predecessor = json.loads((ROOT / policy["predecessor"]["path"]).read_text())
    check("predecessor_identity", predecessor["status"] == "pass" and predecessor["evidence_identity"] == policy["predecessor"]["evidence_identity"], predecessor["evidence_identity"])
    check("custody_identity", custody["custody_id"] == policy["custody"]["custody_id"], custody["custody_id"])
    source_custody = True
    for source in policy["sources"]:
        source_custody &= sha256(ROOT / source["data"]) == source["data_sha256"] and sha256(ROOT / source["roles"]) == source["roles_sha256"]
        if "episodes" in source: source_custody &= sha256(ROOT / source["episodes"]) == source["episodes_sha256"]
    check("source_file_custody_without_value_load", source_custody, len(policy["sources"]))
    check("population_freeze", policy["role"]["episode_count"] == 63 and policy["role"]["one_step_example_count"] == 8691 and sum(x["episode_count"] for x in policy["sources"]) == 63 and sum(x["one_step_example_count"] for x in policy["sources"]) == 8691, [63,8691])
    check("factorial_threshold_axes", len(policy["axes"]["tasks"]) * len(policy["axes"]["horizons"]) * len(policy["axes"]["modes"]) == 30 and policy["axes"]["separate_threshold_per_task_horizon_mode"], 30)
    check("ensemble_variance_formula", policy["ensemble"]["total_variance"] == "aleatoric plus epistemic" and len(policy["ensemble"]["members"]) == 3, policy["ensemble"]["members"])
    check("one_use_closed", policy["development_calibration_open_count"] == policy["protected_target_open_count"] == 0 and policy["calibration_execution_authorized"] is False, 0)
    tree = ast.parse(IMPLEMENTATION.read_text())
    check("implementation_parses", isinstance(tree, ast.Module), len(list(ast.walk(tree))))
    source_text = IMPLEMENTATION.read_text()
    check("required_formula_presence", all(fragment in source_text for fragment in ("aleatoric + epistemic_variance", "math.ceil((n + 1) * (1 - alpha))", "np.arctan2(np.sin(error", "action_permutation=permutation")), "bound")
    check("raw_target_artifact_absent", "np.save" not in source_text and "raw_calibration_target_artifact_emitted\":True" not in source_text.replace(" ", ""), "absent")
    check("execution_requires_authorization", "worldmodel.round674.development-calibration-authorization.v1" in source_text and "authorized-one-use-before-open" in source_text, "required")
    check("exclusive_registry_consumption", '.open("xb")' in source_text and "authorization already consumed" in source_text, "exclusive")
    tasks = load_tasks(ROOT, ROOT / custody["rollout_semantics"]["path"]); task = tasks[2]
    sequences = _compile_sequences(np.asarray(task.metadata))
    check("sequence_compiler_terminal_safe", all(np.all(task.metadata[value,0] == task.metadata[value[:, :1],0]) and np.all(np.diff(task.metadata[value,1],axis=1)==1) for value in sequences.values()), {str(h):len(sequences[h]) for h in sequences})
    models=[]
    for run_id in custody["primary_members"]:
        item=custody["terminal_models"][run_id];models.append(restore_frozen_model(ROOT/item["model"]["path"],item["parameter_digest"]))
    witness=_cell(models,task,task.sequences[2][:4],2,"closed_loop",0.2,0.9,batch_size=4)
    check("development_train_formula_witness", all(np.isfinite(value) for value in witness.values() if isinstance(value,float)) and witness["episode_count"]>0 and witness["sequence_count"]==4, witness)
    check("no_open_artifacts", not (ROOT/"data/round-674-development-calibration.json").exists() and not (ROOT/"data/round674-development-calibration/authorization-consumed.json").exists(), "absent")
    passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round674.development-calibration-static-preflight-evidence.v1","round":674,"gate":3,"status":"pass" if passed==len(checks) else "fail","candidate_sha256":sha256(CANDIDATE),"implementation_sha256":sha256(IMPLEMENTATION),"checks_passed":passed,"checks_total":len(checks),"checks":checks,"development_train_formula_witness":witness,"development_calibration_open_count":0,"protected_target_open_count":0,"calibration_execution_authorized":False,"weights_modified":False,"progress_change_allowed":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();OUT.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
