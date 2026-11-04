#!/usr/bin/env python3
"""Gate-5 analytic residual, quaternion, event, and SafeTensors audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,math,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
import numpy as np,torch
from safetensors.torch import load as safe_load
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_dataset import create_transition_record,validate_transition_record  # noqa:E402
from src.body_conditioned_dataset_package import build_graph_dataset_package  # noqa:E402
from src.body_conditioned_target_materialization import _rotation_vector,build_target_package,inspect_target_package  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402
DATASET=ROOT/"packages/round-632-arm-sequential-graph-dataset";TARGETS=ROOT/"packages/round-632-arm-graph-targets";MAPPING=ROOT/"packages/round-632-arm-company-mapping";RECORDS=ROOT/"examples/round632_graph_dataset/arm_sequential_records.jsonl"
def refused(call:Callable[[],Any])->bool:
 try:call()
 except ContractValidationError:return True
 return False
def qmul(a:torch.Tensor,b:torch.Tensor):
 ax,ay,az,aw=a.unbind(-1);bx,by,bz,bw=b.unbind(-1);return torch.stack((aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz),-1)
def rotq(v:torch.Tensor):
 angle=torch.linalg.vector_norm(v,dim=-1,keepdim=True);scale=.5*torch.sinc(angle/(2*math.pi));return torch.cat((v*scale,torch.cos(angle/2)),-1)
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();persistent=inspect_target_package(TARGETS);tensors=safe_load((TARGETS/"targets.safetensors").read_bytes());raw=[json.loads(x) for x in RECORDS.read_text().splitlines()];records=[validate_transition_record(x) for x in raw]
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-target-a-") as ar,tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-target-b-") as br:
  a,b=Path(ar),Path(br);left=build_target_package(DATASET,a/"targets");right=build_target_package(DATASET,b/"targets");deterministic=left["target_id"]==right["target_id"]==persistent["target_id"] and all((a/"targets"/p.name).read_bytes()==(b/"targets"/p.name).read_bytes()==(TARGETS/p.name).read_bytes() for p in (a/"targets").iterdir())
  tampered=a/"tampered";shutil.copytree(TARGETS,tampered);(tampered/"targets.safetensors").write_bytes(b"tampered");controls={"checkpoint_tamper_refused":refused(lambda:inspect_target_package(tampered))}
  metadata=a/"metadata";shutil.copytree(TARGETS,metadata);m=json.loads((metadata/"targets.json").read_text());m["records"]=13;(metadata/"targets.json").write_text(json.dumps(m,sort_keys=True)+"\n");manifest=json.loads((metadata/"artifact_manifest.json").read_text());manifest["files"]["targets.json"]=hashlib.sha256((metadata/"targets.json").read_bytes()).hexdigest();(metadata/"artifact_manifest.json").write_text(json.dumps(manifest,sort_keys=True)+"\n");controls["rehashed_metadata_tamper_refused"]=refused(lambda:inspect_target_package(metadata))
  mixed=copy.deepcopy(raw);mixed[0].pop("receipt");mixed[0]["analytic_provider"]["id"]="other-provider";mixed[0]=create_transition_record(mixed[0]);mixed_path=a/"mixed.jsonl";mixed_path.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in mixed));mixed_package=a/"mixed-package";build_graph_dataset_package(mixed_path,MAPPING,mixed_package);controls["mixed_analytic_provider_refused"]=refused(lambda:build_target_package(mixed_package,a/"mixed-targets"))
 valid=tensors["body_mask"];analytic=tensors["analytic_next_body"];post=tensors["next_body_target"];residual=tensors["residual_target"];reconstructed=qmul(rotq(residual[...,3:6]),analytic[...,3:7]);sign=torch.where(torch.sum(reconstructed*post[...,3:7],-1,keepdim=True)<0,-1.,1.);reconstructed*=sign
 expected_position=post[...,:3]-analytic[...,:3];expected_linear=post[...,7:10]-analytic[...,7:10];expected_angular=post[...,10:13]-analytic[...,10:13]
 identity=np.asarray([[0.,0.,0.,1.]],np.float32);half=np.asarray([[0.,0.,math.sin(math.pi/4),math.cos(math.pi/4)]],np.float32);known=_rotation_vector(half,identity);antipodal=_rotation_vector(-half,identity)
 checks={"twelve_records_materialized":persistent["records"]==12,"analytic_shape_exact":persistent["tensor_shapes"]["analytic_next_body"]==[12,16,13],"residual_shape_exact":persistent["tensor_shapes"]["residual_target"]==[12,16,12],"event_shapes_exact":persistent["tensor_shapes"]["contact_mode_target"]==[12,32] and persistent["tensor_shapes"]["constraint_violation_target"]==[12,16,4],"position_residual_exact":torch.equal(residual[...,:3],expected_position),"linear_velocity_residual_exact":torch.equal(residual[...,6:9],expected_linear),"angular_velocity_residual_exact":torch.equal(residual[...,9:12],expected_angular),"quaternion_residual_reconstructs_post":torch.allclose(reconstructed[valid],post[...,3:7][valid],atol=1e-6,rtol=0),"known_rotation_vector_exact":np.allclose(known,[[0.,0.,math.pi/2]],atol=1e-6,rtol=0),"antipodal_quaternion_invariant":np.allclose(known,antipodal,atol=1e-6,rtol=0),"padded_residual_exact_zero":bool(torch.all(residual[~valid]==0)),"padded_event_targets_are_ignore_index":bool(torch.all(tensors["body_contact_target"][~valid]==-1) and torch.all(tensors["contact_mode_target"][~tensors["contact_mask"]]==-1)),"exact_targets_are_unclipped":persistent["status"]["exact_residuals_unclipped"] is True,"provider_and_dataset_lineage_bound":persistent["dataset_id"]=="705716e032c4316ca29090ac3973990afe3f7f79b298a0f67c502d461bd2a946" and persistent["analytic_provider"]["id"]=="round632-example-analytic","deterministic_safetensors_package":deterministic,"all_checkpoint_metadata_provider_controls_refused":all(controls.values()),"zero_training_or_authority":persistent["status"]["training_executed"] is False and persistent["status"]["physical_execution_authorized"] is False}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round632.analytic-target-materialization-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"dataset_id":persistent["dataset_id"],"target_id":persistent["target_id"],"targets_sha256":persistent["targets_sha256"],"analytic_provider":persistent["analytic_provider"],"records":persistent["records"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
