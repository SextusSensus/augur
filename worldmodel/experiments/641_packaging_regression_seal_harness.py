#!/usr/bin/env python3
"""Round 641 Gate 10 focused replay, install parity, and complete regression seal."""
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
def load(path:Path)->dict[str,Any]:
    value=json.loads(path.read_text());
    if not isinstance(value,dict):raise AssertionError("JSON root differs")
    return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def require(value:Any,message:str)->None:
    if not value:raise AssertionError(message)
def identity(value:dict[str,Any])->str:return hashlib.sha256(json.dumps({k:v for k,v in value.items() if k!="evidence_identity"},sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def canonical_identity(value:dict[str,Any])->str:return hashlib.sha256((json.dumps({k:v for k,v in value.items() if k!="evidence_identity"},sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()).hexdigest()
def functional_digest(python_root:Path)->str:
    code="""import hashlib,json,sys
from src.platform_owned_bounded_optimizer_step import learning_rate
from src.platform_owned_postfreeze_evaluation import EVENTS
from src.platform_owned_signed_model_export import public_key_hex
from src.platform_owned_validation_selection import POLICY
d={'lr':[learning_rate(i,17) for i in (1,2,17)],'events':EVENTS,'policy':POLICY,'public_key':public_key_hex()};print(hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
    env=dict(os.environ);env["PYTHONPATH"]=str(python_root);result=subprocess.run([sys.executable,"-c",code],cwd=python_root,env=env,capture_output=True,text=True,timeout=300);require(result.returncode==0,"functional inspection failed: "+result.stderr);return result.stdout.strip()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--contract",type=Path,default=ROOT/"specs/round641_gate10_packaging_regression_contract.json");p.add_argument("--build",type=Path,default=ROOT/"build-round641-gate10-ninja");p.add_argument("--install",type=Path,default=ROOT/"install-round641");p.add_argument("--junit",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();contract=load(a.contract);require(contract["status"]=="frozen-before-execution" and contract["frozen_before_execution"],"contract not frozen");identities=contract["required_gate_evidence_identities"];require(len(identities)==contract["required_focused_gates"],"focused gate count differs");checks=0;hashes={}
    for gate,(name,expected) in enumerate(identities.items(),1):
        path=ROOT/"data"/name;evidence=load(path);require(evidence.get("status")=="pass" and evidence.get("gate")==gate,name+" not closed");require(evidence.get("evidence_identity")==expected and canonical_identity(evidence)==expected,name+" identity differs");require(all(evidence.get(key,False) is False for key in ("hardware_dispatch_performed","deployment_approved","physical_execution_authorized")),name+" authority differs");checks+=int(evidence["checks_passed"]);hashes[name]=sha(path)
    require(checks==contract["required_focused_checks"],"focused checks differ");installed=a.install.resolve()/"share/worldmodel/python";source_hashes={};installed_hashes={}
    for relative in contract["required_source_installed_files"]:
        source=ROOT/relative;target=installed/relative;require(target.is_file() and source.read_bytes()==target.read_bytes(),relative+" installed parity differs");source_hashes[relative]=sha(source);installed_hashes[relative]=sha(target)
    cli_hashes={}
    for name in contract["required_installed_clis"]:
        source=ROOT/name;target=a.install.resolve()/"bin"/name;require(target.is_file() and source.read_bytes()==target.read_bytes(),name+" installed parity differs");probe=subprocess.run([sys.executable,"-m","py_compile",str(target)],capture_output=True,text=True,timeout=60);require(probe.returncode==0,name+" installed compile differs");cli_hashes[name]=sha(target)
    source_digest=functional_digest(ROOT);installed_digest=functional_digest(installed);require(source_digest==installed_digest,"installed functional behavior differs");harnesses=["641_training_execution_authorization_harness.py","641_external_dataset_intake_harness.py","641_role_split_streaming_sampler_harness.py","641_bounded_optimizer_step_harness.py","641_post_step_checkpoint_resume_harness.py","641_validation_selection_harness.py","641_postfreeze_evaluation_harness.py","641_signed_model_export_harness.py","641_independent_runner_acceptance_harness.py"];replay={}
    for index,name in enumerate(harnesses):
        run=subprocess.run([sys.executable,str(ROOT/"experiments"/name)],cwd=ROOT,capture_output=True,text=True,timeout=900);require(run.returncode==0,name+" replay failed: "+run.stdout+run.stderr);evidence=load(ROOT/"data"/list(identities)[index]);require(evidence.get("evidence_identity")==identities[list(identities)[index]],name+" replay identity differs");replay[name]=evidence["checks_passed"]
    predecessor=load(ROOT/"data"/contract["required_predecessor"]["file"]);require(predecessor.get("evidence_identity")==contract["required_predecessor"]["evidence_identity"] and identity(predecessor)==predecessor["evidence_identity"] and predecessor.get("seal_gate_closed") is True,"predecessor differs");compile_result=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),*[str(ROOT/"experiments"/name) for name in harnesses]],capture_output=True,text=True,timeout=180);require(compile_result.returncode==0,"Python compile differs");strict_env=dict(os.environ);strict_env["CL"]=(strict_env.get("CL","")+" /WX").strip();strict=subprocess.run(["cmake","--build",str(a.build),"--config","Release","--parallel","8"],env=strict_env,capture_output=True,text=True,timeout=1200);require(strict.returncode==0,"strict build failed: "+strict.stdout+strict.stderr)
    suite=ET.parse(a.junit).getroot();tests=int(suite.attrib.get("tests",0));failures=int(suite.attrib.get("failures",0));errors=int(suite.attrib.get("errors",0));skipped=int(suite.attrib.get("skipped",0));duration=float(suite.attrib.get("time",0));require(tests==contract["required_complete_registered_tests"] and failures==errors==skipped==0,"complete regression differs");result={"schema":"worldmodel.round641.packaging-regression-seal-evidence.v1","status":"pass","seal_gate":10,"seal_gate_closed":True,"contract_sha256":sha(a.contract),"authoritative_gate_evidence_files":len(hashes),"authoritative_focused_checks_passed":checks,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,"installed_parity_files":len(source_hashes),"installed_cli_parity_files":len(cli_hashes),"installed_cli_behavior_verified":True,"source_file_sha256":source_hashes,"installed_file_sha256":installed_hashes,"installed_cli_sha256":cli_hashes,"source_functional_sha256":source_digest,"installed_functional_sha256":installed_digest,"python_strict_compile_passed":True,"strict_native_build_passed":True,"predecessor_round":640,"predecessor_evidence_identity":predecessor["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"implementation_verdict":"executable_no_code_runner_ready_external_execution_required","full_journey_verdict":"not_accepted_external_execution_missing","contract_probe_optimizer_steps":2,"contract_probe_checkpoint_writes":1,"authentic_external_optimizer_steps":0,"authentic_external_checkpoint_writes":0,"authentic_external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"actuation_authorized":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
