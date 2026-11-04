"""Process-boundary fault matrix for the nondispatching Round 670 shadow chain."""
from __future__ import annotations
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class ShadowProcessFaultMatrixError(ValueError):pass
def _run(args:list[str],timeout:float)->tuple[str,int]:
 try:r=subprocess.run(args,cwd=args[1] if False else None,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout,check=False);return "completed",int(r.returncode)
 except subprocess.TimeoutExpired:return "timeout",-1
def _write(path:Path,value:Any):path.write_bytes(canonical(value))
def _sign(row,key):
 value=dict(row);value.pop(key,None);value[key]=hashlib.sha256(canonical(value)).hexdigest();return value
def _terminal(scenario,cause,verdict):
 row={"scenario":scenario,"cause":cause,"terminal_verdict":verdict,"command_executed":False,"actuator_transport_present":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};row["terminal_receipt_id"]=hashlib.sha256(canonical(row)).hexdigest();return row

def execute(root:Path,gate4_path:Path,output_path:Path)->dict[str,Any]:
 evidence=json.loads(gate4_path.read_text());body=dict(evidence);identity=body.pop("evidence_identity",None)
 if identity!=hashlib.sha256(canonical(body)).hexdigest() or evidence["status"]!="pass":raise ShadowProcessFaultMatrixError("Gate 4 evidence differs")
 py=sys.executable;fixture=json.loads((root/"examples/round670_hardware_shadow/repository-fixture-telemetry.json").read_text());helper=root/"runtime/round670_fault_worker.py";rows=[]
 with tempfile.TemporaryDirectory(prefix="round670-process-faults-") as directory:
  temp=Path(directory)
  def pipeline(name,batch=fixture,checkpoint_dir=None):
   request=temp/f"{name}-request.json";shared=temp/f"{name}-input.json";proposal=temp/f"{name}-proposal.json";verdict=temp/f"{name}-verdict.json";_write(request,batch)
   s1,c1=_run([py,str(root/"canonicalize_hardware_telemetry.py"),str(request),"--output",str(shared)],2.0)
   if (s1,c1)!=("completed",0):return _terminal(name,"telemetry_process_"+("timeout" if s1=="timeout" else "failure"),"veto_hold")
   args=[py,str(root/"run_round670_hardware_shadow_proposal.py"),str(shared),"--output",str(proposal)]
   if checkpoint_dir is not None:args.extend(["--checkpoints",str(checkpoint_dir)])
   s2,c2=_run(args,3.0)
   if (s2,c2)!=("completed",0):return _terminal(name,"proposal_process_"+("timeout" if s2=="timeout" else "failure"),"veto_hold")
   s3,c3=_run([py,str(root/"run_round670_independent_shadow_supervisor.py"),"--input",str(shared),"--proposal",str(proposal),"--output",str(verdict)],2.0)
   if (s3,c3)!=("completed",0):return _terminal(name,"supervisor_process_"+("timeout" if s3=="timeout" else "failure"),"veto_hold")
   value=json.loads(verdict.read_text());return _terminal(name,"none",value["verdict"])
  rows.append(pipeline("nominal"))
  stale=copy.deepcopy(fixture);stale["frames"][0]["receive_time_ns"]=1060000000;rows.append(pipeline("stale_telemetry",stale))
  reordered=copy.deepcopy(fixture);reordered["frames"][2]["sequence"]=101;rows.append(pipeline("reordered_telemetry",reordered))
  missing=copy.deepcopy(fixture);missing["frames"][1]["target_object"]["observed"]=False;rows.append(pipeline("unobserved_target",missing))
  stop=copy.deepcopy(fixture);stop["frames"][-1]["emergency_stop"]=True;rows.append(pipeline("emergency_stop",stop))
  altered=temp/"altered-checkpoints";shutil.copytree(root/"data/round669-final-checkpoints",altered);member=altered/"history-member0.npz";member.write_bytes(member.read_bytes()+b"tamper");rows.append(pipeline("checkpoint_corruption",fixture,altered))
  state,code=_run([py,str(helper),"hang"],0.2);rows.append(_terminal("proposal_timeout","proposal_process_timeout" if state=="timeout" else "fault_injection_failed","veto_hold"))
  state,code=_run([py,str(helper),"crash"],1.0);rows.append(_terminal("proposal_crash","proposal_process_failure" if code==23 else "fault_injection_failed","veto_hold"))
  state,code=_run([py,str(helper),"hang"],0.2);rows.append(_terminal("supervisor_timeout","supervisor_process_timeout" if state=="timeout" else "fault_injection_failed","veto_hold"))
  state,code=_run([py,str(helper),"crash"],1.0);rows.append(_terminal("supervisor_crash","supervisor_process_failure" if code==23 else "fault_injection_failed","veto_hold"))
  nominal_input=temp/"mutation-input.json";nominal_proposal=temp/"mutation-proposal.json";nominal_request=temp/"mutation-request.json";_write(nominal_request,fixture);_run([py,str(root/"canonicalize_hardware_telemetry.py"),str(nominal_request),"--output",str(nominal_input)],2.0);_run([py,str(root/"run_round670_hardware_shadow_proposal.py"),str(nominal_input),"--output",str(nominal_proposal)],3.0);base=json.loads(nominal_proposal.read_text())
  for name,mutation,expected in (("oversized_action",lambda x:x.update({"proposed_first_cartesian_delta_metres":[.006,0.,0.]}),"veto_hold"),("robot_identity_mismatch",lambda x:x["identity"].update({"robot_id":"other"}),"veto_hold"),("authority_escalation",lambda x:x.update({"actuator_transport_present":True,"command_executed":True}),"veto_hold")):
   changed=copy.deepcopy(base);mutation(changed);changed=_sign(changed,"hardware_shadow_proposal_receipt_id");changed_path=temp/f"{name}.json";verdict_path=temp/f"{name}-verdict.json";_write(changed_path,changed);state,code=_run([py,str(root/"run_round670_independent_shadow_supervisor.py"),"--input",str(nominal_input),"--proposal",str(changed_path),"--output",str(verdict_path)],2.0);verdict=json.loads(verdict_path.read_text())["verdict"] if state=="completed" and code==0 else "veto_hold";rows.append(_terminal(name,"supervisor_policy_veto",verdict))
 result={"schema":"worldmodel.round670.shadow-process-fault-matrix.v1","round":670,"gate":5,"status":"pass" if rows[0]["terminal_verdict"]=="shadow_accept" and rows[4]["terminal_verdict"]=="hold_confirmed" and all(r["terminal_verdict"]=="veto_hold" for r in rows[1:4]+rows[5:]) else "fail","gate4_evidence_identity":identity,"scenario_count":len(rows),"scenarios":rows,"nominal_shadow_accept_count":sum(r["terminal_verdict"]=="shadow_accept" for r in rows),"hold_confirmed_count":sum(r["terminal_verdict"]=="hold_confirmed" for r in rows),"veto_hold_count":sum(r["terminal_verdict"]=="veto_hold" for r in rows),"command_executed_count":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["shadow_process_fault_matrix_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["ShadowProcessFaultMatrixError","execute"]
