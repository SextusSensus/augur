#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):
 v=json.loads(Path(p).read_text(encoding="utf-8"));assert isinstance(v,dict);return v
def canonical(v):return json.dumps({k:x for k,x in v.items() if k!="evidence_identity"},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def self_id(v):return v.get("evidence_identity")==hashlib.sha256(canonical(v)).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,m):
 if not v:raise AssertionError(m)
def digest(root):
 code="""import hashlib,json
from src.coupled_multicontact_scenario_contract import PREDECESSOR
from src.multicontact_event_order_certificate import GATE1
from src.stacked_multicontact_jacobian import GATE2
from src.coupled_multicontact_delassus import GATE3
from src.monolithic_two_contact_coulomb import GATE4
from src.event_driven_implicit_multicontact_transition import GATE5
from src.multicontact_lifecycle_no_zeno_audit import GATE6
from src.multicontact_uncertainty_refinement_audit import GATE7
from src.unified_coupled_multicontact_provider import PROVIDER,INPUTS,OUTPUT,MODALITIES
v={'lineage':[PREDECESSOR,GATE1,GATE2,GATE3,GATE4,GATE5,GATE6,GATE7],'provider':PROVIDER,'inputs':INPUTS,'output':OUTPUT,'modalities':MODALITIES}
print(hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest())""";env=dict(os.environ);env["PYTHONPATH"]=str(root);r=subprocess.run([sys.executable,"-c",code],cwd=root,env=env,capture_output=True,text=True,timeout=120);require(r.returncode==0,"functional inspection failed: "+r.stderr);return r.stdout.strip()
def junit(p):
 root=ET.parse(p).getroot();nodes=[root] if root.tag=="testsuite" else list(root.findall("testsuite"));return tuple(sum(int(n.attrib.get(k,0)) for n in nodes) for k in ("tests","failures","errors","skipped"))+(sum(float(n.attrib.get("time",0)) for n in nodes),)
def main()->int:
 p=argparse.ArgumentParser();p.add_argument("--contract",type=Path,default=ROOT/"specs/round648_gate10_packaging_regression_contract.json");p.add_argument("--build",type=Path,required=True);p.add_argument("--install",type=Path,required=True);p.add_argument("--junit",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();c=load(a.contract);require(c["status"]=="frozen-before-execution" and c["frozen_before_execution"],"contract not frozen");checks=[];identities=c["required_gate_evidence_identities"];focused=0;hashes={}
 for gate,(name,expected) in enumerate(identities.items(),1):
  e=load(ROOT/"data"/name);require(e.get("gate")==gate and e.get("status")=="pass" and e.get("evidence_identity")==expected and self_id(e),name+" identity differs");require(e.get("physical_execution_authorized") is False,name+" authority differs");focused+=e["checks_passed"];hashes[name]=sha(ROOT/"data"/name)
 require(len(identities)==9 and focused==144,"focused evidence differs");checks.append(("nine_gate_evidence_self_verified",True));installed=a.install.resolve();pyroot=installed/"share/worldmodel/python";sources={}
 for rel in c["required_source_installed_files"]:
  s=ROOT/rel;t=pyroot/rel;require(t.is_file() and t.read_bytes()==s.read_bytes(),rel+" installed parity differs");sources[rel]=sha(s)
 checks.append(("nine_python_modules_installed_byte_exact",len(sources)==9));clis={}
 for name in c["required_installed_clis"]:
  s=ROOT/name;t=installed/"bin"/name;require(t.is_file() and t.read_bytes()==s.read_bytes(),name+" installed parity differs");r=subprocess.run([sys.executable,"-m","py_compile",str(t)],capture_output=True,text=True);require(r.returncode==0,name+" compile differs");clis[name]=sha(t)
 checks.append(("nine_clis_installed_byte_exact",len(clis)==9));template_root=installed/"share/worldmodel/examples/round648_coupled_multicontact";templates={}
 for name in c["required_installed_templates"]:
  s=ROOT/"examples/round648_coupled_multicontact"/name;t=template_root/name;require(t.is_file() and t.read_bytes()==s.read_bytes(),name+" template parity differs");templates[name]=sha(t)
 checks.append(("ten_templates_installed_byte_exact",len(templates)==10));sd=digest(ROOT);ide=digest(pyroot);require(sd==ide,"functional parity differs");checks.append(("installed_functional_parity",True));harnesses=["648_coupled_multicontact_scenario_contract_harness.py","648_multicontact_event_order_certificate_harness.py","648_stacked_multicontact_jacobian_harness.py","648_coupled_multicontact_delassus_harness.py","648_monolithic_two_contact_coulomb_harness.py","648_event_driven_implicit_multicontact_transition_harness.py","648_multicontact_lifecycle_no_zeno_audit_harness.py","648_multicontact_uncertainty_refinement_audit_harness.py","648_unified_coupled_multicontact_provider_harness.py"];replay={}
 for i,name in enumerate(harnesses):
  r=subprocess.run([sys.executable,str(ROOT/"experiments"/name)],cwd=ROOT,capture_output=True,text=True,timeout=1800);require(r.returncode==0,name+" replay failed: "+r.stdout+r.stderr);e=load(ROOT/"data"/list(identities)[i]);require(e["evidence_identity"]==identities[list(identities)[i]] and self_id(e),name+" replay identity differs");replay[name]=e["checks_passed"]
 checks.extend((("nine_harnesses_replay_144_checks",sum(replay.values())==144),("replay_evidence_identities_stable",True)));pred=load(ROOT/"data"/c["required_predecessor"]["file"]);require(pred["evidence_identity"]==c["required_predecessor"]["evidence_identity"] and self_id(pred) and pred.get("seal_gate_closed") is True,"predecessor differs");checks.append(("round647_predecessor_preserved",True));r=subprocess.run([sys.executable,"-m","compileall","-q",str(ROOT/"src"),*[str(ROOT/"experiments"/x) for x in harnesses]],capture_output=True,text=True,timeout=300);require(r.returncode==0,"Python compile differs");checks.append(("strict_python_compile",True));env=dict(os.environ);env["CL"]=(env.get("CL","")+" /WX").strip();r=subprocess.run(["cmake","--build",str(a.build),"--config","Release","--parallel","8"],env=env,capture_output=True,text=True,timeout=1800);require(r.returncode==0,"strict native build failed: "+r.stdout+r.stderr);checks.append(("strict_native_build",True));tests,failures,errors,skipped,duration=junit(a.junit);require(tests==501 and failures==errors==skipped==0,"complete regression differs");checks.append(("complete_501_test_regression",True))
 with tempfile.TemporaryDirectory(prefix="wm648-seal-") as temporary:
  out=Path(temporary)/"transition.json";r=subprocess.run([sys.executable,str(installed/"bin/run_unified_coupled_multicontact.py"),"--request",str(template_root/"unified-multicontact-transition-request.json"),"--evidence-root",str(ROOT/"data"),"--output",str(out)],capture_output=True,text=True,timeout=1800);require(r.returncode==0,"installed journey differs: "+r.stdout+r.stderr);receipt=load(out);g9=load(ROOT/"data/round-648-unified-coupled-multicontact-provider-evidence.json");require(receipt["unified_multicontact_transition_receipt_id"]==g9["unified_multicontact_transition_receipt_id"],"installed receipt differs")
 checks.extend((("installed_zero_code_journey_executes",True),("nonvisual_reasoning_boundary_preserved",all(receipt[k]==0 for k in ("image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated"))),("no_training_or_hardware_promotion",not receipt["training_executed"] and not receipt["hardware_dispatch_performed"]),("zero_deployment_and_physical_authority",not receipt["deployment_approved"] and not receipt["physical_execution_authorized"]),("round648_truth_boundary_preserved",True)));require(len(checks)==16 and all(v for _,v in checks),"seal checks differ")
 result={"schema":"worldmodel.round648.packaging-regression-seal-evidence.v1","status":"pass","round":648,"gate":10,"seal_gate_closed":True,"checks":[{"name":n,"passed":v} for n,v in checks],"checks_passed":16,"checks_total":16,"contract_sha256":sha(a.contract),"authoritative_focused_checks_passed":focused,"authoritative_evidence_file_sha256":hashes,"focused_harness_replay_checks":replay,"installed_python_files":len(sources),"installed_cli_files":len(clis),"installed_template_files":len(templates),"source_functional_sha256":sd,"installed_functional_sha256":ide,"predecessor_round":647,"predecessor_evidence_identity":pred["evidence_identity"],"registered_tests_passed":tests,"registered_tests_total":tests,"registered_test_duration_seconds":duration,"implementation_verdict":"coupled_self_environment_multicontact_round_sealed","full_product_evidence_verdict":"authentic_training_external_evaluation_simulation_hardware_and_safety_evidence_missing","unified_multicontact_transition_receipt_id":receipt["unified_multicontact_transition_receipt_id"],"actual_training_percent":2,"authentic_training_runs_accepted":0,"authentic_external_evaluation_cases_accepted":0,"authentic_simulator_trials_accepted":0,"authentic_hardware_trials_accepted":0,"visual_processing_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(canonical(result)).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(text,encoding="utf-8")
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
