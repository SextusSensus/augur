from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.external_aloha_insertion_source import ExternalAlohaInsertionSourceError,verify_external_aloha_insertion_source
from src.variable_scene_reasoning_contract import canonical
PREDECESSOR=ROOT/"data/round-659-packaging-regression-seal-evidence.json";CONTRACT=ROOT/"specs/round660_gate1_external_insertion_source_contract.json";CACHE=ROOT/"data/external-cache/lerobot-aloha-insertion-scripted-8ab660"
def build(predecessor=PREDECESSOR,contract=CONTRACT,cache=CACHE):return verify_external_aloha_insertion_source(predecessor,contract,cache)
def refused(fn):
 try:fn();return False
 except (ExternalAlohaInsertionSourceError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(PREDECESSOR,CONTRACT)+tuple(sorted(path for path in CACHE.rglob("*") if path.is_file()));before={path:hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs};result=build();checks=[]
 def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
 check("round659_predecessor_seal_is_exact_and_self_verified",result["predecessor_evidence_identity"]=="d1224b831d8f1b8aa617314ef26bad013c51f260f061e62998bbb2b579ac010e")
 check("frozen_source_contract_bytes_are_exact",hashlib.sha256(CONTRACT.read_bytes()).hexdigest()=="2620927ef50f938547c9bf316f971d5f83bdc113b8d5b71a3077eae3fa0d81f3")
 check("public_ungated_dataset_revision_and_mit_license_are_exact",result["dataset_id"]=="lerobot/aloha_sim_insertion_scripted" and result["dataset_revision"]=="8ab660912970111cbb26738b11458e6fc4a4aed1" and result["dataset_license"]=="mit" and result["dataset_public"] and not result["dataset_gated"])
 check("eight_required_artifact_hashes_and_sizes_match",len(result["artifact_certificates"])==8 and all(hashlib.sha256((CACHE/row["path"]).read_bytes()).hexdigest()==row["sha256"] and (CACHE/row["path"]).stat().st_size==row["bytes"] for row in result["artifact_certificates"]))
 check("three_structured_shards_and_total_bytes_are_exact",result["data_shard_count"]==3 and result["publisher_file_count"]==8 and result["publisher_bytes_verified"]==3504835)
 check("publisher_episode_frame_rate_and_dimensions_are_exact",result["publisher_episode_count"]==50 and result["publisher_frame_count"]==20000 and result["fps"]==50 and result["state_dimension"]==result["action_dimension"]==14)
 check("insertion_task_and_aloha_robot_identity_are_bound",result["task"]=="Insert the peg into the socket." and result["robot_type"]=="aloha")
 check("no_visual_artifact_was_downloaded_or_processed",result["video_files_downloaded"]==0 and not result["visual_processing_performed"] and not any(path.suffix.lower() in {".mp4",".avi",".mov",".mkv",".webm",".jpg",".jpeg",".png"} for path in CACHE.rglob("*") if path.is_file()))
 unsigned=dict(result);receipt=unsigned.pop("external_insertion_source_receipt_id");check("complete_source_receipt_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm660-g1-") as temporary:
  root=Path(temporary);output=root/"result.json";run=subprocess.run([sys.executable,str(ROOT/"verify_external_aloha_insertion_source.py"),"--predecessor",str(PREDECESSOR),"--contract",str(CONTRACT),"--cache-root",str(CACHE),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(output.read_text()) if output.is_file() else {};check("zero_code_cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli==result==build() and before=={path:hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
  missing=root/"missing";shutil.copytree(CACHE,missing);(missing/"meta/stats.json").unlink();check("missing_required_file_fails_closed",refused(lambda:build(cache=missing)))
  mutated=root/"mutated";shutil.copytree(CACHE,mutated);path=mutated/"meta/info.json";payload=bytearray(path.read_bytes());payload[-2]^=1;path.write_bytes(payload);check("publisher_byte_substitution_fails_closed",refused(lambda:build(cache=mutated)))
  visual=root/"visual";shutil.copytree(CACHE,visual);(visual/"videos").mkdir();(visual/"videos/frame.mp4").write_bytes(b"forbidden");check("extra_visual_artifact_fails_closed",refused(lambda:build(cache=visual)))
  policy=json.loads(CONTRACT.read_text());policy["dataset"]["revision"]="main";policy_path=root/"policy.json";policy_path.write_bytes(canonical(policy));check("frozen_policy_mutation_fails_closed",refused(lambda:build(contract=policy_path)))
  predecessor=json.loads(PREDECESSOR.read_text());predecessor["seal_gate_closed"]=False;predecessor_path=root/"predecessor.json";predecessor_path.write_bytes(canonical(predecessor));check("stale_predecessor_mutation_fails_closed",refused(lambda:build(predecessor=predecessor_path)))
 check("source_gate_performs_no_split_target_open_training_or_authority",not result["split_materialized"] and not result["test_targets_opened"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
 passed=sum(row["passed"] for row in checks);evidence={"schema":"worldmodel.round660.external-insertion-source-evidence.v1","round":660,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"predecessor_evidence_identity":result["predecessor_evidence_identity"],"external_insertion_source_receipt_id":receipt,"dataset_id":result["dataset_id"],"dataset_revision":result["dataset_revision"],"dataset_license":result["dataset_license"],"publisher_file_count":result["publisher_file_count"],"publisher_bytes_verified":result["publisher_bytes_verified"],"data_shard_count":result["data_shard_count"],"video_files_downloaded":0,"visual_processing_performed":False,"test_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-660-external-insertion-source-evidence.json").write_bytes(canonical(evidence));assert len(checks)==16,len(checks);assert passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
