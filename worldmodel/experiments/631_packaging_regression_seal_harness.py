#!/usr/bin/env python3
"""Gate-10 installed parity, adversarial packaging, and regression seal."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any,Callable

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_physics_core import CoreCapacity,tensorize_scene  # noqa:E402
from src.body_conditioned_training_binding import inspect_body_conditioned_training_binding  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402


def load(path:Path)->dict[str,Any]:
    value=json.loads(path.read_text(encoding="utf-8"));assert isinstance(value,dict);return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def require(condition:bool,message:str)->None:
    if not condition:raise AssertionError(message)
def refused(call:Callable[[],Any])->bool:
    try:call()
    except ContractValidationError:return True
    return False


def execution_digest(python_path:Path)->str:
    script="""import hashlib,torch
from src.body_conditioned_training_binding import _probe_tensors
from src.body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore
m=BodyConditionedPhysicsGraphCore();m.deterministic_initialize(631);m.eval();t,a=_probe_tensors()
with torch.no_grad():o=m(t,a)
h=hashlib.sha256()
for k in sorted(o):
 v=o[k].detach().cpu().contiguous();h.update(k.encode());h.update(str(v.dtype).encode());h.update(bytes(v.numpy()))
print(h.hexdigest())"""
    env=dict(os.environ);env["PYTHONPATH"]=str(python_path)
    result=subprocess.run([sys.executable,"-c",script],cwd=str(python_path),env=env,capture_output=True,text=True)
    require(result.returncode==0,"source/installed execution failed: "+result.stderr);digest=result.stdout.strip();require(len(digest)==64,"execution digest differs");return digest


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--contract",type=Path,default=ROOT/"specs/round631_gate10_packaging_regression_contract.json");parser.add_argument("--build",type=Path,default=ROOT/"build-round631-gate10");parser.add_argument("--install",type=Path,default=ROOT/"install-round631");parser.add_argument("--junit",type=Path,required=True);parser.add_argument("--output",type=Path);args=parser.parse_args();contract=load(args.contract)
    require(contract["status"]=="frozen-before-execution" and contract["frozen_before_execution"] is True,"contract is not frozen")
    identities=contract["required_gate_evidence_identities"];require(set(identities)==set(contract["required_gate_evidence"]),"gate evidence map differs");focused_checks=0;evidence_hashes={}
    for gate,name in enumerate(contract["required_gate_evidence"],1):
      path=ROOT/"data"/name;value=load(path);require(value.get("seal_gate")==gate and value.get("seal_gate_closed") is True and value.get("status")=="pass",name+" is not closed");require(value.get("evidence_identity")==identities[name],name+" identity differs");require(value.get("physical_execution_authorized") is False,name+" widened authority");require(value.get("actual_training_executed") is False,name+" executed training");focused_checks+=int(value["checks_passed"]);evidence_hashes[name]=sha(path)
    require(focused_checks==contract["required_focused_checks"],"focused check coverage differs")

    installed_root=args.install/"share/worldmodel/python";source_hashes={};installed_hashes={}
    for relative in contract["required_source_installed_files"]:
      source=ROOT/relative;installed=installed_root/relative;require(installed.is_file(),relative+" is not installed");source_hashes[relative]=sha(source);installed_hashes[relative]=sha(installed);require(source.read_bytes()==installed.read_bytes(),relative+" source/install bytes differ")
    source_digest=execution_digest(ROOT);installed_digest=execution_digest(installed_root);require(source_digest==installed_digest,"source/install outputs differ")

    package=ROOT/"packages/round-631-body-conditioned-pytorch-binding";inspection=inspect_body_conditioned_training_binding(package)
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round631-gate10-") as raw:
      temporary=Path(raw);tampered=temporary/"package";shutil.copytree(package,tampered);binding=load(tampered/"binding.json");binding["probe"]["optimizer_steps"]=1;(tampered/"binding.json").write_text(json.dumps(binding,sort_keys=True)+"\n",encoding="utf-8");package_tamper=refused(lambda:inspect_body_conditioned_training_binding(tampered))
      scene=__import__("runpy").run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"]("arm",True);scene["identity"]["frame_id"]="";identity_tamper=refused(lambda:tensorize_scene(scene,CoreCapacity()))
    require(package_tamper and identity_tamper,"package or identity tamper was accepted")

    predecessor=contract["required_predecessor"];previous=load(ROOT/"data"/predecessor["file"]);require(previous.get("status")=="pass" and previous.get("seal_gate_closed") is True and previous.get("evidence_identity")==predecessor["evidence_identity"],"predecessor seal differs")
    compile_source=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"),str(ROOT/"experiments/631_sequence_identity_isolation_harness.py"),str(ROOT/"experiments/631_graph_mask_permutation_harness.py"),str(ROOT/"experiments/631_physics_conditioned_transition_harness.py"),str(ROOT/"experiments/631_event_uncertainty_heads_harness.py"),str(ROOT/"experiments/631_counterfactual_rollout_harness.py"),str(ROOT/"experiments/631_embodied_action_scoring_harness.py"),str(ROOT/"experiments/631_scientific_reduction_frame_harness.py"),str(ROOT/"experiments/631_no_code_pytorch_binding_harness.py")],capture_output=True,text=True)
    strict_build=subprocess.run(["cmake","--build",str(args.build),"--config","Release","--parallel","8","--","/warnaserror"],capture_output=True,text=True)
    require(compile_source.returncode==0,"Python strict compilation failed");require(strict_build.returncode==0,"incremental strict build failed")

    tree=ET.parse(args.junit);suite=tree.getroot();tests=int(suite.attrib.get("tests",0));failures=int(suite.attrib.get("failures",0));errors=int(suite.attrib.get("errors",0));skipped=int(suite.attrib.get("skipped",0));duration=float(suite.attrib.get("time",0.0));require(tests==contract["required_complete_registered_tests"] and failures==errors==skipped==0,"complete regression differs")
    result={"schema":"worldmodel.round631.packaging-regression-seal-evidence.v1","status":"pass","seal_gate":10,"seal_gate_closed":True,"contract_sha256":sha(args.contract),"authoritative_gate_evidence_files":len(evidence_hashes),"authoritative_focused_checks_passed":focused_checks,"authoritative_evidence_file_sha256":evidence_hashes,"installed_parity_files":len(source_hashes),"source_file_sha256":source_hashes,"installed_file_sha256":installed_hashes,"source_execution_sha256":source_digest,"installed_execution_sha256":installed_digest,"initialized_binding_id":inspection["binding_id"],"package_tamper_refused":package_tamper,"identity_tamper_refused":identity_tamper,"python_strict_compile_passed":True,"strict_native_build_passed":True,"predecessor_round":630,"predecessor_evidence_identity":previous["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"actual_training_executed":False,"dataset_rows_consumed":0,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())
