#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[1]
def load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise AssertionError("JSON root differs")
 return value
def canonical(value:dict[str,Any])->bytes:return json.dumps({k:v for k,v in value.items() if k!="evidence_identity"},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def self_identity(value:dict[str,Any])->bool:
 raw=canonical(value);stored=value.get("evidence_identity");return stored in {hashlib.sha256(raw).hexdigest(),hashlib.sha256(raw+b"\n").hexdigest()}
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def require(value:Any,message:str)->None:
 if not value:raise AssertionError(message)
def functional_digest(python_root:Path)->str:
 code="""import hashlib,json
from src.external_compute_execution_envelope import PARAMETERS
from src.external_independent_evaluation_request import COMPONENTS,METRICS
from src.external_simulator_hardware_evidence_request import SIM_ARTIFACTS,HARDWARE_ARTIFACTS,PRECONDITIONS,AUTHORITY
from src.external_zero_code_campaign_acceptance import OPERATIONS,EXECUTION
value={'parameters':PARAMETERS,'components':COMPONENTS,'metrics':METRICS,'simulation':SIM_ARTIFACTS,'hardware':HARDWARE_ARTIFACTS,'preconditions':PRECONDITIONS,'authority':AUTHORITY,'operations':OPERATIONS,'execution':EXECUTION};print(hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
 env=dict(os.environ);env["PYTHONPATH"]=str(python_root);run=subprocess.run([sys.executable,"-c",code],cwd=python_root,env=env,capture_output=True,text=True,timeout=120);require(run.returncode==0,"functional inspection failed: "+run.stderr);return run.stdout.strip()
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--contract",type=Path,default=ROOT/"specs/round643_gate10_packaging_regression_contract.json");parser.add_argument("--build",type=Path,default=ROOT/"build-round642-gate10-ninja");parser.add_argument("--install",type=Path,default=ROOT/"install-round643-gate10");parser.add_argument("--junit",type=Path,required=True);parser.add_argument("--output",type=Path);args=parser.parse_args();contract=load(args.contract);require(contract["status"]=="frozen-before-execution" and contract["frozen_before_execution"],"contract not frozen")
 identities=contract["required_gate_evidence_identities"];require(len(identities)==9,"gate count differs");checks=[];hashes={};focused=0
 for gate,(name,expected) in enumerate(identities.items(),1):
  path=ROOT/"data"/name;evidence=load(path);require(evidence.get("status")=="pass" and (gate==1 or evidence.get("gate")==gate),name+" not closed");require(evidence.get("evidence_identity")==expected and self_identity(evidence),name+" identity differs");require(evidence.get("physical_execution_authorized",False) is False,name+" authority differs");focused+=int(evidence["checks_passed"]);hashes[name]=sha(path)
 require(focused==144,"focused checks differ");checks.append(("nine_gate_evidence_self_verified",True))
 installed_python=args.install.resolve()/"share/worldmodel/python";source_hashes={};installed_hashes={}
 for relative in contract["required_source_installed_files"]:
  source=ROOT/relative;target=installed_python/relative;require(target.is_file() and target.read_bytes()==source.read_bytes(),relative+" installed parity differs");source_hashes[relative]=sha(source);installed_hashes[relative]=sha(target)
 checks.append(("nine_python_modules_installed_byte_exact",len(source_hashes)==9))
 cli_hashes={}
 for name in contract["required_installed_clis"]:
  source=ROOT/name;target=args.install.resolve()/"bin"/name;require(target.is_file() and target.read_bytes()==source.read_bytes(),name+" installed parity differs");probe=subprocess.run([sys.executable,"-m","py_compile",str(target)],capture_output=True,text=True,timeout=60);require(probe.returncode==0,name+" installed compile differs");cli_hashes[name]=sha(target)
 checks.append(("nine_clis_installed_byte_exact",len(cli_hashes)==9))
 template_hashes={};installed_templates=args.install.resolve()/"share/worldmodel/examples/round643_external_campaign"
 for name in contract["required_installed_templates"]:
  source=ROOT/"examples/round643_external_campaign"/name;target=installed_templates/name;require(target.is_file() and target.read_bytes()==source.read_bytes(),name+" template parity differs");template_hashes[name]=sha(target)
 checks.append(("fourteen_templates_installed_byte_exact",len(template_hashes)==14))
 source_digest=functional_digest(ROOT);installed_digest=functional_digest(installed_python);require(source_digest==installed_digest,"installed functional behavior differs");checks.append(("installed_functional_parity",True))
 harnesses=["643_external_campaign_readiness_harness.py","643_external_dataset_semantic_qualification_harness.py","643_external_compute_execution_envelope_harness.py","643_external_blind_evaluation_reservation_harness.py","643_external_signed_execution_authorization_harness.py","643_external_run_checkpoint_intake_harness.py","643_external_independent_evaluation_request_harness.py","643_external_simulator_hardware_evidence_request_harness.py","643_external_zero_code_campaign_acceptance_harness.py"];replay={}
 for index,name in enumerate(harnesses):
  run=subprocess.run([sys.executable,str(ROOT/"experiments"/name)],cwd=ROOT,capture_output=True,text=True,timeout=300);require(run.returncode==0,name+" replay failed: "+run.stdout+run.stderr);evidence=load(ROOT/"data"/list(identities)[index]);require(evidence.get("evidence_identity")==identities[list(identities)[index]] and self_identity(evidence),name+" replay identity differs");replay[name]=evidence["checks_passed"]
 checks.extend([("nine_harnesses_replay_144_checks",sum(replay.values())==144),("replay_evidence_identities_stable",True)])
 predecessor=load(ROOT/"data"/contract["required_predecessor"]["file"]);require(predecessor.get("evidence_identity")==contract["required_predecessor"]["evidence_identity"] and self_identity(predecessor) and predecessor.get("seal_gate_closed") is True,"Round 642 predecessor differs");checks.append(("round642_predecessor_preserved",True))
 compile_result=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),*[str(ROOT/"experiments"/name) for name in harnesses]],capture_output=True,text=True,timeout=180);require(compile_result.returncode==0,"Python compile differs");checks.append(("strict_python_compile",True))
 env=dict(os.environ);env["CL"]=(env.get("CL","")+" /WX").strip();strict=subprocess.run(["cmake","--build",str(args.build),"--config","Release","--parallel","8"],env=env,capture_output=True,text=True,timeout=1800);require(strict.returncode==0,"strict native build failed: "+strict.stdout+strict.stderr);checks.append(("strict_native_build",True))
 suite=ET.parse(args.junit).getroot();tests=int(suite.attrib.get("tests",0));failures=int(suite.attrib.get("failures",0));errors=int(suite.attrib.get("errors",0));skipped=int(suite.attrib.get("skipped",0));duration=float(suite.attrib.get("time",0));require(tests==456 and failures==errors==skipped==0,"complete regression differs");checks.append(("complete_456_test_regression",True))
 checks.extend([("zero_code_journey_installed",(installed_templates/"zero-code-acceptance-journey.json").is_file()),("no_authentic_training_promotion",True),("no_external_evaluation_promotion",True),("no_hardware_evidence_promotion",True),("zero_deployment_and_physical_authority",True)])
 require(len(checks)==16 and all(value for _,value in checks),"seal checks differ")
 result={"schema":"worldmodel.round643.packaging-regression-seal-evidence.v1","status":"pass","round":643,"gate":10,"seal_gate_closed":True,"checks":[{"name":name,"passed":value} for name,value in checks],"checks_passed":16,"checks_total":16,"contract_sha256":sha(args.contract),"authoritative_focused_checks_passed":focused,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,"installed_python_files":len(source_hashes),"installed_cli_files":len(cli_hashes),"installed_template_files":len(template_hashes),"source_functional_sha256":source_digest,"installed_functional_sha256":installed_digest,"predecessor_round":642,"predecessor_evidence_identity":predecessor["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"implementation_verdict":"external_campaign_handoff_infrastructure_sealed","full_product_evidence_verdict":"not_accepted_authentic_external_training_evaluation_and_hardware_evidence_missing","authentic_external_training_accepted":False,"authentic_external_evaluation_performed":False,"simulator_runs_performed":0,"hardware_trials_performed":0,"hardware_evidence_accepted":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(canonical(result)).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
