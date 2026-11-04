from __future__ import annotations
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from src.external_aloha_episode_split import ExternalAlohaEpisodeSplitError,materialize_external_aloha_episode_split
from src.variable_scene_reasoning_contract import canonical
GATE2=ROOT/"data/round-659-external-aloha-trajectory-audit-evidence.json"; POLICY=ROOT/"specs/round659_gate3_episode_split_commitment_policy.json"; CACHE=ROOT/"data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"
def build(gate2=GATE2,policy=POLICY,cache=CACHE): return materialize_external_aloha_episode_split(gate2,policy,cache)
def refused(fn):
    try: fn(); return False
    except (ExternalAlohaEpisodeSplitError,ValueError,OSError,KeyError): return True
def main()->int:
    data=CACHE/"data/chunk-000/file-000.parquet"; inputs=(GATE2,POLICY,data); before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}; result=build(); checks=[]
    def check(name,passed): checks.append({"name":name,"passed":bool(passed)})
    roles=result["role_certificates"]
    check("gate2_audit_evidence_and_receipt_are_exact",result["gate2_evidence_identity"]=="72c468ed6cbcf3e8bed3a4af21a27647a982b434f245d6b28d30435cf8cb946f" and result["aloha_trajectory_audit_receipt_id"]=="8eee15dc4d199ad0bf8879a6b6e7dac76a39e0660ef7eece6c8a23f152c37fb2")
    check("sha256_rank_algorithm_and_dataset_revision_are_bound",result["assignment_algorithm"]=="sha256-rank-v1" and result["dataset_revision"]=="c5467ba9059e4c65f27775ced212076980a173fb")
    check("role_counts_are_exactly_35_7_8",result["train_episode_count"]==35 and result["calibration_episode_count"]==7 and result["test_episode_count"]==8)
    check("all_fifty_episodes_are_disjoint_and_complete",result["episode_disjoint"] and set(roles["train"]["episode_ids"]).isdisjoint(roles["calibration"]["episode_ids"]) and set(roles["train"]["episode_ids"]).isdisjoint(roles["test"]["episode_ids"]) and set(roles["calibration"]["episode_ids"]).isdisjoint(roles["test"]["episode_ids"]) and set().union(*(set(row["episode_ids"]) for row in roles.values()))==set(range(50)))
    check("test_episode_ids_are_fixed_before_training",roles["test"]["episode_ids"]==[6,8,17,20,33,37,42,47])
    check("role_transition_counts_are_exact",result["train_transition_count"]==13965 and result["calibration_transition_count"]==2793 and result["test_transition_count"]==3192 and result["all_transition_count"]==19950)
    check("all_three_role_assignment_receipts_are_content_addressed",all(row["assignment_sha256"]==hashlib.sha256(canonical({"role":role,"episode_ids":row["episode_ids"]})).hexdigest() for role,row in roles.items()))
    check("test_input_and_target_commitments_are_distinct_and_frozen",result["test_input_commitment_sha256"]=="1f2aa0e1233239767a6e726ca6334024f5492e9746892e84cb84f0e335b0aedb" and result["test_target_commitment_sha256"]=="43126f3859e627472accce247e6a6946dc8adad895edb01270b631a988a94511" and result["test_input_commitment_sha256"]!=result["test_target_commitment_sha256"])
    check("test_targets_and_metrics_remain_unreleased",not result["test_targets_released"] and not result["test_metrics_computed"])
    check("public_data_blinding_boundary_is_honest",result["public_data_blinding_is_procedural_not_secret"] and not result["independent_evaluator_custody_claimed"])
    unsigned=dict(result); receipt=unsigned.pop("episode_split_commitment_receipt_id")
    check("complete_split_certificate_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm659-g3-") as temporary:
        d=Path(temporary); output=d/"result.json"; run=subprocess.run([sys.executable,str(ROOT/"materialize_external_aloha_episode_split.py"),"--gate2-evidence",str(GATE2),"--policy",str(POLICY),"--cache-root",str(CACHE),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60); cli=json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli.get("episode_split_commitment_receipt_id")==receipt==build()["episode_split_commitment_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
        bad_gate2=json.loads(GATE2.read_text()); bad_gate2["transition_count"]=0; bad_gate2_path=d/"bad-gate2.json"; bad_gate2_path.write_bytes(canonical(bad_gate2))
        bad_policy=json.loads(POLICY.read_text()); bad_policy["assignment"]["role_counts"]["test"]=0; bad_policy_path=d/"bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        check("stale_predecessor_and_split_policy_mutation_fail_closed",refused(lambda:build(gate2=bad_gate2_path)) and refused(lambda:build(policy=bad_policy_path)))
        bad_cache=d/"cache"; shutil.copytree(CACHE,bad_cache); path=bad_cache/"data/chunk-000/file-000.parquet"; path.write_bytes(path.read_bytes()[:-1]+b"0")
        check("post_audit_publisher_data_substitution_fails_closed",refused(lambda:build(cache=bad_cache)))
        short_cache=d/"short-cache"; shutil.copytree(CACHE,short_cache); (short_cache/"data/chunk-000/file-000.parquet").unlink()
        check("missing_split_source_fails_closed",refused(lambda:build(cache=short_cache)))
    check("split_executes_no_training_dispatch_or_physical_authority",not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["physical_execution_authorized"])
    passed=sum(x["passed"] for x in checks); evidence={"schema":"worldmodel.round659.external-aloha-episode-split-evidence.v1","round":659,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate2_evidence_identity":result["gate2_evidence_identity"],"episode_split_commitment_receipt_id":receipt,"train_episode_count":35,"calibration_episode_count":7,"test_episode_count":8,"train_transition_count":13965,"calibration_transition_count":2793,"test_transition_count":3192,"test_input_commitment_sha256":result["test_input_commitment_sha256"],"test_target_commitment_sha256":result["test_target_commitment_sha256"],"test_targets_released":False,"test_metrics_computed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}; evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT/"data/round-659-external-aloha-episode-split-certificate.json").write_bytes(canonical(result)); (ROOT/"data/round-659-external-aloha-episode-split-evidence.json").write_bytes(canonical(evidence)); assert len(checks)==16,len(checks); assert passed==16,json.dumps(evidence,indent=2); print(json.dumps(evidence,indent=2)); return 0
if __name__=="__main__": raise SystemExit(main())
