#!/usr/bin/env python3
"""Gate-4 causal split isolation and non-vacuous continuity audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_dataset import create_transition_record  # noqa:E402
from src.body_conditioned_dataset_package import build_graph_dataset_package  # noqa:E402
from src.body_conditioned_split_audit import audit_graph_dataset_splits  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402
RECORDS=ROOT/"examples/round632_graph_dataset/arm_sequential_records.jsonl";MAPPING=ROOT/"packages/round-632-arm-company-mapping";PACKAGE=ROOT/"packages/round-632-arm-sequential-graph-dataset"
def refused(call:Callable[[],Any])->bool:
 try:call()
 except ContractValidationError:return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();rows=[json.loads(x) for x in RECORDS.read_text().splitlines()];audit=audit_graph_dataset_splits(PACKAGE)
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round632-split-") as raw:
  temp=Path(raw);controls={}
  def attack(name:str,index:int,change):
   candidates=copy.deepcopy(rows);candidate=candidates[index];candidate.pop("receipt");change(candidate);candidates[index]=create_transition_record(candidate);path=temp/(name+".jsonl");path.write_text("".join(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n" for x in candidates),encoding="utf-8");package=temp/(name+"-package");build_graph_dataset_package(path,MAPPING,package);controls[name+"_refused"]=refused(lambda:audit_graph_dataset_splits(package))
  attack("cross_role_causal_group",9,lambda x:x["identity"].update(causal_group_id=rows[0]["identity"]["causal_group_id"]))
  attack("cross_role_episode",9,lambda x:x["identity"].update(episode_id=rows[0]["identity"]["episode_id"]))
  attack("cross_role_session",9,lambda x:(x["identity"].update(session_id=rows[0]["identity"]["session_id"]),x["pre_scene"]["identity"].update(session_id=rows[0]["identity"]["session_id"]),x["post_scene"]["identity"].update(session_id=rows[0]["identity"]["session_id"])))
  attack("cross_role_state_receipt",9,lambda x:x["pre_scene"]["identity"].update(state_receipt=rows[0]["pre_scene"]["identity"]["state_receipt"]))
  attack("transition_index_gap",1,lambda x:x["identity"].update(transition_index=4))
  attack("receipt_handoff_break",1,lambda x:x["pre_scene"]["identity"].update(state_receipt=hashlib.sha256(b"different-state").hexdigest()))
  attack("timestamp_handoff_break",1,lambda x:(x["pre_scene"]["identity"].update(timestamp_ns=x["pre_scene"]["identity"]["timestamp_ns"]+1),x["post_scene"]["identity"].update(timestamp_ns=x["post_scene"]["identity"]["timestamp_ns"]+1)))
  attack("physical_state_handoff_break",1,lambda x:x["pre_scene"]["bodies"][-1]["position"].__setitem__(0,x["pre_scene"]["bodies"][-1]["position"][0]+0.02))
  attack("within_episode_session_change",1,lambda x:(x["identity"].update(session_id="other-session"),x["pre_scene"]["identity"].update(session_id="other-session"),x["post_scene"]["identity"].update(session_id="other-session")))
 checks={"twelve_records_audited":sum(audit["role_counts"].values())==12,"four_roles_have_three_transitions":audit["role_counts"]=={"train":3,"validation":3,"calibration":3,"test":3},"four_nonvacuous_episodes":audit["episodes"]==4,"eight_exact_state_handoffs":audit["continuity_handoffs"]==8,"four_isolation_key_families":audit["isolation_keys"]==["causal_group_id","episode_id","session_id","state_receipt"],"each_role_has_four_unique_state_receipts":all(x["state_receipt"]==4 for x in audit["role_key_counts"].values()),"split_isolation_explicit":audit["split_isolated"] is True,"continuity_explicit":audit["continuity_verified"] is True,"deterministic_audit_replay":audit==audit_graph_dataset_splits(PACKAGE),"all_cross_role_order_continuity_controls_refused":all(controls.values()),"zero_training_or_physical_authority":audit["training_executed"] is False and audit["physical_execution_authorized"] is False}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round632.causal-split-continuity-evidence.v1","status":"pass","seal_gate":4,"seal_gate_closed":True,"dataset_id":audit["dataset_id"],"audit_id":audit["audit_id"],"roles":audit["roles"],"role_counts":audit["role_counts"],"episodes":audit["episodes"],"continuity_handoffs":audit["continuity_handoffs"],"isolation_keys":audit["isolation_keys"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
 result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
 else:print(rendered,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
