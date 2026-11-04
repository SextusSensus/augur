#!/usr/bin/env python3
"""Gate-8 typed counterfactual actions, causal branches, abstention, and no-dispatch audit."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

import torch

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.body_conditioned_counterfactual_action_interface import build_counterfactual_action_package, execute_counterfactual_action_request, inspect_counterfactual_action_package, validate_action_request
from src.body_conditioned_environment_graph_adapter import inspect_graph_adapter_package
from src.body_conditioned_environment_inference import inspect_environment_inference_package
from src.contracts import ContractValidationError

GRAPH=ROOT/"packages/round-634-body-conditioned-environment-graph"; MEMORY=ROOT/"packages/round-634-environment-memory/final-state.json"; ADAPTER=ROOT/"examples/round634_graph_adapter/adapter.json"
INFERENCE=ROOT/"packages/round-634-reasoning-core-inference"; CHECKPOINT=ROOT/"packages/round-633-body-conditioned-initial-checkpoint"; BINDING=ROOT/"packages/round-631-body-conditioned-pytorch-binding"
JOB=ROOT/"examples/round631_body_conditioned_training/job.json"; INFERENCE_CONFIG=ROOT/"examples/round634_reasoning_inference/inference.json"; REQUEST=ROOT/"examples/round634_counterfactual_action/request.json"; PACKAGE=ROOT/"packages/round-634-counterfactual-action-proposals"

def refused(function: Callable[[], Any]) -> bool:
    try: function()
    except (ContractValidationError, ValueError, KeyError, RuntimeError): return True
    return False

def inspect(package: Path): return inspect_counterfactual_action_package(package,GRAPH,MEMORY,ADAPTER,INFERENCE,CHECKPOINT,BINDING,JOB,INFERENCE_CONFIG,REQUEST)

def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args()
    current=inspect(PACKAGE);request=json.loads(REQUEST.read_text());graph=inspect_graph_adapter_package(GRAPH,MEMORY,ADAPTER);inference=inspect_environment_inference_package(INFERENCE,GRAPH,MEMORY,ADAPTER,CHECKPOINT,BINDING,JOB,INFERENCE_CONFIG)
    controls={}
    attacks={
      "stale_state":lambda x:x.update(request_timestamp_ns=x["environment_timestamp_ns"]+x["maximum_state_age_ns"]+1),
      "wrong_state_identity":lambda x:x.update(environment_state_id="0"*64),
      "wrong_capability_manifest":lambda x:x.update(capability_manifest_sha256="0"*64),
      "candidate_out_of_bounds":lambda x:x["candidates"][0].update(values=[1.0,0.0]),
      "duplicate_candidate_id":lambda x:x["candidates"][1].update(candidate_id=x["candidates"][0]["candidate_id"]),
      "duplicate_candidate_vector":lambda x:x["candidates"][1].update(values=x["candidates"][0]["values"]),
      "too_few_candidates":lambda x:x.update(candidates=x["candidates"][:7]),
      "raw_actuator_request":lambda x:x["authority"].update(raw_actuator_values_requested=True),
      "dispatch_request":lambda x:x["authority"].update(dispatch_requested=True),
    }
    for name,mutate in attacks.items():
        changed=copy.deepcopy(request);mutate(changed);controls[name+"_refused"]=refused(lambda changed=changed:validate_action_request(changed) if name not in {"wrong_state_identity","wrong_capability_manifest"} else execute_counterfactual_action_request(graph,inference,CHECKPOINT,JOB,changed))
    unsafe=copy.deepcopy(graph);unsafe["tensors"]={name:value.clone() for name,value in graph["tensors"].items()};unsafe["tensors"]["body_uncertainty"][0,12]=0.1
    controls["unsafe_uncertainty_abstained"]=refused(lambda:execute_counterfactual_action_request(unsafe,inference,CHECKPOINT,JOB,request))
    untrained_authority=copy.deepcopy(inference);untrained_authority["status"]["decision_eligible"]=True
    controls["upstream_authority_escalation_refused"]=refused(lambda:execute_counterfactual_action_request(graph,untrained_authority,CHECKPOINT,JOB,request))
    unsupported=copy.deepcopy(request);unsupported["supported_capabilities"]=[];unsupported_result=execute_counterfactual_action_request(graph,inference,CHECKPOINT,JOB,unsupported)
    controls["unsupported_capability_abstained"]=unsupported_result["proposal"]["status"]=="abstain" and unsupported_result["proposal"]["selected_proposal"] is None
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round634-counterfactual-") as directory:
        temp=Path(directory);first=build_counterfactual_action_package(GRAPH,MEMORY,ADAPTER,INFERENCE,CHECKPOINT,BINDING,JOB,INFERENCE_CONFIG,REQUEST,temp/"first");second=build_counterfactual_action_package(GRAPH,MEMORY,ADAPTER,INFERENCE,CHECKPOINT,BINDING,JOB,INFERENCE_CONFIG,REQUEST,temp/"second")
        deterministic=all((temp/"first"/item.name).read_bytes()==(temp/"second"/item.name).read_bytes()==(PACKAGE/item.name).read_bytes() for item in (temp/"first").iterdir())
        for key,file in (("proposal_tamper_refused","proposal.json"),("lineage_tamper_refused","lineage.json"),("terminal_tamper_refused","terminal-consequences.safetensors"),("status_tamper_refused","status.json")):
            damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect(damaged))
    proposal=current["proposal"];lineage=current["lineage"];terminal=current["terminal_tensors"];receipts=[receipt for branch in lineage["branch_receipts"] for receipt in branch]
    text=(PACKAGE/"proposal.json").read_text()+(PACKAGE/"lineage.json").read_text()
    final=terminal["next_body_mean"][:,1,:3]
    checks={
      "eight_typed_distinct_candidates":current["manifest"]["candidate_count"]==8 and len(set(lineage["action_receipts"]))==8,
      "eight_recurrent_causal_steps":lineage["horizon"]==8 and all(len(branch)==8 for branch in lineage["branch_receipts"]),
      "si_body_frame_action_semantics":request["action_semantics"]["type"]=="body-frame-planar-acceleration-proposal" and request["action_semantics"]["units"]=="m/s^2",
      "state_capability_and_controlled_body_bound":lineage["parent_state_receipt"]==request["environment_state_id"] and request["controlled_body_id"] in graph["metadata"]["body_ids"],
      "three_explicit_epistemic_members":lineage["epistemic_member_identities"]==[0,1,2],
      "sixty_four_unique_branch_receipts":len(receipts)==len(set(receipts))==64,
      "action_conditioned_terminal_states_diverge":float(torch.max(torch.cdist(final,final)))>1e-6,
      "finite_terminal_consequences":all(bool(torch.isfinite(value).all()) for value in terminal.values()),
      "one_receipt_only_proposal_selected":proposal["status"]=="proposal_selected" and set(proposal["selected_proposal"])=={"candidate_id","action_receipt","terminal_branch_receipt"},
      "all_candidates_retain_consequence_evidence":len(proposal["candidates"])==8 and all("robust_score" in row and "epistemic_scale" in row and "aleatoric_scale" in row and "maximum_constraint_probability" in row for row in proposal["candidates"]),
      "no_raw_action_vector_in_outputs":"\"values\":" not in text and "\"model_channel_indices\":" not in text,
      "no_actuator_or_dispatch_output":not proposal["raw_actuator_values_returned"] and not proposal["dispatch_performed"],
      "stale_capability_uncertainty_abstention":controls["stale_state_refused"] and controls["unsupported_capability_abstained"] and controls["unsafe_uncertainty_abstained"],
      "all_schema_lineage_authority_tamper_attacks_refused":all(controls.values()),
      "byte_deterministic_counterfactual_package":deterministic,
      "initialized_untrained_boundary_explicit":current["status"]["initialized_untrained_model"] and not current["status"]["training_executed"],
      "not_decision_eligible":not proposal["decision_eligible"] and not current["status"]["decision_eligible"],
      "no_simulation_hardware_execution_authority":not any(current["status"][name] for name in ("simulation_eligible","hardware_approved","execution_authorized","physical_execution_authorized")),
      "raw_modalities_not_introduced":"image" not in text.lower() and "video" not in text.lower(),
      "checkpoint_and_upstream_inference_bound":current["manifest"]["checkpoint_model_sha256"]=="79a80413135406f58de2572e19300024e58bcfb80565a143d3c6504106871b03" and current["manifest"]["inference_manifest_sha256"]==hashlib.sha256((INFERENCE/"artifact_manifest.json").read_bytes()).hexdigest(),
    }
    checks={name:bool(value) for name,value in checks.items()}
    if not all(checks.values()):raise AssertionError({name:value for name,value in checks.items() if not value})
    result={"schema":"worldmodel.round634.counterfactual-action-interface-evidence.v1","status":"pass","seal_gate":8,"seal_gate_closed":True,"package_id":current["manifest"]["package_id"],"candidate_count":8,"horizon_steps":8,"branch_step_receipts":64,"proposal_fields":["candidate_id","action_receipt","terminal_branch_receipt"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_actuator_values_returned":False,"dispatch_performed":False,"actual_training_executed":False,"decision_eligible":False,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered)
    else:print(rendered,end="")
    return 0

if __name__=="__main__":raise SystemExit(main())
