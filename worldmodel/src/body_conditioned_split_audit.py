"""Causal role isolation and episode continuity for graph transition packages."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from .body_conditioned_dataset_package import ROLES,_records,inspect_graph_dataset_package
from .contracts import ContractValidationError

STATE_ARRAYS=("body","body_type","body_mask","relation","relation_index","relation_type","relation_mask","joint","joint_index","joint_type","joint_mask","contact","contact_index","contact_mask")
def _bytes(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def _reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def audit_graph_dataset_splits(package:Path)->dict[str,Any]:
 summary=inspect_graph_dataset_package(package);rows=[row for _,row in _records(package.resolve()/"records.jsonl")];by_role={role:[x for x in rows if x.role==role] for role in ROLES};keys={role:{"causal_group_id":set(),"episode_id":set(),"session_id":set(),"state_receipt":set()} for role in ROLES}
 for role,items in by_role.items():
  for row in items:
   keys[role]["causal_group_id"].add(row.identity["causal_group_id"]);keys[role]["episode_id"].add(row.identity["episode_id"]);keys[role]["session_id"].add(row.identity["session_id"]);keys[role]["state_receipt"].update((row.pre.identity["state_receipt"],row.post.identity["state_receipt"]))
 for i,left in enumerate(ROLES):
  for right in ROLES[i+1:]:
   for key in keys[left]:_reject(bool(keys[left][key]&keys[right][key]),f"{key} crosses {left}/{right}")
 episodes={};handoffs=0
 for row in rows:episodes.setdefault((row.role,row.identity["episode_id"]),[]).append(row)
 for (role,episode),items in episodes.items():
  items.sort(key=lambda x:x.identity["transition_index"]);indices=[x.identity["transition_index"] for x in items];_reject(indices!=list(range(len(items))),f"episode {episode} indices differ")
  sessions={x.identity["session_id"] for x in items};epochs={x.identity["epoch"] for x in items};groups={x.identity["causal_group_id"] for x in items};_reject(len(sessions)!=1 or len(epochs)!=1 or len(groups)!=1,f"episode {episode} identity changes")
  for previous,current in zip(items,items[1:]):
   _reject(previous.post.identity["state_receipt"]!=current.pre.identity["state_receipt"],f"episode {episode} receipt continuity differs");_reject(previous.post.identity["timestamp_ns"]!=current.pre.identity["timestamp_ns"],f"episode {episode} time continuity differs")
   for name in STATE_ARRAYS:_reject(not np.array_equal(getattr(previous.post,name),getattr(current.pre,name)),f"episode {episode} {name} continuity differs")
   handoffs+=1
 scientific={"schema":"worldmodel.body-conditioned-split-audit.v1","dataset_id":summary["dataset_id"],"roles":list(ROLES),"role_counts":summary["role_counts"],"episodes":len(episodes),"continuity_handoffs":handoffs,"isolation_keys":["causal_group_id","episode_id","session_id","state_receipt"],"role_key_counts":{role:{key:len(value) for key,value in keys[role].items()} for role in ROLES},"split_isolated":True,"continuity_verified":True,"training_executed":False,"physical_execution_authorized":False}
 return {**scientific,"audit_id":hashlib.sha256(_bytes(scientific)).hexdigest()}
__all__=["audit_graph_dataset_splits"]
