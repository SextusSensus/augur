from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_aloha_tensorization import ExternalAlohaTensorizationError,tensorize_external_aloha_transitions
from src.variable_scene_reasoning_contract import canonical
GATE3=ROOT/"data/round-659-external-aloha-episode-split-evidence.json";SPLIT=ROOT/"data/round-659-external-aloha-episode-split-certificate.json";POLICY=ROOT/"specs/round659_gate4_causal_transition_tensorization_policy.json";CACHE=ROOT/"data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"
def build(bundle,gate3=GATE3,split=SPLIT,policy=POLICY,cache=CACHE):return tensorize_external_aloha_transitions(gate3,split,policy,cache,bundle)
def refused(fn):
    try:fn();return False
    except (ExternalAlohaTensorizationError,ValueError,OSError,KeyError):return True
def main()->int:
    inputs=(GATE3,SPLIT,POLICY,CACHE/"data/chunk-000/file-000.parquet");before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};bundle=ROOT/"build/round659-tensors";result=build(bundle);checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    check("gate3_evidence_and_split_receipt_are_exact",result["gate3_evidence_identity"]=="68d9dcece9448389bfb844872307edbed1f9084b1f53ebd91b9ec2f107ad8043" and result["episode_split_commitment_receipt_id"]=="33fe2863a85c9bb8b0db68b71c39d938edbc1b6bf4e09a18c973616a376ea703")
    check("publisher_data_bytes_are_reverified_at_tensorization",result["data_content_sha256"]=="4c74dc47dd06f33105116031d9024abaa1080847dbff99629be01a2d6367e441")
    check("role_row_counts_match_frozen_episode_split",result["role_row_counts"]=={"train":13965,"calibration":2793,"test":3192})
    check("input_target_and_metadata_dimensions_are_exact",result["input_dimension"]==42 and result["target_dimension"]==14 and result["metadata_dimension"]==2)
    check("eight_artifacts_fit_frozen_resource_bound",result["artifact_count"]==8 and result["bundle_bytes"]==4450672 and result["bundle_bytes"]<10000000)
    all_rows=[row for rows in result["artifact_certificates"].values() for row in rows]
    check("every_artifact_hash_shape_and_dtype_matches_disk",all((bundle/row["file"]).is_file() and hashlib.sha256((bundle/row["file"]).read_bytes()).hexdigest()==row["sha256"] and list(np.load(bundle/row["file"],allow_pickle=False).shape)==row["shape"] and str(np.load(bundle/row["file"],allow_pickle=False).dtype)==row["dtype"] for row in all_rows))
    train_x=np.load(bundle/"train-input.npy",allow_pickle=False);train_y=np.load(bundle/"train-target.npy",allow_pickle=False);train_m=np.load(bundle/"train-metadata.npy",allow_pickle=False)
    check("action_minus_state_features_are_exact_float32_differences",np.array_equal(train_x[:,28:42],train_x[:,14:28]-train_x[:,0:14]))
    import pyarrow.parquet as pq
    source=pq.read_table(CACHE/"data/chunk-000/file-000.parquet",columns=["observation.state"])["observation.state"].to_pylist();sample_indices=[0,len(train_m)//2,len(train_m)-1];semantic=True
    for index in sample_indices:
        episode,frame=map(int,train_m[index]);state=np.asarray(source[episode*400+frame],dtype=np.float32);next_state=np.asarray(source[episode*400+frame+1],dtype=np.float32);semantic &= np.array_equal(train_x[index,:14],state) and np.array_equal(train_y[index],next_state-state) and frame<399
    check("sampled_targets_are_exact_same_episode_next_state_residuals",semantic)
    check("metadata_is_sorted_and_excludes_terminal_source_frames",all((int(a[0]),int(a[1]))<(int(b[0]),int(b[1])) for a,b in zip(train_m[:-1],train_m[1:])) and int(train_m[:,1].max())==398)
    check("test_input_commitment_is_reverified_without_target_opening",result["test_input_commitment_sha256"]=="1f2aa0e1233239767a6e726ca6334024f5492e9746892e84cb84f0e335b0aedb" and not result["test_targets_opened"] and not result["test_target_artifact_emitted"] and not (bundle/"test-target.npy").exists())
    unsigned=dict(result);receipt=unsigned.pop("causal_tensorization_receipt_id");check("complete_tensorization_receipt_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm659-g4-") as temporary:
        d=Path(temporary);b1=d/"one";b2=d/"two";r1=build(b1);r2=build(b2);same=all((b1/row["file"]).read_bytes()==(b2/row["file"]).read_bytes() for rows in r1["artifact_certificates"].values() for row in rows);output=d/"cli.json";run=subprocess.run([sys.executable,str(ROOT/"tensorize_external_aloha_transitions.py"),"--gate3-evidence",str(GATE3),"--split-certificate",str(SPLIT),"--policy",str(POLICY),"--cache-root",str(CACHE),"--bundle-root",str(d/"cli-bundle"),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_and_repeated_materialization_are_byte_deterministic",same and r1["causal_tensorization_receipt_id"]==r2["causal_tensorization_receipt_id"]==receipt and run.returncode==0 and cli.get("causal_tensorization_receipt_id")==receipt and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
        bad_gate3=json.loads(GATE3.read_text());bad_gate3["test_transition_count"]=0;pg=d/"bad-gate3.json";pg.write_bytes(canonical(bad_gate3));bad_split=json.loads(SPLIT.read_text());bad_split["test_targets_released"]=True;ps=d/"bad-split.json";ps.write_bytes(canonical(bad_split));check("stale_gate3_and_split_certificate_mutations_fail_closed",refused(lambda:build(d/"bad1",gate3=pg)) and refused(lambda:build(d/"bad2",split=ps)))
        bad_policy=json.loads(POLICY.read_text());bad_policy["role_outputs"]["test"].append("target");pp=d/"bad-policy.json";pp.write_bytes(canonical(bad_policy));bad_cache=d/"cache";shutil.copytree(CACHE,bad_cache);path=bad_cache/"data/chunk-000/file-000.parquet";path.write_bytes(path.read_bytes()[:-1]+b"0");check("frozen_policy_and_publisher_data_mutations_fail_closed",refused(lambda:build(d/"bad3",policy=pp)) and refused(lambda:build(d/"bad4",cache=bad_cache)))
        forbidden=d/"forbidden";forbidden.mkdir();(forbidden/"test-target.npy").write_bytes(b"attack");check("preexisting_forbidden_test_target_fails_closed",refused(lambda:build(forbidden)))
    check("tensorization_performs_no_normalization_training_visual_or_physical_action",not result["normalization_executed"] and not result["training_executed"] and not result["visual_features_used"] and not result["hardware_dispatch_performed"] and not result["physical_execution_authorized"])
    passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round659.external-aloha-tensorization-evidence.v1","round":659,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate3_evidence_identity":result["gate3_evidence_identity"],"causal_tensorization_receipt_id":receipt,"train_transition_count":13965,"calibration_transition_count":2793,"test_input_count":3192,"input_dimension":42,"target_dimension":14,"artifact_count":8,"bundle_bytes":result["bundle_bytes"],"test_input_commitment_sha256":result["test_input_commitment_sha256"],"test_target_artifact_emitted":False,"test_targets_opened":False,"test_metrics_computed":False,"training_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-659-external-aloha-tensorization-certificate.json").write_bytes(canonical(result));(ROOT/"data/round-659-external-aloha-tensorization-evidence.json").write_bytes(canonical(evidence));assert len(checks)==16,len(checks);assert passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
