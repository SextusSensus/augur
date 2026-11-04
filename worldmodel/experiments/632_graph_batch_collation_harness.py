#!/usr/bin/env python3
"""Gate-6 deterministic role-isolated graph batch audit."""
from __future__ import annotations
import argparse,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import torch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_batch_collation import build_batch_package,inspect_batch_package,load_role_batch  # noqa:E402
from src.body_conditioned_target_materialization import inspect_target_package  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402
DATASET=ROOT/"packages/round-632-arm-sequential-graph-dataset";TARGETS=ROOT/"packages/round-632-arm-graph-targets";BATCHES=ROOT/"packages/round-632-arm-graph-batches"
def refused(call:Callable[[],Any])->bool:
 try:call()
 except ContractValidationError:return True
 return False
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();persistent=inspect_batch_package(BATCHES)
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-batch-a-") as ar,tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-batch-b-") as br:
  a,b=Path(ar),Path(br);left=build_batch_package(DATASET,TARGETS,a/"batches");right=build_batch_package(DATASET,TARGETS,b/"batches");deterministic=left["batch_id"]==right["batch_id"]==persistent["batch_id"] and all((a/"batches"/p.name).read_bytes()==(b/"batches"/p.name).read_bytes()==(BATCHES/p.name).read_bytes() for p in (a/"batches").iterdir())
  loaded={role:load_role_batch(BATCHES,role) for role in ("train","validation","calibration","test")};controls={"unknown_role_refused":refused(lambda:load_role_batch(BATCHES,"development"))}
  tampered=a/"tampered";shutil.copytree(BATCHES,tampered);(tampered/"batches.safetensors").write_bytes(b"tampered");controls["batch_checkpoint_tamper_refused"]=refused(lambda:inspect_batch_package(tampered))
  mismatch=a/"mismatch-targets";shutil.copytree(TARGETS,mismatch);meta=json.loads((mismatch/"targets.json").read_text());meta["dataset_id"]="0"*64;scientific={k:v for k,v in meta.items() if k!="target_id"};meta["target_id"]=hashlib.sha256(canonical(scientific)).hexdigest();(mismatch/"targets.json").write_bytes(canonical(meta));manifest=json.loads((mismatch/"artifact_manifest.json").read_text());manifest["target_id"]=meta["target_id"];manifest["files"]["targets.json"]=hashlib.sha256((mismatch/"targets.json").read_bytes()).hexdigest();(mismatch/"artifact_manifest.json").write_bytes(canonical(manifest));inspect_target_package(mismatch);controls["cross_dataset_target_refused"]=refused(lambda:build_batch_package(DATASET,mismatch,a/"mismatch-out"))
  receipts=[set(persistent["roles"][role]["record_receipts"]) for role in ("train","validation","calibration","test")]
  graph_fields={"body","body_type","body_mask","relation","relation_index","relation_type","relation_mask","joint","joint_index","joint_type","joint_mask","contact","contact_index","contact_mask","goal","goal_mask","action","action_mask","duration_s","analytic_next_body"};target_fields={"next_body_target","residual_target","residual_within_bound","body_contact_target","contact_mode_target","constraint_violation_target","feasibility_target"}
  checks={"four_roles_collated":set(loaded)=={"train","validation","calibration","test"},"three_rows_per_role":all(inputs["body"].shape[0]==3 for inputs,_ in loaded.values()),"all_graph_input_fields_exact":all(set(inputs)==graph_fields for inputs,_ in loaded.values()),"all_target_fields_exact":all(set(targets)==target_fields for _,targets in loaded.values()),"canonical_body_shape":all(inputs["body"].shape==(3,16,24) for inputs,_ in loaded.values()),"canonical_edge_shapes":all(inputs["relation"].shape==(3,64,13) and inputs["joint"].shape==(3,32,10) and inputs["contact"].shape==(3,32,14) for inputs,_ in loaded.values()),"analytic_and_next_target_shapes":all(inputs["analytic_next_body"].shape==targets["next_body_target"].shape==(3,16,13) for inputs,targets in loaded.values()),"residual_target_shape":all(targets["residual_target"].shape==(3,16,12) for _,targets in loaded.values()),"role_receipts_pairwise_disjoint":all(not receipts[i]&receipts[j] for i in range(4) for j in range(i+1,4)),"each_receipt_covered_once":len(set().union(*receipts))==sum(map(len,receipts))==12,"padded_body_and_residual_zero":all(bool(torch.all(inputs["body"][~inputs["body_mask"]]==0) and torch.all(targets["residual_target"][~inputs["body_mask"]]==0)) for inputs,targets in loaded.values()),"one_hundred_eight_named_tensors":persistent["tensor_count"]==108,"deterministic_safetensors_package":deterministic,"all_role_checkpoint_lineage_controls_refused":all(controls.values()),"zero_training_or_authority":persistent["status"]["training_executed"] is False and persistent["status"]["physical_execution_authorized"] is False}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round632.graph-batch-collation-evidence.v1","status":"pass","seal_gate":6,"seal_gate_closed":True,"batch_id":persistent["batch_id"],"dataset_id":persistent["dataset_id"],"target_id":persistent["target_id"],"batches_sha256":persistent["batches_sha256"],"roles":{k:v["rows"] for k,v in persistent["roles"].items()},"tensor_count":persistent["tensor_count"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
