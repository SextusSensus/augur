#!/usr/bin/env python3
"""Gate 4: platform-owned loss, gradient projection, and optimizer engine."""
from __future__ import annotations
import argparse,copy,hashlib,json,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import torch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.platform_owned_training_engine import build_engine_report,compile_engine_report,inspect_engine_report,load,project_gradient
SOURCE=ROOT/"examples/round640_training_engine/engine.json";ARCH=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json";TENSORS=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json";FORWARD=ROOT/"packages/round-640-builtin-physical-recurrent-model-report/forward_report.json";OBJECTIVE=ROOT/"packages/round-639-failure-directed-revision-objective/revision_objective.json"
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw,arch,tensors,forward,objective=load(SOURCE),load(ARCH),load(TENSORS),load(FORWARD),load(OBJECTIVE);checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate4-") as directory:
        package=Path(directory)/"package";built=build_engine_report(SOURCE,ARCH,TENSORS,FORWARD,OBJECTIVE,package);report=built["report"];losses=report["losses"];raw_names=[name for name in losses if not name.startswith("weighted.")]
        checks["nominal_engine_probe"]=report["schema"]=="worldmodel.platform-owned-training-engine-report.v1" and report["platform_loss_implemented"] and report["platform_optimizer_implemented"]
        checks["all_seven_terms"]=report["all_seven_terms_present"] and len(raw_names)==7 and len(losses)==14
        checks["weighted_total_exact"]=abs(sum(value for name,value in losses.items() if name.startswith("weighted."))-report["diagnostics"]["total"])<1e-15
        checks["full_finite_gradient"]=report["parameter_gradient_elements"]==539698 and report["primary_gradient_l2"]>0 and all(torch.isfinite(torch.tensor(value)) for value in losses.values())
        checks["protected_projection"]=report["all_protected_terms_nonascending_under_negative_step"] and min(report["protected_projected_dots"].values())>=-report["projection_tolerance"]
        checks["optimizer_policy_instantiated_without_state"]=report["optimizer_class"]=="AdamW" and report["optimizer_state_entries"]==0
        checks["scheduler_policy_bound"]=report["scheduler_policy"]==raw["scheduler"]
        checks["zero_user_code_and_execution"]=not report["user_loss_code_required"] and not report["user_optimizer_code_required"] and report["gradient_probe_calls"]==1 and all(report[key]==0 or report[key] is False for key in ["optimizer_steps","checkpoint_writes","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"])
        primary=torch.tensor([-1.0,-2.0],dtype=torch.float64);constraints=[torch.tensor([1.0,0.0],dtype=torch.float64),torch.tensor([0.0,1.0],dtype=torch.float64)];projected=project_gradient(primary,constraints);checks["synthetic_conflict_projection"]=all(float(projected.dot(value))>=0 for value in constraints) and torch.equal(projected,torch.zeros(2,dtype=torch.float64))
        changed=copy.deepcopy(arch);changed["builtin_architecture_id"]="0"*64;checks["architecture_substitution_rejected"]=rejects(lambda:compile_engine_report(raw,changed,tensors,forward,objective))
        changed=copy.deepcopy(tensors);changed["canonical_tensor_bundle_id"]="0"*64;checks["tensor_substitution_rejected"]=rejects(lambda:compile_engine_report(raw,arch,changed,forward,objective))
        changed=copy.deepcopy(forward);changed["forward_report_id"]="0"*64;checks["forward_substitution_rejected"]=rejects(lambda:compile_engine_report(raw,arch,tensors,changed,objective))
        changed=copy.deepcopy(objective);changed["revision_objective_id"]="0"*64;checks["objective_substitution_rejected"]=rejects(lambda:compile_engine_report(raw,arch,tensors,forward,changed))
        changed=copy.deepcopy(raw);changed["optimizer"]["learning_rate"]=0.1;checks["optimizer_mutation_rejected"]=rejects(lambda:compile_engine_report(changed,arch,tensors,forward,objective))
        changed=copy.deepcopy(raw);changed["authority"]["optimizer_steps_permitted"]=True;checks["step_authority_rejected"]=rejects(lambda:compile_engine_report(changed,arch,tensors,forward,objective))
        (package/"engine_report.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_engine_report(package,SOURCE,ARCH,TENSORS,FORWARD,OBJECTIVE))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 4 differs: {checks}")
    result={"schema":"worldmodel.round640.platform-owned-training-engine-evidence.v1","status":"pass","seal_gate":4,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"engine_report_id":report["engine_report_id"],"total_loss":report["diagnostics"]["total"],"parameter_gradient_elements":report["parameter_gradient_elements"],"primary_gradient_l2":report["primary_gradient_l2"],"projected_gradient_l2":report["projected_gradient_l2"],"protected_projected_dots":report["protected_projected_dots"],"user_loss_code_required":False,"user_optimizer_code_required":False,"gradient_probe_calls":1,"optimizer_steps":0,"checkpoint_writes":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
