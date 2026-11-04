#!/usr/bin/env python3
"""Gate 10: Round 640 focused replay, installed parity, and complete regression seal."""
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
def functional_digest(python_root:Path)->str:
    code="""import hashlib,json,sys,torch
from src.builtin_physical_recurrent_architecture import parameter_inventory
from src.builtin_physical_recurrent_model import member_seed
from src.platform_owned_compute_portability import route_device
from src.platform_owned_evaluation_lifecycle import initial_state,advance
from src.platform_owned_training_engine import project_gradient
d={'parameters':parameter_inventory({'state_width':4,'event_width':2,'action_width':3,'hidden_width':128,'body_embedding_width':16,'maximum_body_count':64,'ensemble_members':5,'horizons':[1,4,8]}),'member_seeds':[member_seed(640003,i) for i in range(5)],'device':route_device('auto',{'cuda_available':True,'cuda_verified':False}),'state':advance(initial_state('probe'),'start_training','0'*64),'projection':project_gradient(torch.tensor([-1.,-2.],dtype=torch.float64),[torch.tensor([1.,0.],dtype=torch.float64),torch.tensor([0.,1.],dtype=torch.float64)]).tolist()};print(hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
    env=dict(os.environ);env["PYTHONPATH"]=str(python_root);result=subprocess.run([sys.executable,"-c",code],cwd=python_root,env=env,capture_output=True,text=True,timeout=300);require(result.returncode==0,"functional inspection failed: "+result.stderr);return result.stdout.strip()
def main()->int:
    p=argparse.ArgumentParser();p.add_argument("--contract",type=Path,default=ROOT/"specs/round640_gate10_packaging_regression_contract.json");p.add_argument("--build",type=Path,default=ROOT/"build-round640-gate10-ninja");p.add_argument("--install",type=Path,default=ROOT/"install-round640");p.add_argument("--junit",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();contract=load(a.contract);require(contract["status"]=="frozen-before-execution" and contract["frozen_before_execution"],"contract not frozen");identities=contract["required_gate_evidence_identities"];require(len(identities)==contract["required_focused_gates"],"focused gate count differs");checks=0;hashes={}
    for gate,(name,expected) in enumerate(identities.items(),1):
        path=ROOT/"data"/name;evidence=load(path);require(evidence.get("status")=="pass" and evidence.get("seal_gate")==gate and evidence.get("seal_gate_closed") is True,name+" not closed");require(evidence.get("evidence_identity")==expected and identity(evidence)==expected,name+" identity differs");require(evidence.get("actual_training_executed") is False and evidence.get("hardware_dispatch_performed") is False and evidence.get("deployment_approved") is False and evidence.get("physical_execution_authorized") is False,name+" authority differs");checks+=int(evidence["checks_passed"]);hashes[name]=sha(path)
    require(checks==contract["required_focused_checks"],"focused checks differ");installed=a.install.resolve()/"share/worldmodel/python";source_hashes={};installed_hashes={}
    for relative in contract["required_source_installed_files"]:
        source=ROOT/relative;target=installed/relative;require(target.is_file() and source.read_bytes()==target.read_bytes(),relative+" installed parity differs");source_hashes[relative]=sha(source);installed_hashes[relative]=sha(target)
    cli_hashes={}
    for name in contract["required_installed_clis"]:
        source=ROOT/name;target=a.install.resolve()/"bin"/name;require(target.is_file() and source.read_bytes()==target.read_bytes(),name+" installed parity differs");probe=subprocess.run([sys.executable,"-m","py_compile",str(target)],capture_output=True,text=True,timeout=60);require(probe.returncode==0,name+" installed compile differs");cli_hashes[name]=sha(target)
    source_digest=functional_digest(ROOT);installed_digest=functional_digest(installed);require(source_digest==installed_digest,"installed functional behavior differs")
    harnesses=["640_builtin_architecture_contract_harness.py","640_canonical_trajectory_tensorizer_harness.py","640_builtin_physical_recurrent_model_harness.py","640_platform_owned_training_engine_harness.py","640_platform_owned_initial_checkpoint_harness.py","640_platform_owned_evaluation_lifecycle_harness.py","640_platform_owned_compute_portability_harness.py","640_platform_owned_single_command_job_harness.py","640_independent_no_code_backend_acceptance_harness.py"];replay={}
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round640-gate10-") as directory:
        for index,name in enumerate(harnesses):
            output=Path(directory)/(name+".json");run=subprocess.run([sys.executable,str(ROOT/"experiments"/name),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=900);require(run.returncode==0,name+" replay failed: "+run.stdout+run.stderr);evidence=load(output);require(evidence.get("evidence_identity")==identities[list(identities)[index]],name+" replay identity differs");replay[name]=evidence["checks_passed"]
    predecessor=load(ROOT/"data"/contract["required_predecessor"]["file"]);require(predecessor.get("evidence_identity")==contract["required_predecessor"]["evidence_identity"] and identity(predecessor)==predecessor["evidence_identity"] and predecessor.get("seal_gate_closed") is True,"predecessor differs");compile_result=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),*[str(ROOT/"experiments"/name) for name in harnesses]],capture_output=True,text=True,timeout=180);require(compile_result.returncode==0,"Python compile differs");strict_env=dict(os.environ);strict_env["CL"]=(strict_env.get("CL","")+" /WX").strip();strict=subprocess.run(["cmake","--build",str(a.build),"--config","Release","--parallel","8"],env=strict_env,capture_output=True,text=True,timeout=1200);require(strict.returncode==0,"strict build failed: "+strict.stdout+strict.stderr)
    suite=ET.parse(a.junit).getroot();tests=int(suite.attrib.get("tests",0));failures=int(suite.attrib.get("failures",0));errors=int(suite.attrib.get("errors",0));skipped=int(suite.attrib.get("skipped",0));duration=float(suite.attrib.get("time",0));require(tests==contract["required_complete_registered_tests"] and failures==errors==skipped==0,"complete regression differs");result={"schema":"worldmodel.round640.packaging-regression-seal-evidence.v1","status":"pass","seal_gate":10,"seal_gate_closed":True,"contract_sha256":sha(a.contract),"authoritative_gate_evidence_files":len(hashes),"authoritative_focused_checks_passed":checks,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,"installed_parity_files":len(source_hashes),"installed_cli_parity_files":len(cli_hashes),"installed_cli_behavior_verified":True,"source_file_sha256":source_hashes,"installed_file_sha256":installed_hashes,"installed_cli_sha256":cli_hashes,"source_functional_sha256":source_digest,"installed_functional_sha256":installed_digest,"python_strict_compile_passed":True,"strict_native_build_passed":True,"predecessor_round":639,"predecessor_evidence_identity":predecessor["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"implementation_verdict":"no_code_implementation_ready_external_execution_required","full_journey_verdict":"not_accepted_external_execution_missing","actual_external_evaluation_performed":False,"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"checkpoint_training_writes":0,"actual_physical_trials_performed":False,"hardware_measurements_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"actuation_authorized":False,"physical_execution_authorized":False};result["evidence_identity"]=identity(result);rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())
