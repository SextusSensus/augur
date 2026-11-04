#!/usr/bin/env python3
"""Materialize the deterministic Round 632 arm JSONL example."""
from __future__ import annotations
import copy,hashlib,json,runpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_dataset import create_transition_record  # noqa:E402
from src.body_conditioned_physics_core import tensorize_scene  # noqa:E402
MAPPING=json.loads((ROOT/"packages/round-632-arm-company-mapping/compiled_mapping.json").read_text())
fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"]
def scene(index:int,post:bool):
 value=fixture("arm",True);identity=value["identity"];identity.update(protocol_identity=MAPPING["protocol_identity"],capability_manifest_sha256=MAPPING["capability_manifest_sha256"],frame_id=MAPPING["frame_id"],session_id=f"round632-session-{index:02d}",epoch=0,timestamp_ns=1_000_000_000+index*100_000_000+(20_000_000 if post else 0),state_receipt=hashlib.sha256(f"round632-state-{index}-{'post' if post else 'pre'}".encode()).hexdigest());value["bodies"][-1]["position"][0]+=index*0.01+(0.005 if post else 0.0)
 value["action"]["mask"]=MAPPING["action_mask"];value["action"]["values"]=[0.0]*32;value["action"]["values"][0]=0.1+index*0.01;value["action"]["values"][1]=-0.05;value["action"]["values"][2]=0.03
 value["goal"]["mask"]=MAPPING["goal_mask"];value["goal"]["target"]=[0.0]*16;value["goal"]["tolerance"]=[0.0]*16
 for j,target in enumerate((0.4,0.1,0.3)):value["goal"]["target"][j]=target;value["goal"]["tolerance"][j]=0.01
 return value
def rows():
 result=[];roles=("train","train","validation","validation","calibration","calibration","test","test")
 for index,role in enumerate(roles):
  pre=scene(index,False);post=scene(index,True);analytic=tensorize_scene(pre).body[:,:13].tolist();count=len(pre["bodies"]);contacts=len(pre["contacts"]);events={"contact_mode":[0]*contacts+[-1]*(32-contacts),"body_contact":[0]*count+[-1]*(16-count),"constraint_violation":[[0]*4 for _ in range(count)]+[[-1]*4 for _ in range(16-count)],"feasibility":[1]};identity={"causal_group_id":f"round632-cause-{index:02d}","episode_id":f"round632-episode-{index:02d}","transition_index":0,"protocol_identity":MAPPING["protocol_identity"],"embodiment_id":"arm","capability_manifest_sha256":MAPPING["capability_manifest_sha256"],"session_id":pre["identity"]["session_id"],"epoch":0,"frame_id":MAPPING["frame_id"],"units":pre["identity"]["units"]};raw={"schema":"worldmodel.body-conditioned-transition-record.v1","role":role,"identity":identity,"pre_scene":pre,"analytic_provider":{"id":"round632-example-analytic","version":"1.0.0","sha256":hashlib.sha256(b"round632-example-analytic-1.0.0").hexdigest()},"analytic_next_body":analytic,"post_scene":post,"event_targets":events};result.append(create_transition_record(raw))
 return result
def main():
 target=ROOT/"examples/round632_graph_dataset/arm_records.jsonl";target.parent.mkdir(parents=True,exist_ok=True);target.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in rows()),encoding="utf-8");print(target)
if __name__=="__main__":main()
