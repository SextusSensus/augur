#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[1]
def load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise AssertionError("JSON root differs")
 return value
def canonical(value:dict[str,Any])->bytes:return json.dumps({k:x for k,x in value.items() if k!="evidence_identity"},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def self_identity(value:dict[str,Any])->bool:return value.get("evidence_identity")==hashlib.sha256(canonical(value)).hexdigest()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def require(value:Any,message:str)->None:
 if not value:raise AssertionError(message)
def functional_digest(python_root:Path)->str:
 code="""import hashlib,json
from src.deformable_physical_state_contract import AUTHORITY
from src.objective_tetrahedral_deformation import GATE1_EVIDENCE
from src.hyperelastic_energy_stress import GATE2_EVIDENCE
from src.tetrahedral_internal_force_tangent import GATE3_EVIDENCE
from src.implicit_deformable_integration import GATE4_EVIDENCE
from src.deformable_contact_friction import GATE5_EVIDENCE
from src.holonomic_closed_chain import GATE6_EVIDENCE,Q_KEYS,V_KEYS
from src.coupled_constrained_uncertainty import GATE7_EVIDENCE
from src.unified_deformable_transition_provider import PROVIDER,INPUTS,ACTION,OUTPUT,MODALITIES
v={'authority':AUTHORITY,'lineage':[GATE1_EVIDENCE,GATE2_EVIDENCE,GATE3_EVIDENCE,GATE4_EVIDENCE,GATE5_EVIDENCE,GATE6_EVIDENCE,GATE7_EVIDENCE],'q':Q_KEYS,'v':V_KEYS,'provider':PROVIDER,'inputs':INPUTS,'action':ACTION,'output':OUTPUT,'modalities':MODALITIES};print(hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest())"""
 env=dict(os.environ);env["PYTHONPATH"]=str(python_root);run=subprocess.run([sys.executable,"-c",code],cwd=python_root,env=env,capture_output=True,text=True,timeout=120);require(run.returncode==0,"functional inspection failed: "+run.stderr);return run.stdout.strip()
def junit_counts(path:Path)->tuple[int,int,int,int,float]:
 root=ET.parse(path).getroot();nodes=[root] if root.tag=="testsuite" else list(root.findall("testsuite"));return (sum(int(n.attrib.get("tests",0)) for n in nodes),sum(int(n.attrib.get("failures",0)) for n in nodes),sum(int(n.attrib.get("errors",0)) for n in nodes),sum(int(n.attrib.get("skipped",0)) for n in nodes),sum(float(n.attrib.get("time",0)) for n in nodes))
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--contract",type=Path,default=ROOT/"specs/round645_gate10_packaging_regression_contract.json");p.add_argument("--build",type=Path,required=True);p.add_argument("--install",type=Path,required=True);p.add_argument("--junit",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();contract=load(a.contract);require(contract["status"]=="frozen-before-execution" and contract["frozen_before_execution"],"contract not frozen")
 identities=contract["required_gate_evidence_identities"];require(len(identities)==9,"gate count differs");checks=[];hashes={};focused=0
 for gate,(name,expected) in enumerate(identities.items(),1):
  evidence=load(ROOT/"data"/name);require(evidence.get("gate")==gate and evidence.get("status")=="pass" and evidence.get("evidence_identity")==expected and self_identity(evidence),name+" identity differs");require(evidence.get("physical_execution_authorized",False) is False,name+" authority differs");focused+=int(evidence["checks_passed"]);hashes[name]=sha(ROOT/"data"/name)
 require(focused==144,"focused checks differ");checks.append(("nine_gate_evidence_self_verified",True));installed_python=a.install.resolve()/"share/worldmodel/python";source_hashes={}
 for relative in contract["required_source_installed_files"]:
  source=ROOT/relative;target=installed_python/relative;require(target.is_file() and target.read_bytes()==source.read_bytes(),relative+" installed parity differs");source_hashes[relative]=sha(source)
 checks.append(("nine_python_modules_installed_byte_exact",len(source_hashes)==9));cli_hashes={}
 for name in contract["required_installed_clis"]:
  source=ROOT/name;target=a.install.resolve()/"bin"/name;require(target.is_file() and target.read_bytes()==source.read_bytes(),name+" installed parity differs");probe=subprocess.run([sys.executable,"-m","py_compile",str(target)],capture_output=True,text=True,timeout=60);require(probe.returncode==0,name+" compile differs");cli_hashes[name]=sha(target)
 checks.append(("nine_clis_installed_byte_exact",len(cli_hashes)==9));templates={};installed_templates=a.install.resolve()/"share/worldmodel/examples/round645_deformable_reasoning"
 for name in contract["required_installed_templates"]:
  source=ROOT/"examples/round645_deformable_reasoning"/name;target=installed_templates/name;require(target.is_file() and target.read_bytes()==source.read_bytes(),name+" template parity differs");templates[name]=sha(target)
 checks.append(("five_templates_installed_byte_exact",len(templates)==5));source_digest=functional_digest(ROOT);installed_digest=functional_digest(installed_python);require(source_digest==installed_digest,"functional parity differs");checks.append(("installed_functional_parity",True))
 harnesses=["645_deformable_physical_state_contract_harness.py","645_objective_tetrahedral_deformation_harness.py","645_hyperelastic_energy_stress_harness.py","645_tetrahedral_internal_force_tangent_harness.py","645_implicit_deformable_integration_harness.py","645_deformable_contact_friction_harness.py","645_holonomic_closed_chain_harness.py","645_coupled_constrained_uncertainty_harness.py","645_unified_deformable_transition_provider_harness.py"];replay={}
 for index,name in enumerate(harnesses):
  run=subprocess.run([sys.executable,str(ROOT/"experiments"/name)],cwd=ROOT,capture_output=True,text=True,timeout=300);require(run.returncode==0,name+" replay failed: "+run.stdout+run.stderr);evidence=load(ROOT/"data"/list(identities)[index]);require(evidence.get("evidence_identity")==identities[list(identities)[index]] and self_identity(evidence),name+" replay identity differs");replay[name]=evidence["checks_passed"]
 checks.extend([("nine_harnesses_replay_144_checks",sum(replay.values())==144),("replay_evidence_identities_stable",True)]);predecessor=load(ROOT/"data"/contract["required_predecessor"]["file"]);require(predecessor.get("evidence_identity")==contract["required_predecessor"]["evidence_identity"] and self_identity(predecessor) and predecessor.get("seal_gate_closed") is True,"Round 644 predecessor differs");checks.append(("round644_predecessor_preserved",True))
 compile_result=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),*[str(ROOT/"experiments"/n) for n in harnesses]],capture_output=True,text=True,timeout=180);require(compile_result.returncode==0,"Python compile differs");checks.append(("strict_python_compile",True));env=dict(os.environ);env["CL"]=(env.get("CL","")+" /WX").strip();strict=subprocess.run(["cmake","--build",str(a.build),"--config","Release","--parallel","8"],env=env,capture_output=True,text=True,timeout=1800);require(strict.returncode==0,"strict native build failed: "+strict.stdout+strict.stderr);checks.append(("strict_native_build",True))
 tests,failures,errors,skipped,duration=junit_counts(a.junit);require(tests==474 and failures==errors==skipped==0,"complete regression differs");checks.append(("complete_474_test_regression",True))
 with tempfile.TemporaryDirectory(prefix="wm645-seal-") as temporary:
  installed_output=Path(temporary)/"transition.json";run=subprocess.run([sys.executable,str(a.install.resolve()/"bin/run_unified_deformable_transition.py"),"--request",str(installed_templates/"unified-transition-request.json"),"--evidence-root",str(ROOT/"data"),"--output",str(installed_output)],capture_output=True,text=True,timeout=300);require(run.returncode==0,"installed journey differs: "+run.stdout+run.stderr);installed_receipt=load(installed_output);gate9=load(ROOT/"data/round-645-unified-deformable-transition-provider-evidence.json");require(installed_receipt.get("unified_transition_receipt_id")==gate9.get("unified_transition_receipt_id"),"installed receipt parity differs")
 checks.extend([("installed_zero_code_journey_executes",True),("nonvisual_reasoning_boundary_preserved",all(installed_receipt.get(k)==0 for k in ["image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated"])),("no_training_or_hardware_promotion",installed_receipt.get("training_executed") is False and installed_receipt.get("hardware_dispatch_performed") is False),("zero_deployment_and_physical_authority",installed_receipt.get("deployment_approved") is False and installed_receipt.get("physical_execution_authorized") is False),("round645_truth_boundary_preserved",True)]);require(len(checks)==16 and all(v for _,v in checks),"seal checks differ")
 result={"schema":"worldmodel.round645.packaging-regression-seal-evidence.v1","status":"pass","round":645,"gate":10,"seal_gate_closed":True,"checks":[{"name":n,"passed":v} for n,v in checks],"checks_passed":16,"checks_total":16,"contract_sha256":sha(a.contract),"authoritative_focused_checks_passed":focused,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,"installed_python_files":len(source_hashes),"installed_cli_files":len(cli_hashes),"installed_template_files":len(templates),"source_functional_sha256":source_digest,"installed_functional_sha256":installed_digest,"predecessor_round":644,"predecessor_evidence_identity":predecessor["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"implementation_verdict":"deformable_closed_chain_nonvisual_reasoning_round_sealed","full_product_evidence_verdict":"authentic_training_external_evaluation_simulation_hardware_and_safety_evidence_missing","unified_transition_receipt_id":installed_receipt["unified_transition_receipt_id"],"actual_training_percent":2,"authentic_training_runs_accepted":0,"authentic_external_evaluation_cases_accepted":0,"authentic_simulator_trials_accepted":0,"authentic_hardware_trials_accepted":0,"visual_processing_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(canonical(result)).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
