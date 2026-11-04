#!/usr/bin/env python3
"""Gate-10 Round 633 installed parity, focused replay, and regression seal."""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
def load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text());
 if not isinstance(v,dict):raise AssertionError("JSON root differs")
 return v
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def require(v:Any,m:str)->None:
 if not v:raise AssertionError(m)
def functional_digest(python_root:Path,package:Path)->str:
 code="""import hashlib,json,sys
from pathlib import Path
from src.body_conditioned_export_preparation import inspect_export_package
v=inspect_export_package(Path(sys.argv[1]));print(hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
 env=dict(os.environ);env["PYTHONPATH"]=str(python_root);r=subprocess.run([sys.executable,"-c",code,str(package)],cwd=python_root,env=env,capture_output=True,text=True,timeout=60);require(r.returncode==0,"functional inspection failed: "+r.stderr);return r.stdout.strip()
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--contract",type=Path,default=ROOT/"specs/round633_gate10_packaging_regression_contract.json");ap.add_argument("--build",type=Path,default=ROOT/"build-round633-gate10");ap.add_argument("--install",type=Path,default=ROOT/"install-round633");ap.add_argument("--junit",type=Path,required=True);ap.add_argument("--output",type=Path);args=ap.parse_args();contract=load(args.contract);require(contract["status"]=="frozen-before-execution" and contract["frozen_before_execution"],"contract not frozen")
 ids=contract["required_gate_evidence_identities"];require(len(ids)==contract["required_focused_gates"],"gate count differs");checks=0;hashes={}
 for gate,(name,identity) in enumerate(ids.items(),1):
  e=load(ROOT/"data"/name);require(e.get("seal_gate")==gate and e.get("seal_gate_closed") is True and e.get("status")=="pass",name+" not closed");require(e.get("evidence_identity")==identity,name+" identity differs");require(e.get("actual_training_executed") is False and e.get("physical_execution_authorized") is False,name+" authority differs");checks+=int(e["checks_passed"]);hashes[name]=sha(ROOT/"data"/name)
 require(checks==contract["required_focused_checks"],"focused checks differ")
 installed=args.install.resolve()/"share/worldmodel/python";source_hashes={};installed_hashes={}
 for rel in contract["required_source_installed_files"]:
  s=ROOT/rel;i=installed/rel;require(i.is_file(),rel+" absent from install");source_hashes[rel]=sha(s);installed_hashes[rel]=sha(i);require(s.read_bytes()==i.read_bytes(),rel+" parity differs")
 cli_hashes={}
 for name in contract["required_installed_clis"]:
  s=ROOT/name;i=args.install.resolve()/"bin"/name;require(i.is_file() and s.read_bytes()==i.read_bytes(),name+" CLI parity differs");cli_hashes[name]=sha(i)
 package=ROOT/"packages/round-633-body-conditioned-export-fixture";sd=functional_digest(ROOT,package);idg=functional_digest(installed,package);require(sd==idg,"installed functional behavior differs")
 harnesses=["633_training_recipe_harness.py","633_execution_bundle_harness.py","633_train_only_normalization_harness.py","633_deterministic_sampler_harness.py","633_optimizer_scheduler_state_harness.py","633_atomic_resume_checkpoint_harness.py","633_validation_selection_boundary_harness.py","633_calibration_final_test_lifecycle_harness.py","633_export_preparation_harness.py"]
 replay={}
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round633-gate10-") as td:
  for index,name in enumerate(harnesses):
   out=Path(td)/(name+".json");r=subprocess.run([sys.executable,str(ROOT/"experiments"/name),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=180);require(r.returncode==0,name+" replay failed: "+r.stderr);e=load(out);require(e.get("evidence_identity")==ids[list(ids)[index]],name+" replay identity differs");replay[name]=e["checks_passed"]
 prev=load(ROOT/"data"/contract["required_predecessor"]["file"]);require(prev.get("evidence_identity")==contract["required_predecessor"]["evidence_identity"] and prev.get("seal_gate_closed") is True,"predecessor differs")
 compile_result=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),*[str(ROOT/"experiments"/n) for n in harnesses]],capture_output=True,text=True,timeout=180);require(compile_result.returncode==0,"Python compile failed")
 strict=subprocess.run(["cmake","--build",str(args.build),"--config","Release","--parallel","8","--","/warnaserror"],capture_output=True,text=True,timeout=600);require(strict.returncode==0,"strict build failed: "+strict.stderr)
 suite=ET.parse(args.junit).getroot();tests=int(suite.attrib.get("tests",0));failures=int(suite.attrib.get("failures",0));errors=int(suite.attrib.get("errors",0));skipped=int(suite.attrib.get("skipped",0));duration=float(suite.attrib.get("time",0));require(tests==contract["required_complete_registered_tests"] and failures==errors==skipped==0,"complete regression differs")
 result={"schema":"worldmodel.round633.packaging-regression-seal-evidence.v1","status":"pass","seal_gate":10,"seal_gate_closed":True,"contract_sha256":sha(args.contract),"authoritative_gate_evidence_files":len(hashes),"authoritative_focused_checks_passed":checks,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,"installed_parity_files":len(source_hashes),"installed_cli_parity_files":len(cli_hashes),"source_file_sha256":source_hashes,"installed_file_sha256":installed_hashes,"installed_cli_sha256":cli_hashes,"source_functional_sha256":sd,"installed_functional_sha256":idg,"python_strict_compile_passed":True,"strict_native_build_passed":True,"predecessor_round":632,"predecessor_evidence_identity":prev["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
