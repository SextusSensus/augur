#!/usr/bin/env python3
"""Gate-7 metric-only selection isolation and deterministic tie-break audit."""
from __future__ import annotations
import argparse, copy, hashlib, json, shutil, sys, tempfile
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.body_conditioned_validation_selection import build_validation_selection_package, inspect_validation_selection_package, select_validation_checkpoint
from src.contracts import ContractValidationError

CHECKPOINT = ROOT / "packages/round-633-body-conditioned-initial-checkpoint"
PACKAGE = ROOT / "packages/round-633-body-conditioned-validation-selection"

def refused(fn: Callable[[], Any]) -> bool:
    try: fn()
    except ContractValidationError: return True
    return False

def main() -> int:
    ap=argparse.ArgumentParser(); ap.add_argument("--output",type=Path); args=ap.parse_args()
    current=inspect_validation_selection_package(PACKAGE,CHECKPOINT)
    rows=[json.loads(x) for x in (PACKAGE/"candidates.jsonl").read_text().splitlines()]
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round633-select-") as td:
        t=Path(td); a=build_validation_selection_package(CHECKPOINT,t/"a"); b=build_validation_selection_package(CHECKPOINT,t/"b")
        deterministic=all((t/"a"/p.name).read_bytes()==(t/"b"/p.name).read_bytes()==(PACKAGE/p.name).read_bytes() for p in (t/"a").iterdir())
        controls={}
        def attack(name, mutate):
            bad=copy.deepcopy(rows); mutate(bad); controls[name]=refused(lambda: select_validation_checkpoint(bad))
        attack("raw_target_refused",lambda x:x[0]["report"].update({"raw_targets":[1]}))
        attack("fit_authority_refused",lambda x:x[0]["report"]["access"].update({"fit_allowed":True}))
        attack("calibration_authority_refused",lambda x:x[0]["report"]["access"].update({"calibration_allowed":True}))
        attack("wrong_role_refused",lambda x:x[0]["report"].update({"role":"calibration"}))
        attack("extra_metric_refused",lambda x:x[0]["report"]["metrics"].update({"loss":0.0}))
        attack("nonfinite_metric_refused",lambda x:x[0]["report"]["metrics"].update({"position_rmse_m":float("nan")}))
        attack("negative_metric_refused",lambda x:x[0]["report"]["metrics"].update({"position_rmse_m":-1.0}))
        attack("report_tamper_refused",lambda x:x[0]["report"]["metrics"].update({"position_rmse_m":0.0}))
        attack("duplicate_checkpoint_refused",lambda x:x[1].update({"checkpoint_id":x[0]["checkpoint_id"]}))
        attack("nonfixture_refused",lambda x:x[0].update({"fixture_only":False}))
        damaged=t/"damaged"; shutil.copytree(PACKAGE,damaged); (damaged/"selection.json").write_text("{}\n"); controls["payload_tamper_refused"]=refused(lambda:inspect_validation_selection_package(damaged,CHECKPOINT))
    best=min(rows,key=lambda x:(x["report"]["metrics"]["position_rmse_m"],x["optimizer_step"],x["checkpoint_id"]))
    checks={"preregistered_metric_only":current["metric"]=="position_rmse_m" and current["direction"]=="minimize","exact_tie_break":current["selected_checkpoint_id"]==best["checkpoint_id"] and current["selected_optimizer_step"]==250,"validation_role_only":current["role"]=="validation","targets_never_exposed":current["targets_exposed"] is False,"no_fit_or_recipe_change":current["model_weights_changed"] is False and current["recipe_changed"] is False,"normalization_immutable":current["normalization_changed"] is False,"calibration_not_opened":current["calibration_performed"] is False,"fixture_visibly_untrained":current["fixture_only"] is True and current["status"]["actual_checkpoint_selected"] is False,"no_weights_in_package":current["status"]["weights_present"] is False and not list(PACKAGE.glob("*.safetensors")),"zero_training_rows_and_steps":current["status"]["dataset_rows_consumed_for_training"]==current["status"]["optimizer_steps"]==0,"zero_physical_authority":current["physical_execution_authorized"] is False and current["status"]["physical_execution_authorized"] is False,"all_boundary_attacks_refused":all(controls.values()),"byte_deterministic_package":deterministic,"three_candidates_audited":len(current["candidate_trace"])==3,"initialized_checkpoint_lineage_bound":current["status"]["upstream_initialized_checkpoint_id"]==json.loads((CHECKPOINT/"checkpoint.json").read_text())["checkpoint_id"]}
    if not all(checks.values()): raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round633.validation-selection-boundary-evidence.v1","status":"pass","seal_gate":7,"seal_gate_closed":True,"selection_id":current["selection_id"],"selected_fixture_checkpoint_id":current["selected_checkpoint_id"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if args.output: args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(rendered)
    else: print(rendered,end="")
    return 0
if __name__=="__main__": raise SystemExit(main())
