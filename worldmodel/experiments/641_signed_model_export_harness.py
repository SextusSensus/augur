#!/usr/bin/env python3
"""Round 641 Gate 8 signed non-executable export Gauntlet."""
from __future__ import annotations
import copy,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_signed_model_export import EVIDENCE_FILES,build_export,compile_export,inspect_export
CHECKPOINT=ROOT/"packages/round-641-post-step-checkpoint";PACKAGE=ROOT/"packages/round-641-signed-model-export";EVIDENCE=ROOT/"data/round-641-signed-model-export-evidence.json"
def main()->int:
    result=build_export(CHECKPOINT,ROOT/"data",PACKAGE);record=result["export"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    check("signature_verified",result["signature_verified"] is True)
    check("inference_payload_complete",set(result["package"]["files"])=={"model.safetensors","model_card.json","evaluation_summary.json","export.json"})
    check("model_bytes_preserved",(PACKAGE/"model.safetensors").read_bytes()==(CHECKPOINT/"model.safetensors").read_bytes())
    check("seven_gate_evidence_bound",set(record["evidence_identity_by_gate"])==set(EVIDENCE_FILES))
    check("checkpoint_lineage_bound",record["checkpoint_id"]==json.loads((CHECKPOINT/"checkpoint.json").read_text())["checkpoint_id"])
    check("nonexecutable_only",record["contains_executable_payloads"] is False and not any(path.suffix in {".py",".pkl",".pt"} for path in PACKAGE.iterdir()))
    check("optimizer_rng_sampler_excluded",record["contains_optimizer_state"] is record["contains_rng_state"] is record["contains_sampler_state"] is False)
    check("probe_status_unavoidable",record["readiness_status"]=="contract_probe_not_deployable" and json.loads((PACKAGE/"model_card.json").read_text())["readiness_status"]=="contract_probe_not_deployable")
    check("deployment_authority_absent",record["deployment_approved"] is False and record["physical_execution_authorized"] is False)
    check("evaluation_summary_honest",json.loads((PACKAGE/"evaluation_summary.json").read_text())["metrics_are_contract_probes"] is True)
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);copied=temp/"model-tamper";shutil.copytree(PACKAGE,copied);payload=bytearray((copied/"model.safetensors").read_bytes());payload[-1]^=1;(copied/"model.safetensors").write_bytes(payload)
        try:inspect_export(copied,CHECKPOINT,ROOT/"data");model_tamper=False
        except ContractValidationError:model_tamper=True
        check("model_tampering_rejected",model_tamper)
        copied=temp/"signature-tamper";shutil.copytree(PACKAGE,copied);value=json.loads((copied/"export.json").read_text());value["signature_hex"]="0"*128;(copied/"export.json").write_bytes(canonical(value));files={p.name:__import__("hashlib").sha256(p.read_bytes()).hexdigest() for p in copied.iterdir() if p.name!="artifact_manifest.json"};manifest=json.loads((copied/"artifact_manifest.json").read_text());manifest["files"]=files;(copied/"artifact_manifest.json").write_bytes(canonical(manifest))
        try:inspect_export(copied,CHECKPOINT,ROOT/"data");signature_tamper=False
        except ContractValidationError:signature_tamper=True
        check("signature_tampering_rejected",signature_tamper)
        evidence_copy=temp/"evidence";evidence_copy.mkdir()
        for name in EVIDENCE_FILES.values():shutil.copy2(ROOT/"data"/name,evidence_copy/name)
        value=json.loads((evidence_copy/EVIDENCE_FILES["authorization"]).read_text());value["checks_passed"]=15;(evidence_copy/EVIDENCE_FILES["authorization"]).write_bytes(canonical(value))
        try:compile_export(CHECKPOINT,evidence_copy);evidence_tamper=False
        except ContractValidationError:evidence_tamper=True
        check("evidence_tampering_rejected",evidence_tamper)
        copied_checkpoint=temp/"checkpoint";shutil.copytree(CHECKPOINT,copied_checkpoint);value=json.loads((copied_checkpoint/"checkpoint.json").read_text());value["checkpoint_id"]="0"*64;(copied_checkpoint/"checkpoint.json").write_bytes(canonical(value))
        try:compile_export(copied_checkpoint,ROOT/"data");checkpoint_tamper=False
        except ContractValidationError:checkpoint_tamper=True
        check("checkpoint_substitution_rejected",checkpoint_tamper)
        cli=temp/"cli";completed=subprocess.run([sys.executable,str(ROOT/"build_platform_owned_signed_model_export.py"),"--checkpoint",str(CHECKPOINT),"--evidence-dir",str(ROOT/"data"),"--output",str(cli)],cwd=temp,capture_output=True,text=True);check("cli_and_relocation_pass",completed.returncode==0 and inspect_export(cli,CHECKPOINT,ROOT/"data")["export"]==record)
        replay=temp/"replay";build_export(CHECKPOINT,ROOT/"data",replay);check("export_replay_byte_exact",all((PACKAGE/name).read_bytes()==(replay/name).read_bytes() for name in set(result["package"]["files"])|{"artifact_manifest.json"}))
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.signed-model-export-evidence.v1","round":641,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"export_id":record["export_id"],"checkpoint_id":record["checkpoint_id"],"signature_verified":True,"readiness_status":record["readiness_status"],"contains_executable_payloads":False,"authentic_external_training_claimed":False,"authentic_external_evaluation_claimed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=__import__("hashlib").sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())
