from __future__ import annotations

import json,tempfile
from pathlib import Path
from src.round678_protected_comparison_custody import canonical_id,sha256
from src.round678_training_authorization_package import build_package
from src.round678_training_authorization_staging import Round678TrainingAuthorizationStagingError,stage

ROOT=Path(__file__).resolve().parent; MODULE=ROOT/"src/round678_training_authorization_staging.py"; RUNNER=ROOT/"stage_round678_training_authorizations.py"; OUT=ROOT/"build-round678-comparison/training-authorization-staging-preflight.json"
def main()->None:
    with tempfile.TemporaryDirectory(prefix="round678-auth-stage-") as temporary:
        temp=Path(temporary); true_manifest,true_auth=build_package(ROOT,authorized=True,authorized_by="development-preflight",independent_oversight_identity="development-oversight",campaign_nonce="true-preflight-nonce"); package=temp/"true-package"; package.mkdir(); (package/"authorization-package.json").write_text(json.dumps(true_manifest),encoding="utf-8")
        for name,record in true_auth.items():(package/name).write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
        destination=temp/"canonical-authorizations"; receipt=stage(ROOT,package,destination)
        repeat_rejected=False
        try:stage(ROOT,package,destination)
        except Round678TrainingAuthorizationStagingError:repeat_rejected=True
        false_manifest,false_auth=build_package(ROOT,authorized=False,authorized_by="development-preflight",independent_oversight_identity="development-oversight",campaign_nonce="false-preflight-nonce"); false_package=temp/"false-package"; false_package.mkdir(); (false_package/"authorization-package.json").write_text(json.dumps(false_manifest),encoding="utf-8")
        for name,record in false_auth.items():(false_package/name).write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
        false_rejected=False
        try:stage(ROOT,false_package,temp/"false-output")
        except Round678TrainingAuthorizationStagingError:false_rejected=True
        expected_ids={row["run_id"] for row in true_auth.values()}; staged_ids={path.stem for path in destination.glob("*.json") if path.name!="staging-receipt.json"}
        checks={"true_package_verified_and_staged":receipt["staged_run_count"]==4,"canonical_run_ids_exact":staged_ids==expected_ids,"all_source_and_staged_bytes_exact":receipt["all_bytes_exact"] and all(row["source_sha256"]==row["staged_sha256"] for row in receipt["staged"].values()),"completion_verifier_paths_exact":all((destination/f"{run_id}.json").is_file() for run_id in expected_ids),"false_draft_rejected":false_rejected,"repeat_staging_rejected":repeat_rejected,"staging_receipt_identity_exact":receipt["receipt_id"]==canonical_id({k:v for k,v in receipt.items() if k!="receipt_id"}),"no_optimizer_training_protected_or_hardware":receipt["optimizer_created"] is False and receipt["optimizer_steps_executed"]==0 and receipt["training_executed"] is False and receipt["protected_access_count"]==0 and receipt["hardware_dispatch_count"]==0,"runner_present":RUNNER.exists() and "stage(" in RUNNER.read_text(encoding="utf-8")}
    evidence={"schema":"worldmodel.round678.training-authorization-staging-preflight.v1","round":678,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"passed":all(checks.values()),"staging_module_sha256":sha256(MODULE),"staging_runner_sha256":sha256(RUNNER),"real_authorizations_staged":False,"optimizer_steps_executed":0,"training_executed":False,"hardware_dispatch_count":0,"percentage_awarded":0.0}; evidence["evidence_id"]=canonical_id(evidence); OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8"); print(json.dumps(evidence,indent=2))
    if not evidence["passed"]:raise SystemExit(1)
if __name__=="__main__":main()
