#!/usr/bin/env python3
"""Gate 9: independent implementation/no-code claim separation."""
from __future__ import annotations
import argparse,copy,hashlib,json,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.independent_no_code_backend_acceptance import FULL,IMPLEMENTATION,build_acceptance,compile_acceptance,inspect_acceptance,load
SOURCE=ROOT/"examples/round640_no_code_acceptance/policy.json";NAMES=["builtin-architecture-contract","canonical-trajectory-tensorizer","builtin-physical-recurrent-model","platform-owned-training-engine","platform-owned-initial-checkpoint","platform-owned-evaluation-lifecycle","platform-owned-compute-portability","platform-owned-single-command-job"];PATHS={f"gate_{i+1}":ROOT/f"data/round-640-{name}-evidence.json" for i,name in enumerate(NAMES)}
def rejects(action:Callable[[],Any])->bool:
    try:action()
    except ContractValidationError:return True
    return False
def identity(v:dict[str,Any])->str:return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path);a=p.parse_args();raw=load(SOURCE);evidence={name:load(path) for name,path in PATHS.items()};hashes={name:hashlib.sha256(path.read_bytes()).hexdigest() for name,path in PATHS.items()};checks={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate9-") as directory:
        package=Path(directory)/"package";report=build_acceptance(SOURCE,PATHS,package)["report"]
        checks["nominal_independent_audit"]=report["schema"]=="worldmodel.independent-no-code-backend-acceptance-report.v1"
        checks["all_evidence_bound"]=report["evidence_identities"]==raw["required_evidence_identities"] and report["evidence_file_sha256"]==hashes
        checks["focused_checks_exact"]=report["focused_checks_bound"]==128
        checks["implementation_requirements_complete"]=report["implementation_requirements_passed"]==report["implementation_requirements_total"]==10 and all(report["implementation_requirements"].values())
        checks["full_journey_not_fabricated"]=report["full_journey_requirements_passed"]==0 and report["full_journey_requirements_total"]==6 and not any(report["full_journey_requirements"].values())
        checks["verdicts_separated"]=report["implementation_verdict"]=="no_code_implementation_ready_external_execution_required" and report["full_journey_verdict"]=="not_accepted_external_execution_missing"
        checks["open_requirements_exact"]=report["open_requirements"]==FULL
        checks["zero_code_and_execution"]=report["user_callbacks_required"]==0 and report["user_source_files_required"]==0 and all(report[key] in (False,0) for key in ["actual_training_executed","optimizer_steps","checkpoint_writes","external_evaluation_performed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized"])
        changed=copy.deepcopy(evidence);changed["gate_1"]["evidence_identity"]="0"*64;checks["evidence_substitution_rejected"]=rejects(lambda:compile_acceptance(raw,changed,hashes))
        changed=copy.deepcopy(raw);values=list(changed["required_evidence_identities"].items());changed["required_evidence_identities"]={key:value for key,value in reversed(values)};checks["gate_order_rejected"]=rejects(lambda:compile_acceptance(changed,evidence,hashes))
        changed=copy.deepcopy(raw);changed["implementation_requirements"].pop();checks["implementation_omission_rejected"]=rejects(lambda:compile_acceptance(changed,evidence,hashes))
        changed=copy.deepcopy(raw);changed["full_journey_requirements"].pop();checks["journey_omission_rejected"]=rejects(lambda:compile_acceptance(changed,evidence,hashes))
        changed=copy.deepcopy(raw);changed["verdicts"]["implementation_ready"]="independent_no_code_journey_accepted";checks["verdict_escalation_rejected"]=rejects(lambda:compile_acceptance(changed,evidence,hashes))
        changed=copy.deepcopy(raw);changed["authority"]["external_dataset_present"]=True;checks["dataset_claim_rejected"]=rejects(lambda:compile_acceptance(changed,evidence,hashes))
        changed=copy.deepcopy(raw);changed["authority"]["training_execution_permitted"]=True;checks["training_authority_rejected"]=rejects(lambda:compile_acceptance(changed,evidence,hashes))
        (package/"acceptance_report.json").write_text("{}");checks["package_tamper_rejected"]=rejects(lambda:inspect_acceptance(package,SOURCE,PATHS))
    if len(checks)!=16 or not all(checks.values()):raise AssertionError(f"Gate 9 differs: {checks}")
    result={"schema":"worldmodel.round640.independent-no-code-backend-acceptance-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,"checks":checks,"checks_passed":16,"checks_total":16,"acceptance_report_id":report["acceptance_report_id"],"focused_checks_bound":128,"implementation_requirements_passed":10,"implementation_requirements_total":10,"full_journey_requirements_passed":0,"full_journey_requirements_total":6,"implementation_verdict":report["implementation_verdict"],"full_journey_verdict":report["full_journey_verdict"],"user_callbacks_required":0,"user_source_files_required":0,"actual_training_executed":False,"optimizer_steps":0,"checkpoint_writes":0,"external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
