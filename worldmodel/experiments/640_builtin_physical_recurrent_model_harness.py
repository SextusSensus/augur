#!/usr/bin/env python3
"""Gate 3: executable platform-owned recurrent physical-state model."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import torch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel,build_forward_report,compile_forward_report,inspect_forward_report,load,parameter_digest
from src.contracts import ContractValidationError
SOURCE=ROOT/"examples/round640_builtin_model/model.json";ARCH=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json";TENSORS=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json"
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def permute_groups(t:dict[str,Any])->dict[str,Any]:
    changed=copy.deepcopy(t)
    for key in ["group_ids","branch_ids","body_indices","causal_pairs","history_state","history_event","history_mask","actions","action_mask","target_state","target_event","target_mask"]:changed[key]=list(reversed(changed[key]))
    return changed
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw,architecture,tensors=load(SOURCE),load(ARCH),load(TENSORS);checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate3-") as directory:
        temp=Path(directory);first=build_forward_report(SOURCE,ARCH,TENSORS,temp/"first");second=build_forward_report(SOURCE,ARCH,TENSORS,temp/"second");report=first["report"]
        checks["nominal_forward"]=report["schema"]=="worldmodel.builtin-physical-recurrent-forward-report.v1" and report["platform_model_implemented"] is True
        checks["exact_parameter_count"]=report["parameter_count"]==539698
        checks["deterministic_initialization_and_forward"]=report==second["report"]
        expected={"ensemble_state":[5,2,2,3,4],"ensemble_event_logits":[5,2,2,3,2],"ensemble_aleatoric_log_scale":[5,2,2,3,4],"state_mean":[2,2,3,4],"event_logits_mean":[2,2,3,2],"aleatoric_log_scale_mean":[2,2,3,4],"epistemic_state_std":[2,2,3,4],"epistemic_radius":[2,2,3]};checks["exact_output_shapes"]=report["output_shapes"]==expected
        model=BuiltinPhysicalRecurrentModel(architecture,raw["runtime"]);model.eval()
        with torch.no_grad():outputs=model(tensors)
        checks["finite_bounded_outputs"]=all(torch.isfinite(value).all() for value in outputs.values()) and float(outputs["ensemble_event_logits"].abs().max())<=20 and float(outputs["ensemble_aleatoric_log_scale"].min())>=-9 and float(outputs["ensemble_aleatoric_log_scale"].max())<=3
        checks["noncollapsed_epistemic_uncertainty"]=float(outputs["epistemic_radius"].min())>0 and report["mean_epistemic_radius"]>0
        checks["causal_branches_distinct"]=report["causal_branch_mean_separation"]>0
        state=torch.tensor([[1.0,2.0,3.0,4.0]],dtype=torch.float64);action=torch.tensor([[0.5,-0.25,9.0]],dtype=torch.float64);proposal=model.analytic_step(state,action,0.1);checks["analytic_physics_exact"]=torch.equal(proposal,torch.tensor([[1.3,2.4,3.05,3.975]],dtype=torch.float64))
        changed_action=action.clone();changed_action[0,2]=-99;checks["unused_action_excluded_from_analytic_proposal"]=torch.equal(proposal,model.analytic_step(state,changed_action,0.1))
        permuted=permute_groups(tensors)
        with torch.no_grad():permuted_outputs=model(permuted)
        checks["group_permutation_equivariance"]=torch.allclose(outputs["state_mean"].flip(0),permuted_outputs["state_mean"],atol=1e-14,rtol=0) and torch.allclose(outputs["event_logits_mean"].flip(0),permuted_outputs["event_logits_mean"],atol=1e-14,rtol=0)
        event_changed=copy.deepcopy(tensors);event_changed["history_event"][0][0]=[0.0,1.0]
        with torch.no_grad():event_outputs=model(event_changed)
        checks["history_events_condition_forward"]=not torch.equal(outputs["state_mean"][0],event_outputs["state_mean"][0])
        changed=copy.deepcopy(architecture);changed["builtin_architecture_id"]="0"*64;checks["architecture_substitution_rejected"]=rejects(lambda:compile_forward_report(raw,changed,tensors))
        changed=copy.deepcopy(tensors);changed["canonical_tensor_bundle_id"]="0"*64;checks["tensor_substitution_rejected"]=rejects(lambda:compile_forward_report(raw,architecture,changed))
        changed=copy.deepcopy(raw);changed["runtime"]["device"]="cuda";checks["runtime_change_rejected"]=rejects(lambda:compile_forward_report(changed,architecture,tensors))
        changed=copy.deepcopy(raw);changed["authority"]["backward_permitted"]=True;checks["backward_authority_rejected"]=rejects(lambda:compile_forward_report(changed,architecture,tensors))
        (temp/"first/forward_report.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_forward_report(temp/"first",SOURCE,ARCH,TENSORS))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 3 differs: {checks}")
    result={"schema":"worldmodel.round640.builtin-physical-recurrent-model-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"forward_report_id":report["forward_report_id"],"parameter_count":report["parameter_count"],"parameter_digest":report["parameter_digest"],"output_shapes":report["output_shapes"],"mean_epistemic_radius":report["mean_epistemic_radius"],"causal_branch_mean_separation":report["causal_branch_mean_separation"],"user_callback_count":0,"backward_calls":0,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
