#!/usr/bin/env python3
"""Gate 7: deterministic CPU verification and fail-closed device routing."""
from __future__ import annotations
import argparse,copy,hashlib,json,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.platform_owned_compute_portability import build_compute_report,compile_compute_report,inspect_compute_report,load,route_device
SOURCE=ROOT/"examples/round640_compute_portability/compute.json";FORWARD=ROOT/"packages/round-640-builtin-physical-recurrent-model-report/forward_report.json";LIFECYCLE=ROOT/"packages/round-640-platform-owned-evaluation-lifecycle/evaluation_lifecycle.json";ARCH=ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json";TENSORS=ROOT/"packages/round-640-canonical-revision-trajectory-tensors/canonical_tensors.json"
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw,forward,lifecycle,arch,tensors=load(SOURCE),load(FORWARD),load(LIFECYCLE),load(ARCH),load(TENSORS);checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate7-") as directory:
        package=Path(directory)/"package";report=build_compute_report(SOURCE,FORWARD,LIFECYCLE,ARCH,TENSORS,package)["report"]
        checks["nominal_compute_report"]=report["schema"]=="worldmodel.platform-owned-compute-portability-report.v1" and report["cpu_reference_verified"]
        checks["exact_reference_digests"]=report["cpu_state_digest"]==forward["state_mean_digest"] and report["cpu_event_digest"]==forward["event_logits_mean_digest"]
        checks["environment_and_capabilities_explicit"]=set(report["environment"])=={"operating_system","machine","python","torch","torch_cuda_build"} and report["capabilities"]["cpu_available"] and report["capabilities"]["cpu_verified"]
        checks["auto_routes_verified_cpu"]=route_device("auto",report["capabilities"])=="cpu" and report["selected_default_device"]=="cpu"
        checks["explicit_cpu_routes"]=route_device("cpu",report["capabilities"])=="cpu"
        checks["unavailable_cuda_rejected"]=rejects(lambda:route_device("cuda",{"cuda_available":False,"cuda_verified":False}))
        checks["unverified_cuda_rejected"]=rejects(lambda:route_device("cuda",{"cuda_available":True,"cuda_verified":False}))
        checks["verified_cuda_route_defined"]=route_device("cuda",{"cuda_available":True,"cuda_verified":True})=="cuda"
        checks["unknown_device_rejected"]=rejects(lambda:route_device("tpu",{}))
        checks["no_accelerator_or_training_execution"]=report["capabilities"]["accelerator_allocations"]==0 and report["accelerator_forward_calls"]==0 and report["cuda_claim"]=="unverified-not-executed" and all(report[key] in (False,0) for key in ["training_calls","optimizer_steps","checkpoint_writes","actual_training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"])
        changed=copy.deepcopy(forward);changed["forward_report_id"]="0"*64;checks["forward_substitution_rejected"]=rejects(lambda:compile_compute_report(raw,changed,lifecycle,arch,tensors))
        changed=copy.deepcopy(lifecycle);changed["compiled_lifecycle_id"]="0"*64;checks["lifecycle_substitution_rejected"]=rejects(lambda:compile_compute_report(raw,forward,changed,arch,tensors))
        changed=copy.deepcopy(raw);changed["devices"]["cpu"]["deterministic_required"]=False;checks["device_policy_mutation_rejected"]=rejects(lambda:compile_compute_report(changed,forward,lifecycle,arch,tensors))
        changed=copy.deepcopy(raw);changed["routing"]["unverified_device"]="allow";checks["routing_weakening_rejected"]=rejects(lambda:compile_compute_report(changed,forward,lifecycle,arch,tensors))
        changed=copy.deepcopy(raw);changed["authority"]["accelerator_execution_permitted"]=True;checks["accelerator_authority_rejected"]=rejects(lambda:compile_compute_report(changed,forward,lifecycle,arch,tensors))
        (package/"compute_report.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_compute_report(package,SOURCE,FORWARD,LIFECYCLE,ARCH,TENSORS))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 7 differs: {checks}")
    result={"schema":"worldmodel.round640.platform-owned-compute-portability-evidence.v1","status":"pass","seal_gate":7,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"compute_report_id":report["compute_report_id"],"selected_default_device":report["selected_default_device"],"cpu_reference_verified":True,"cuda_available":report["capabilities"]["cuda_available"],"cuda_verified":False,"cuda_claim":"unverified-not-executed","accelerator_allocations":0,"user_device_code_required":False,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
