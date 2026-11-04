"""Backend-neutral resumable training-worker protocol without model fitting."""
from __future__ import annotations
import hashlib,json,math,re,shutil
from pathlib import Path
from typing import Any,Mapping
from .contracts import ContractValidationError

ROOT=Path(__file__).resolve().parents[1];VERSION="worldmodel-training-worker/1.0";PHASES={"fit":1,"selection":2,"calibration":3}
def _bytes(v:Any)->bytes:return (json.dumps(v,separators=(",",":"),sort_keys=True)+"\n").encode()
def _sha_bytes(v:bytes)->str:return hashlib.sha256(v).hexdigest()
def _sha(p:Path)->str:return _sha_bytes(p.read_bytes())
def _load(p:Path,label:str)->Mapping[str,Any]:
    try:v=json.loads(p.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as e:raise ContractValidationError(f"{label} unreadable or invalid") from e
    if not isinstance(v,Mapping):raise ContractValidationError(f"{label} must be object")
    return v
def _safe_id(v:str,label:str)->None:
    if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}",v):raise ContractValidationError(f"{label} invalid")
def _inside(p:Path)->bool:return p==ROOT.resolve() or ROOT.resolve() in p.parents
def _atomic(path:Path,data:bytes)->None:
    temp=path.with_name(path.name+".tmp")
    if temp.exists():raise ContractValidationError("stale temporary state exists")
    temp.write_bytes(data);temp.replace(path)
def _job(package:Path)->tuple[Mapping[str,Any],str]:
    package=package.resolve();manifest=_load(package/"artifact_manifest.json","job manifest")
    if manifest.get("schema_version")!="worldmodel-training-job-manifest/1.0" or not isinstance(manifest.get("files"),Mapping):raise ContractValidationError("job manifest schema invalid")
    for name,digest in manifest["files"].items():
        if not isinstance(name,str) or Path(name).name!=name or not re.fullmatch(r"[0-9a-f]{64}",str(digest)) or not (package/name).is_file() or _sha(package/name)!=digest:raise ContractValidationError("job artifact hash mismatch")
    resolved=_load(package/"resolved_training_job.json","resolved job")
    status=resolved.get("status",{})
    if manifest.get("job_id")!=resolved.get("job_id") or status!={"evaluated":False,"execution_authorized":False,"hardware_approved":False,"planned":True,"simulation_eligible":False,"trained":False,"validated":True}:raise ContractValidationError("job is not a valid untrained compiled plan")
    return resolved,_sha(package/"artifact_manifest.json")
def _events(run:Path)->list[Mapping[str,Any]]:
    try:lines=(run/"events.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError as e:raise ContractValidationError("event ledger unreadable") from e
    out=[];prior="0"*64
    for index,line in enumerate(lines):
        try:event=json.loads(line)
        except json.JSONDecodeError as e:raise ContractValidationError("event ledger malformed") from e
        if not isinstance(event,Mapping) or event.get("sequence")!=index or event.get("prior_event_hash")!=prior:raise ContractValidationError("event sequence or prior hash invalid")
        unsigned={k:v for k,v in event.items() if k!="event_hash"};digest=_sha_bytes(_bytes(unsigned))
        if event.get("event_hash")!=digest:raise ContractValidationError("event hash invalid")
        prior=digest;out.append(event)
    return out
def _manifest(run:Path,state:Mapping[str,Any],events:list[Mapping[str,Any]])->None:
    checkpoints={p.name:_sha(p) for p in sorted((run/"checkpoints").glob("*.bin"))}
    value={"schema_version":"worldmodel-training-run-manifest/1.0","run_id":state["run_id"],"state_sha256":_sha(run/"run.json"),"events_sha256":_sha(run/"events.jsonl"),"last_event_hash":events[-1]["event_hash"],"checkpoints":checkpoints}
    _atomic(run/"run_manifest.json",_bytes(value))
def _commit(run:Path,state:dict[str,Any],kind:str,tick:int,worker:str,payload:Mapping[str,Any])->dict[str,Any]:
    events=_events(run);event={"sequence":len(events),"kind":kind,"tick":tick,"worker_id":worker,"prior_event_hash":events[-1]["event_hash"] if events else "0"*64,"payload":dict(payload),"state_after":state}
    event["event_hash"]=_sha_bytes(_bytes(event));ledger=(run/"events.jsonl").read_bytes()+_bytes(event)
    _atomic(run/"events.jsonl",ledger);_atomic(run/"run.json",_bytes(state));events.append(event);_manifest(run,state,events);return state
def initialize_training_run(job_package:Path,run_directory:Path)->dict[str,Any]:
    resolved,manifest_hash=_job(job_package);run=run_directory.resolve()
    if not _inside(run):raise ContractValidationError("run directory escapes workspace")
    if run.exists():raise ContractValidationError("run directory already exists")
    run_id=hashlib.sha256(f"{VERSION}:{resolved['job_id']}".encode()).hexdigest()[:16];run.mkdir(parents=True);(run/"checkpoints").mkdir();(run/"events.jsonl").write_bytes(b"")
    state={"schema_version":VERSION,"run_id":run_id,"job_id":resolved["job_id"],"job_manifest_sha256":manifest_hash,"status":"queued","owner_worker_id":"","lease_expires_tick":0,"last_tick":0,"last_phase":"","last_step":-1,"checkpoint_count":0,"backend_activity_observed":False,"final_test_access_claimed":False,"final_test_envelope_id":"","final_test_access_tick":0,"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
    (run/"run.json").write_bytes(_bytes(state));return _commit(run,state,"initialized",0,"",{"job_id":resolved["job_id"],"job_manifest_sha256":manifest_hash})
def inspect_training_run(run_directory:Path)->dict[str,Any]:
    run=run_directory.resolve();state=dict(_load(run/"run.json","run state"));events=_events(run)
    if not events or events[-1].get("state_after")!=state:raise ContractValidationError("event projection differs from run state")
    manifest=_load(run/"run_manifest.json","run manifest")
    expected={p.name:_sha(p) for p in sorted((run/"checkpoints").glob("*.bin"))}
    if manifest.get("run_id")!=state.get("run_id") or manifest.get("state_sha256")!=_sha(run/"run.json") or manifest.get("events_sha256")!=_sha(run/"events.jsonl") or manifest.get("last_event_hash")!=events[-1]["event_hash"] or manifest.get("checkpoints")!=expected:raise ContractValidationError("run manifest or checkpoint bytes differ")
    if any(state[x] for x in ("trained","evaluated","simulation_eligible","hardware_approved","execution_authorized")):raise ContractValidationError("worker protocol granted unsupported authority")
    return {"state":state,"event_count":len(events),"last_event_hash":events[-1]["event_hash"],"checkpoint_hashes":expected}
def _state(run_directory:Path)->tuple[Path,dict[str,Any]]:
    run=run_directory.resolve();return run,dict(inspect_training_run(run)["state"])
def claim_training_run(run_directory:Path,worker_id:str,current_tick:int,lease_ticks:int)->dict[str,Any]:
    _safe_id(worker_id,"worker ID");run,s=_state(run_directory)
    if not isinstance(current_tick,int) or current_tick<=s["last_tick"] or not isinstance(lease_ticks,int) or lease_ticks<=0 or lease_ticks>1_000_000:raise ContractValidationError("claim tick or lease invalid")
    takeover=s["status"]=="running" and current_tick>s["lease_expires_tick"]
    if s["status"] not in {"queued","paused"} and not takeover:raise ContractValidationError("run is actively owned")
    previous=s["owner_worker_id"];s.update(status="running",owner_worker_id=worker_id,lease_expires_tick=current_tick+lease_ticks,last_tick=current_tick)
    return _commit(run,s,"lease-takeover" if takeover else "claimed",current_tick,worker_id,{"previous_worker_id":previous,"lease_ticks":lease_ticks})
def heartbeat_training_run(run_directory:Path,worker_id:str,current_tick:int,lease_ticks:int)->dict[str,Any]:
    run,s=_state(run_directory)
    if s["status"]!="running" or s["owner_worker_id"]!=worker_id or current_tick<=s["last_tick"] or current_tick>s["lease_expires_tick"] or lease_ticks<=0 or lease_ticks>1_000_000:raise ContractValidationError("heartbeat ownership, tick, or lease invalid")
    s["last_tick"]=current_tick;s["lease_expires_tick"]=current_tick+lease_ticks;return _commit(run,s,"heartbeat",current_tick,worker_id,{"lease_ticks":lease_ticks})
def checkpoint_training_run(run_directory:Path,worker_id:str,current_tick:int,phase:str,step:int,source:Path,expected_sha256:str,metrics:Mapping[str,float])->dict[str,Any]:
    run,s=_state(run_directory)
    if s.get("final_test_access_claimed"):raise ContractValidationError("checkpoint forbidden after final-test access")
    if s["status"]!="running" or s["owner_worker_id"]!=worker_id or current_tick<=s["last_tick"] or current_tick>s["lease_expires_tick"]:raise ContractValidationError("checkpoint ownership or tick invalid")
    if phase not in PHASES or (s["last_phase"] and PHASES[phase]<PHASES[s["last_phase"]]) or not isinstance(step,int) or step<=s["last_step"]:raise ContractValidationError("checkpoint phase or step invalid")
    if not isinstance(metrics,Mapping) or not metrics or not all(isinstance(k,str) and k and isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for k,v in metrics.items()):raise ContractValidationError("checkpoint metrics invalid")
    source=source.resolve()
    if not source.is_file() or not re.fullmatch(r"[0-9a-f]{64}",expected_sha256) or _sha(source)!=expected_sha256:raise ContractValidationError("checkpoint source hash mismatch")
    sequence=s["checkpoint_count"]+1;target=run/"checkpoints"/f"{sequence:06d}-{phase}-{step}-{expected_sha256[:12]}.bin";temp=target.with_suffix(".tmp")
    shutil.copyfile(source,temp)
    if _sha(temp)!=expected_sha256:temp.unlink();raise ContractValidationError("checkpoint copy verification failed")
    temp.replace(target);s.update(last_tick=current_tick,last_phase=phase,last_step=step,checkpoint_count=sequence,backend_activity_observed=True)
    return _commit(run,s,"checkpoint",current_tick,worker_id,{"phase":phase,"step":step,"checkpoint_file":target.name,"checkpoint_sha256":expected_sha256,"metrics":dict(metrics)})
def pause_training_run(run_directory:Path,worker_id:str,current_tick:int)->dict[str,Any]:
    run,s=_state(run_directory)
    if s["status"]!="running" or s["owner_worker_id"]!=worker_id or current_tick<=s["last_tick"] or current_tick>s["lease_expires_tick"]:raise ContractValidationError("pause ownership or tick invalid")
    s.update(status="paused",owner_worker_id="",lease_expires_tick=0,last_tick=current_tick);return _commit(run,s,"paused",current_tick,worker_id,{})

def claim_final_test_access(run_directory:Path,worker_id:str,current_tick:int,envelope_id:str)->dict[str,Any]:
    """Irreversibly bind one final-test envelope to a calibrated run; grants no evaluation authority."""
    run,s=_state(run_directory);_safe_id(worker_id,"worker ID")
    if not isinstance(envelope_id,str) or not re.fullmatch(r"[0-9a-f]{16}",envelope_id):raise ContractValidationError("final-test envelope ID invalid")
    if s["status"]!="running" or s["owner_worker_id"]!=worker_id or current_tick<=s["last_tick"] or current_tick>s["lease_expires_tick"]:raise ContractValidationError("final-test ownership, tick, or lease invalid")
    if s.get("final_test_access_claimed"):raise ContractValidationError("final-test access already claimed")
    if s.get("last_phase")!="calibration" or s.get("checkpoint_count",0)<3:raise ContractValidationError("final-test access requires calibration checkpoint")
    s.update(last_tick=current_tick,final_test_access_claimed=True,final_test_envelope_id=envelope_id,final_test_access_tick=current_tick)
    return _commit(run,s,"final-test-access-claimed",current_tick,worker_id,{"envelope_id":envelope_id})

__all__=["initialize_training_run","inspect_training_run","claim_training_run","heartbeat_training_run","checkpoint_training_run","pause_training_run","claim_final_test_access"]
