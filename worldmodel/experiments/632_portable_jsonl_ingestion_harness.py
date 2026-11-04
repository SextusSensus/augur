#!/usr/bin/env python3
"""Gate-3 portable JSONL ingestion and relocation audit for Round 632."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_dataset_package import build_graph_dataset_package,inspect_graph_dataset_package  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402
RECORDS=ROOT/"examples/round632_graph_dataset/arm_records.jsonl";MAPPING=ROOT/"packages/round-632-arm-company-mapping";PERSISTED=ROOT/"packages/round-632-arm-graph-dataset"
def refused(call:Callable[[],Any])->bool:
 try:call()
 except ContractValidationError:return True
 return False
def write_rows(path:Path,rows:list[dict[str,Any]])->Path:path.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in rows),encoding="utf-8");return path
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();raw_rows=[json.loads(x) for x in RECORDS.read_text().splitlines()]
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-ingest-a-") as ar,tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-ingest-b-") as br:
  a,b=Path(ar),Path(br);records=a/"input.jsonl";shutil.copy2(RECORDS,records);mapping=a/"mapping-source";shutil.copytree(MAPPING,mapping);built=build_graph_dataset_package(records,mapping,a/"package");replay=build_graph_dataset_package(RECORDS,MAPPING,b/"package");persisted=inspect_graph_dataset_package(PERSISTED)
  deterministic=built["dataset_id"]==replay["dataset_id"]==persisted["dataset_id"] and all((a/"package"/p.relative_to(b/"package")).read_bytes()==p.read_bytes()==(PERSISTED/p.relative_to(b/"package")).read_bytes() for p in (b/"package").rglob("*") if p.is_file())
  records.unlink();shutil.rmtree(mapping);relocated=b/"relocated-portable-dataset";shutil.move(str(a/"package"),str(relocated));after=inspect_graph_dataset_package(relocated)
  tampered=b/"tampered";shutil.copytree(relocated,tampered);rows=[json.loads(x) for x in (tampered/"records.jsonl").read_text().splitlines()];rows[0]["post_scene"]["bodies"][0]["position"][0]+=0.2;write_rows(tampered/"records.jsonl",rows);manifest=json.loads((tampered/"artifact_manifest.json").read_text());manifest["files"]["records.jsonl"]=hashlib.sha256((tampered/"records.jsonl").read_bytes()).hexdigest();(tampered/"artifact_manifest.json").write_text(json.dumps(manifest,sort_keys=True)+"\n");controls={"rehashed_record_semantic_tamper_refused":refused(lambda:inspect_graph_dataset_package(tampered))}
  duplicate=copy.deepcopy(raw_rows);duplicate[1]=copy.deepcopy(duplicate[0]);controls["duplicate_receipt_refused"]=refused(lambda:build_graph_dataset_package(write_rows(b/"duplicate.jsonl",duplicate),MAPPING,b/"duplicate-out"))
  missing=copy.deepcopy(raw_rows);missing=[x for x in missing if x["role"]!="test"];controls["missing_role_refused"]=refused(lambda:build_graph_dataset_package(write_rows(b/"missing.jsonl",missing),MAPPING,b/"missing-out"))
  cross=copy.deepcopy(raw_rows);cross[0]["identity"]["embodiment_id"]="mobile-manipulator";cross[0]["pre_scene"]["identity"]["embodiment_id"]="mobile-manipulator";cross[0]["post_scene"]["identity"]["embodiment_id"]="mobile-manipulator";cross[0].pop("receipt");from src.body_conditioned_dataset import create_transition_record;cross[0]=create_transition_record(cross[0]);controls["cross_embodiment_refused"]=refused(lambda:build_graph_dataset_package(write_rows(b/"cross.jsonl",cross),MAPPING,b/"cross-out"))
  mask=copy.deepcopy(raw_rows);mask[0]["pre_scene"]["action"]["mask"][3]=True;mask[0].pop("receipt");mask[0]=create_transition_record(mask[0]);controls["undeclared_action_channel_refused"]=refused(lambda:build_graph_dataset_package(write_rows(b/"mask.jsonl",mask),MAPPING,b/"mask-out"))
  blank=(b/"blank.jsonl");blank.write_text(RECORDS.read_text()+"\n",encoding="utf-8");controls["blank_row_refused"]=refused(lambda:build_graph_dataset_package(blank,MAPPING,b/"blank-out"))
  malformed=b/"malformed.jsonl";malformed.write_text("{not-json}\n",encoding="utf-8");controls["malformed_json_refused"]=refused(lambda:build_graph_dataset_package(malformed,MAPPING,b/"malformed-out"))
  cli=subprocess.run([sys.executable,str(ROOT/"package_body_conditioned_dataset.py"),"--help"],capture_output=True,text=True)
  checks={"configuration_only_cli_available":cli.returncode==0 and all(x in cli.stdout for x in ("--records","--mapping","--output")),"eight_records_ingested":built["record_count"]==8,"all_four_roles_present":built["role_counts"]=={"train":2,"validation":2,"calibration":2,"test":2},"mapping_identity_bound":built["mapping_id"]==persisted["mapping_id"],"canonical_jsonl_hash_bound":len(built["records_sha256"])==64,"source_removal_survives":after["dataset_id"]==built["dataset_id"] and not records.exists() and not mapping.exists(),"relocation_survives":after==built,"byte_deterministic_rebuild_and_persisted_package":deterministic,"self_contained_status_explicit":after["status"]["self_contained"] is True and after["status"]["portable"] is True,"zero_training_and_authority":after["status"]["training_executed"] is False and after["status"]["physical_execution_authorized"] is False,"all_tamper_duplicate_role_identity_channel_controls_refused":all(controls.values())}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round632.portable-jsonl-ingestion-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"dataset_id":persisted["dataset_id"],"mapping_id":persisted["mapping_id"],"records_sha256":persisted["records_sha256"],"record_count":persisted["record_count"],"role_counts":persisted["role_counts"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
