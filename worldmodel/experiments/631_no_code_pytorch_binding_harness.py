#!/usr/bin/env python3
"""Gate-9 configuration-only real-PyTorch training binding audit."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any,Callable

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_training_binding import bind_body_conditioned_training_job,inspect_body_conditioned_training_binding  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402

JOB=ROOT/"examples/round631_body_conditioned_training/job.json"
PACKAGE=ROOT/"packages/round-631-body-conditioned-pytorch-binding"


def refused(call:Callable[[],Any])->bool:
    try:call()
    except ContractValidationError:return True
    return False


def mutate(source:dict[str,Any],path:Path,change:Callable[[dict[str,Any]],None])->Path:
    value=copy.deepcopy(source);change(value);path.write_text(json.dumps(value,sort_keys=True)+"\n",encoding="utf-8");return path


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();job=json.loads(JOB.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round631-gate9-a-") as left_raw,tempfile.TemporaryDirectory(dir=ROOT,prefix="round631-gate9-b-") as right_raw:
      left,right=Path(left_raw),Path(right_raw);a=bind_body_conditioned_training_job(JOB,left/"binding");b=bind_body_conditioned_training_job(JOB,right/"binding");installed=inspect_body_conditioned_training_binding(PACKAGE)
      deterministic=a["binding_id"]==b["binding_id"]==installed["binding_id"] and all((left/"binding"/p.name).read_bytes()==(right/"binding"/p.name).read_bytes()==(PACKAGE/p.name).read_bytes() for p in (left/"binding").iterdir())
      probe=a["probe"];shapes=probe["output_shapes"]
      tampered=left/"tampered";shutil.copytree(PACKAGE,tampered);(tampered/"initialized_model.safetensors").write_bytes(b"tampered")
      controls={"checkpoint_tamper_refused":refused(lambda:inspect_body_conditioned_training_binding(tampered))}
      cases={
        "family":lambda x:x["model"].update(family="unregistered"),
        "tensor_capacity":lambda x:x["tensor_contract"].update(bodies=15),
        "analytic_required":lambda x:x["model"].update(analytic_proposal_required=False),
        "serialization":lambda x:x.update(serialization="pickle"),
        "optimizer":lambda x:x["optimizer"].update(id="sgd"),
        "authority":lambda x:x["authority"].update(training_executed=True),
      }
      for name,change in cases.items():controls[name+"_refused"]=refused(lambda name=name,change=change:bind_body_conditioned_training_job(mutate(job,left/(name+".json"),change),left/(name+"-out")))
      existing=left/"existing";existing.mkdir();controls["existing_output_refused"]=refused(lambda:bind_body_conditioned_training_job(JOB,existing));controls["path_escape_refused"]=refused(lambda:bind_body_conditioned_training_job(JOB,ROOT.parent/"round631-gate9-escape"))
      cli=subprocess.run([sys.executable,str(ROOT/"bind_body_conditioned_training.py"),"--help"],capture_output=True,text=True)
      checks={
        "job_selects_body_conditioned_family":job["model"]["family"]=="body-conditioned-physics-graph-core",
        "configuration_only_cli_available":cli.returncode==0 and "--job" in cli.stdout and "--output" in cli.stdout,
        "real_graph_parameter_count":a["parameter_count"]==893476,
        "real_graph_state_tensors_serialized":a["state_tensor_count"]==123,
        "forward_shape_probe_executed":probe["forward_calls"]==1,
        "backward_shape_probe_executed":probe["backward_calls"]==1,
        "synthetic_probe_loss_finite":probe["loss_finite"] is True,
        "next_body_shape_closed":shapes["next_body"]==[2,16,13],
        "event_shapes_closed":shapes["contact_mode_logits"]==[2,32,3] and shapes["constraint_violation_logits"]==[2,16,4],
        "uncertainty_shape_closed":shapes["aleatoric_scale"]==[2,16,12],
        "value_feasibility_shapes_closed":shapes["goal_conditioned_action_value"]==[2,1] and shapes["feasibility_logit"]==[2,1],
        "zero_user_rows_consumed":probe["dataset_rows_consumed"]==0 and a["status"]["dataset_rows_consumed"]==0,
        "zero_optimizer_steps":probe["optimizer_steps"]==0 and a["status"]["optimizer_steps"]==0,
        "zero_training_calls":a["status"]["training_calls"]==0 and a["status"]["training_executed"] is False,
        "safetensors_roundtrip_verified":a["status"]["safetensors_roundtrip_verified"] is True and len(a["checkpoint_sha256"])==64,
        "relocation_and_package_deterministic":deterministic,
        "no_code_edits_required":a["status"]["configured_without_code_edits"] is True,
        "no_simulation_hardware_or_execution_authority":all(a["status"][x] is False for x in ("evaluated","simulation_eligible","hardware_approved","execution_authorized")),
        "all_tamper_and_contract_controls_refused":all(controls.values()),
      }
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round631.no-code-pytorch-binding-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,"job_sha256":hashlib.sha256(JOB.read_bytes()).hexdigest(),"binding_id":installed["binding_id"],"checkpoint_sha256":installed["checkpoint_sha256"],"model_parameters":installed["parameter_count"],"state_tensor_count":installed["state_tensor_count"],"probe":installed["probe"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed":0,"backward_shape_probes":1,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())
