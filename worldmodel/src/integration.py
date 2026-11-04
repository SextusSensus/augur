"""External reasoning-service client and tamper-evident trace verifier."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from copy import deepcopy
from typing import Any, Mapping, Sequence

from .contracts import ContractValidationError

REASONING_PROTOCOL="worldmodel-reasoning-jsonl/1.0"


class ReasoningServiceClient:
    def __init__(self,script:Path)->None:
        self.script=script.resolve();self.process:subprocess.Popen[str]|None=None
        if not self.script.is_file():raise ContractValidationError("reasoning service script does not exist")

    def start(self,package:Path,*,latency_budget_ms:float=20.)->dict[str,Any]:
        if self.process is not None:raise ContractValidationError("reasoning service already started")
        self.process=subprocess.Popen([sys.executable,str(self.script)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        try:return self.request({"op":"init","protocol":REASONING_PROTOCOL,"package_directory":str(package.resolve()),"latency_budget_ms":latency_budget_ms})
        except Exception:self.close(force=True);raise

    def request(self,payload:Mapping[str,Any])->dict[str,Any]:
        if self.process is None or self.process.stdin is None or self.process.stdout is None:raise ContractValidationError("reasoning service unavailable")
        self.process.stdin.write(json.dumps(dict(payload))+"\n");self.process.stdin.flush();line=self.process.stdout.readline()
        if not line:
            stderr=self.process.stderr.read() if self.process.stderr else ""
            raise ContractValidationError(f"reasoning service terminated: {stderr}")
        response=json.loads(line)
        if response.get("ok") is not True:raise ContractValidationError(f"reasoning service error: {response.get('error')}")
        return response

    def close(self,*,force:bool=False)->None:
        if self.process is None:return
        try:
            if not force:self.request({"op":"shutdown"})
        finally:
            if force and self.process.poll() is None:self.process.terminate()
            self.process.wait(timeout=5);self.process=None


def verify_reasoning_trace(events:Sequence[Mapping[str,Any]],chain_head:str)->bool:
    previous="0"*64
    for index,item in enumerate(events):
        event=dict(item);digest=event.pop("event_hash",None)
        if event.get("sequence")!=index or event.get("previous_hash")!=previous:return False
        calculated=hashlib.sha256(json.dumps(event,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        if digest!=calculated:return False
        previous=calculated
    return previous==chain_head


class RevisionedSharedState:
    """Optimistic, auditable shared-state updates with explicit ownership."""
    _FIELDS=frozenset({"belief_revision","work_dependencies","work_progress","resource_owners","actor_availability","safety_state","handoffs","uncertainty"})

    def __init__(self,state:Mapping[str,Any],authorized_actor_ids:Sequence[str])->None:
        if set(state)!=self._FIELDS:raise ContractValidationError("shared state fields differ from protocol")
        if not authorized_actor_ids or any(not isinstance(actor,str) or not actor for actor in authorized_actor_ids) or len(set(authorized_actor_ids))!=len(authorized_actor_ids):raise ContractValidationError("authorized actors must be unique and non-empty")
        self.state=deepcopy(dict(state));self.authorized=frozenset(authorized_actor_ids);self.revision=0;self.events:list[dict[str,Any]]=[];self.chain_head="0"*64;self._event_ids:set[str]=set()

    def apply(self,*,event_id:str,actor_id:str,base_revision:int,event_kind:str,changes:Mapping[str,Any])->dict[str,Any]:
        if actor_id not in self.authorized:raise ContractValidationError("shared-state actor is unauthorized")
        if base_revision!=self.revision:raise ContractValidationError("shared-state revision is stale or conflicting")
        if not event_id or event_id in self._event_ids:raise ContractValidationError("shared-state event identifier is invalid or duplicated")
        if event_kind not in {"observation","progress","assignment","availability","safety","handoff"}:raise ContractValidationError("shared-state event kind is unsupported")
        if not isinstance(changes,Mapping) or not changes or not set(changes)<=self._FIELDS:raise ContractValidationError("shared-state changes are invalid")
        if "resource_owners" in changes and event_kind!="handoff":
            current=self.state["resource_owners"]
            if any(resource in current and current[resource]!=owner for resource,owner in changes["resource_owners"].items()):raise ContractValidationError("resource ownership can change only through handoff")
        updated=deepcopy(self.state)
        for field,value in changes.items():
            if isinstance(updated[field],dict) and isinstance(value,Mapping):updated[field].update(deepcopy(dict(value)))
            elif isinstance(updated[field],list) and isinstance(value,list):updated[field].extend(deepcopy(value))
            else:updated[field]=deepcopy(value)
        event={"sequence":len(self.events),"event_id":event_id,"actor_id":actor_id,"base_revision":base_revision,"result_revision":base_revision+1,"event_kind":event_kind,"changes":deepcopy(dict(changes)),"previous_hash":self.chain_head}
        digest=hashlib.sha256(json.dumps(event,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest();event["event_hash"]=digest
        self.state=updated;self.revision+=1;self.chain_head=digest;self.events.append(event);self._event_ids.add(event_id)
        return {"revision":self.revision,"state":deepcopy(self.state),"event_hash":digest}

    def verify(self)->bool:
        previous="0"*64
        for index,item in enumerate(self.events):
            event=deepcopy(item);digest=event.pop("event_hash",None)
            if event.get("sequence")!=index or event.get("base_revision")!=index or event.get("result_revision")!=index+1 or event.get("previous_hash")!=previous:return False
            calculated=hashlib.sha256(json.dumps(event,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()
            if calculated!=digest:return False
            previous=calculated
        return previous==self.chain_head and self.revision==len(self.events)


__all__=["REASONING_PROTOCOL","ReasoningServiceClient","RevisionedSharedState","verify_reasoning_trace"]
