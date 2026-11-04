#!/usr/bin/env python3
"""Materialize four isolated three-transition episodes for Round 632 Gate 4."""
from __future__ import annotations
import copy,hashlib,json,runpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_dataset import create_transition_record  # noqa:E402
from src.body_conditioned_physics_core import tensorize_scene  # noqa:E402
M=json.loads((ROOT/"packages/round-632-arm-company-mapping/compiled_mapping.json").read_text());fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"]
def state(role:str,state_index:int,action_index:int):
 v=fixture("arm",True);role_index=("train","validation","calibration","test").index(role);i=v["identity"];i.update(protocol_identity=M["protocol_identity"],capability_manifest_sha256=M["capability_manifest_sha256"],frame_id=M["frame_id"],session_id=f"round632-seq-{role}",epoch=0,timestamp_ns=2_000_000_000+role_index*1_000_000_000+state_index*20_000_000,state_receipt=hashlib.sha256(f"round632-seq-{role}-state-{state_index}".encode()).hexdigest());v["bodies"][-1]["position"][0]+=role_index*0.1+state_index*0.005;v["action"]["mask"]=M["action_mask"];v["action"]["values"]=[0.0]*32;v["action"]["values"][0]=0.1+action_index*0.02;v["action"]["values"][1]=-0.05;v["action"]["values"][2]=0.03;v["goal"]["mask"]=M["goal_mask"];v["goal"]["target"]=[0.4,0.1,0.3]+[0.0]*13;v["goal"]["tolerance"]=[0.01,0.01,0.01]+[0.0]*13;return v
def rows():
 out=[]
 for role in ("train","validation","calibration","test"):
  for step in range(3):
   pre=state(role,step,step);post=state(role,step+1,step);analytic=tensorize_scene(pre).body[:,:13].tolist();n=len(pre["bodies"]);c=len(pre["contacts"]);events={"contact_mode":[0]*c+[-1]*(32-c),"body_contact":[0]*n+[-1]*(16-n),"constraint_violation":[[0]*4 for _ in range(n)]+[[-1]*4 for _ in range(16-n)],"feasibility":[1]};identity={"causal_group_id":f"round632-seq-cause-{role}","episode_id":f"round632-seq-episode-{role}","transition_index":step,"protocol_identity":M["protocol_identity"],"embodiment_id":"arm","capability_manifest_sha256":M["capability_manifest_sha256"],"session_id":pre["identity"]["session_id"],"epoch":0,"frame_id":M["frame_id"],"units":pre["identity"]["units"]};out.append(create_transition_record({"schema":"worldmodel.body-conditioned-transition-record.v1","role":role,"identity":identity,"pre_scene":pre,"analytic_provider":{"id":"round632-example-analytic","version":"1.0.0","sha256":hashlib.sha256(b"round632-example-analytic-1.0.0").hexdigest()},"analytic_next_body":analytic,"post_scene":post,"event_targets":events}))
 return out
def main():
 target=ROOT/"examples/round632_graph_dataset/arm_sequential_records.jsonl";target.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in rows()),encoding="utf-8");print(target)
if __name__=="__main__":main()
