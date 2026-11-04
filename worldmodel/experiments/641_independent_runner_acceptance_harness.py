#!/usr/bin/env python3
"""Round 641 Gate 9 independent runner acceptance Gauntlet."""
from __future__ import annotations
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.independent_executable_runner_acceptance import build_acceptance,compile_acceptance,inspect_acceptance
from src.platform_owned_signed_model_export import EVIDENCE_FILES
EXPORT=ROOT/"packages/round-641-signed-model-export";PACKAGE=ROOT/"packages/round-641-independent-runner-acceptance";EVIDENCE=ROOT/"data/round-641-independent-runner-acceptance-evidence.json"
def main()->int:
    acceptance=build_acceptance(ROOT/"data",EXPORT,PACKAGE)["acceptance"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    check("all_implementation_requirements_pass",acceptance["implementation_requirements_passed"]==acceptance["implementation_requirements_total"]==11)
    check("all_external_requirements_remain_open",acceptance["external_journey_requirements_passed"]==0 and acceptance["external_journey_requirements_total"]==8)
    check("implementation_verdict_exact",acceptance["implementation_verdict"]=="executable_no_code_runner_ready_external_execution_required")
    check("full_journey_refused",acceptance["full_journey_verdict"]=="not_accepted_external_execution_missing")
    check("eight_evidence_records_bound",len(acceptance["evidence_identity_by_gate"])==8)
    check("exact_resume_accepted",acceptance["implementation_requirements"]["atomic_exact_checkpoint_resume"])
    check("arbitrary_microbatch_accepted",acceptance["implementation_requirements"]["arbitrary_microbatch_runtime"])
    check("blind_lifecycle_accepted",acceptance["implementation_requirements"]["postfreeze_calibration_and_single_use_test"])
    check("probe_escalation_refused",acceptance["implementation_requirements"]["probe_status_cannot_escalate"] and not acceptance["external_journey_requirements"]["deployable_readiness_status"])
    check("physical_authority_absent",acceptance["deployment_approved"] is acceptance["physical_execution_authorized"] is False)
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);evidence_copy=temp/"evidence";evidence_copy.mkdir()
        for name in [*EVIDENCE_FILES.values(),"round-641-signed-model-export-evidence.json"]:shutil.copy2(ROOT/"data"/name,evidence_copy/name)
        value=json.loads((evidence_copy/EVIDENCE_FILES["sampler"]).read_text());value["checks_passed"]=15;(evidence_copy/EVIDENCE_FILES["sampler"]).write_bytes(canonical(value))
        try:compile_acceptance(evidence_copy,EXPORT);evidence_tamper=False
        except ContractValidationError:evidence_tamper=True
        check("evidence_tampering_rejected",evidence_tamper)
        export_copy=temp/"export";shutil.copytree(EXPORT,export_copy);value=json.loads((export_copy/"export.json").read_text());value["readiness_status"]="deployable";(export_copy/"export.json").write_bytes(canonical(value))
        try:compile_acceptance(ROOT/"data",export_copy);status=False
        except ContractValidationError:status=True
        check("readiness_escalation_rejected",status)
        copied=temp/"acceptance";shutil.copytree(PACKAGE,copied);value=json.loads((copied/"runner_acceptance.json").read_text());value["full_journey_verdict"]="accepted";(copied/"runner_acceptance.json").write_bytes(canonical(value))
        try:inspect_acceptance(copied,ROOT/"data",EXPORT);verdict=False
        except ContractValidationError:verdict=True
        check("verdict_escalation_rejected",verdict)
        copied=temp/"package-tamper";shutil.copytree(PACKAGE,copied);(copied/"runner_acceptance.json").write_text("{}")
        try:inspect_acceptance(copied,ROOT/"data",EXPORT);tamper=False
        except ContractValidationError:tamper=True
        check("package_tampering_rejected",tamper)
        cli=temp/"cli";completed=subprocess.run([sys.executable,str(ROOT/"build_independent_executable_runner_acceptance.py"),"--evidence-dir",str(ROOT/"data"),"--export-package",str(EXPORT),"--output",str(cli)],cwd=temp,capture_output=True,text=True);check("cli_and_relocation_pass",completed.returncode==0 and inspect_acceptance(cli,ROOT/"data",EXPORT)["acceptance"]==acceptance)
        replay=temp/"replay";build_acceptance(ROOT/"data",EXPORT,replay);check("acceptance_replay_byte_exact",all((PACKAGE/name).read_bytes()==(replay/name).read_bytes() for name in ("runner_acceptance.json","artifact_manifest.json")))
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.independent-runner-acceptance-evidence.v1","round":641,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"acceptance_id":acceptance["acceptance_id"],"implementation_verdict":acceptance["implementation_verdict"],"full_journey_verdict":acceptance["full_journey_verdict"],"implementation_requirements_passed":11,"external_journey_requirements_passed":0,"authentic_external_training_claimed":False,"authentic_external_evaluation_claimed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=__import__("hashlib").sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())
