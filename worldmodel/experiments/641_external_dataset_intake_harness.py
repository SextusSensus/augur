#!/usr/bin/env python3
"""Round 641 Gate 2 external causal-dataset intake Gauntlet."""
from __future__ import annotations
import copy, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_external_dataset_intake import build_intake, compile_intake, inspect_intake, validate_dataset
from src.platform_owned_training_execution_authorization import PHRASE, build_authorization, compile_authorization

EVIDENCE = ROOT / "data/round-641-external-dataset-intake-evidence.json"

def fixture() -> dict:
    base = json.loads((ROOT / "examples/round639_revision_batch/batch.json").read_text())
    groups = []
    roles = ("train", "validation", "calibration", "test")
    for index, role in enumerate(roles):
        source = copy.deepcopy(base["causal_groups"][index % 2]); prefix = f"probe-{role}"
        source.update({"causal_group_id": prefix + "-group", "episode_id": prefix + "-episode", "environment_id": prefix + "-environment", "session_id": prefix + "-session", "source_id": prefix + "-source", "lifecycle_role": role})
        groups.append(source)
    return {"schema":"worldmodel.external-causal-trajectory-dataset.v1","dataset_id":"contract-probe-not-authentic-external-evidence","source":{"provider":"round641-contract-probe","license":"test-only","collected_at_utc":"2026-08-18T12:00:00Z","source_id":"probe-source-root"},"units":base["units"],"horizon_steps":base["horizon_steps"],"step_seconds":base["step_seconds"],"state_components":base["state_components"],"action_width":base["action_width"],"causal_groups":groups,"authority":{"declared_external":True,"repository_fixture":False,"training_executed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}}

def rejected_dataset(value: dict) -> bool:
    try: validate_dataset(value)
    except ContractValidationError: return True
    return False

def main() -> int:
    checks=[]
    def check(name, passed): checks.append({"name":name,"passed":bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory); dataset_path=temp/"dataset.json"; dataset=fixture(); dataset_path.write_bytes(canonical(dataset))
        request=json.loads((ROOT/"examples/round641_execution_authorization/request.json").read_text()); request["dataset"]={"path":str(dataset_path),"sha256":hashlib.sha256(dataset_path.read_bytes()).hexdigest(),"bytes":dataset_path.stat().st_size,"declared_external":True,"repository_fixture":False}; request["training"]["maximum_optimizer_steps"]=17; request["authorization"]={"requested_by":"round641-contract-probe","accepted_at_utc":"2026-08-18T12:00:00Z","phrase":PHRASE,"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_test":True}; request_path=temp/"request.json"; request_path.write_bytes(canonical(request)); auth_package=temp/"authorization"; auth=build_authorization(request_path,auth_package)["authorization"]
        intake_package=temp/"intake"; record=build_intake(dataset_path,auth_package,request_path,intake_package)["intake"]
        check("four_lifecycle_roles_ingested",record["role_counts"]=={"train":1,"validation":1,"calibration":1,"test":1})
        check("five_key_role_isolation",record["role_isolation_keys"]==["causal_group_id","episode_id","environment_id","session_id","source_id"])
        check("paired_causal_groups_preserved",record["causal_group_count"]==4 and all(len(group["branches"])==2 for group in record["public_groups"]))
        check("semantic_coverage_preserved",record["embodiment_count"]==2 and record["regime_coverage"]==["contact","obstacle"])
        test_group=next(group for group in record["public_groups"] if group["lifecycle_role"]=="test")
        check("blind_test_targets_redacted",record["blind_test_targets_exposed"] is False and all("targets" not in branch and "target_commitment" in branch for branch in test_group["branches"]))
        check("non_test_targets_available",all("targets" in branch for group in record["public_groups"] if group["lifecycle_role"]!="test" for branch in group["branches"]))
        check("authorization_content_bound",record["dataset_sha256"]==auth["dataset_sha256"] and record["authorization_id"]==auth["authorization_id"])
        check("zero_user_loader_code",record["user_loader_code_required"] is False and record["user_callbacks_required"]==0)
        check("zero_execution",record["rows_consumed_for_training"]==record["optimizer_steps"]==record["checkpoint_writes"]==0 and record["actual_training_executed"] is False)
        changed=copy.deepcopy(dataset); changed["causal_groups"][1]["episode_id"]=changed["causal_groups"][0]["episode_id"]; check("role_leakage_rejected",rejected_dataset(changed))
        changed=copy.deepcopy(dataset); changed["causal_groups"][0]["branches"][1]["intervention"]=changed["causal_groups"][0]["branches"][0]["intervention"]; check("causal_collapse_rejected",rejected_dataset(changed))
        changed=copy.deepcopy(dataset); changed["causal_groups"][0]["history"][0][0]=float("nan"); check("nonfinite_state_rejected",rejected_dataset(changed))
        changed=copy.deepcopy(dataset); changed["units"]["position"]="cm"; check("unit_substitution_rejected",rejected_dataset(changed))
        changed_auth=copy.deepcopy(auth); changed_auth["dataset_sha256"]="0"*64
        try: compile_intake(dataset,changed_auth); mismatch=False
        except ContractValidationError: mismatch=True
        check("authorization_substitution_rejected",mismatch)
        cli_output=temp/"cli-intake"; completed=subprocess.run([sys.executable,str(ROOT/"build_platform_owned_external_dataset_intake.py"),"--dataset",str(dataset_path),"--authorization-package",str(auth_package),"--authorization-request",str(request_path),"--output",str(cli_output)],cwd=temp,capture_output=True,text=True); check("cli_and_relocation_pass",completed.returncode==0 and inspect_intake(cli_output,dataset_path,auth_package,request_path)["intake"]==record)
        copied=temp/"tampered"; shutil.copytree(intake_package,copied); (copied/"dataset_intake.json").write_text("{}")
        try: inspect_intake(copied,dataset_path,auth_package,request_path); tamper=False
        except ContractValidationError: tamper=True
        check("package_tampering_rejected",tamper)
    passed=sum(bool(item["passed"]) for item in checks); evidence={"schema":"worldmodel.round641.external-dataset-intake-evidence.v1","round":641,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"intake_id":record["intake_id"],"authorization_id":record["authorization_id"],"contract_probe_only":True,"authentic_external_dataset_claimed":False,"blind_test_targets_exposed":False,"rows_consumed_for_training":0,"optimizer_steps":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}; evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest(); EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16: raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__": raise SystemExit(main())
