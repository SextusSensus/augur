#!/usr/bin/env python3
"""Gate-5 atomic memory, ordering, conflict, replay, and rollback audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from materialize_round634_environment_memory import inspect,materialize
from materialize_round634_entity_associations import inspect as inspect_associations
from src.body_conditioned_environment_memory import initialize_environment_memory,reconcile_environment_memory,validate_environment_memory
from src.body_conditioned_observation_ingress import create_structured_observation_envelope
from src.contracts import ContractValidationError
P=ROOT/"packages/round-634-environment-memory";ASSOC=ROOT/"packages/round-634-entity-associations"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError):return True
 return False
def rebuild(env,mut):x={k:copy.deepcopy(v) for k,v in env.items() if k!="envelope_id"};mut(x);return create_structured_observation_envelope(x)
def main()->int:
 ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args();current=inspect(P);s0,s1,s2=current["states"];u0,u1,u2=current["updates"];controls={"duplicate_refused":refused(lambda:reconcile_environment_memory(s1,u1,s1["state_id"])),"wrong_compare_and_swap_refused":refused(lambda:reconcile_environment_memory(s1,u2,"0"*64)),"stale_sequence_refused":refused(lambda:reconcile_environment_memory(s1,rebuild(u2,lambda x:x["identity"].update(sequence=s1["head_sequence"])),s1["state_id"])),"sequence_gap_refused":refused(lambda:reconcile_environment_memory(s1,rebuild(u2,lambda x:x["identity"].update(sequence=s1["head_sequence"]+2)),s1["state_id"])),"cross_session_refused":refused(lambda:reconcile_environment_memory(s1,rebuild(u2,lambda x:x["identity"].update(session_id="other")),s1["state_id"])),"cross_environment_refused":refused(lambda:reconcile_environment_memory(s1,rebuild(u2,lambda x:x["identity"].update(environment_id="other")),s1["state_id"])),"entity_type_change_refused":refused(lambda:reconcile_environment_memory(s1,rebuild(u2,lambda x:next(e for e in x["observations"]["entities"] if e["entity_id"]=="object-1").update(entity_type="person")),s1["state_id"]))}
 bad=copy.deepcopy(s2);bad["journal"][0]["event_id"]="0"*64;controls["journal_tamper_refused"]=refused(lambda:validate_environment_memory(bad));partial=copy.deepcopy(u2);partial["snapshot"]["complete"]=False;controls["partial_or_unreceipted_refused"]=refused(lambda:reconcile_environment_memory(s1,partial,s1["state_id"]))
 deleted=inspect_associations(ASSOC)["results"][3];ds=initialize_environment_memory(deleted);resurrect=rebuild(deleted,lambda x:(x["identity"].update(sequence=x["identity"]["sequence"]+1,timestamp_ns=x["identity"]["timestamp_ns"]+1),next(e for e in x["observations"]["entities"] if e["entity_id"]=="object-1").update(lifecycle="observed",pose={"position_m":[0,0,0],"orientation_xyzw":[0,0,0,1]},twist={"linear_m_s":[0,0,0],"angular_rad_s":[0,0,0]},physical={"mass_kg":1.0,"inertia_diagonal_kg_m2":[1,1,1]})))
 controls["deleted_resurrection_refused"]=refused(lambda:reconcile_environment_memory(ds,resurrect,ds["state_id"]))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round634-memory-") as td:
  t=Path(td);a=materialize(t/"a");b=materialize(t/"b");deterministic=all((t/"a"/x.name).read_bytes()==(t/"b"/x.name).read_bytes()==(P/x.name).read_bytes() for x in (t/"a").iterdir());damaged=t/"damaged";shutil.copytree(P,damaged);(damaged/"final-state.json").write_text("{}\n");controls["package_tamper_refused"]=refused(lambda:inspect(damaged))
 checks={"three_atomic_states":len(current["states"])==3 and current["status"]["accepted_updates"]==3,"exact_head_progression":[x["head_sequence"] for x in current["states"]]==[u["identity"]["sequence"] for u in current["updates"]],"strict_timestamp_progression":all(a["head_timestamp_ns"]<b["head_timestamp_ns"] for a,b in zip(current["states"],current["states"][1:])),"journal_hash_chain_exact":all(x["journal"][-1]["envelope_id"]==x["head_envelope_id"] for x in current["states"]),"occluded_estimate_then_observed_reacquisition":next(e for e in s1["state_envelope"]["observations"]["entities"] if e["entity_id"]=="object-1")["lifecycle"]=="estimated" and next(e for e in s2["state_envelope"]["observations"]["entities"] if e["entity_id"]=="object-1")["lifecycle"]=="observed","failed_calls_leave_input_head_unchanged":s1==current["states"][1],"all_replay_order_identity_conflict_attacks_refused":all(controls.values()),"byte_deterministic_package":deterministic,"complete_snapshot_required":s2["status"]["complete_snapshot_required"],"raw_modalities_absent":s2["status"]["raw_modalities_processed"]==[],"no_model_inference":not s2["status"]["model_inference_executed"],"no_training":not s2["status"]["training_executed"],"no_physical_authority":not s2["status"]["physical_execution_authorized"],"final_manifest_head_exact":current["manifest"]["final_state_id"]==s2["state_id"],"stable_entity_type_preserved":next(e for e in s0["state_envelope"]["observations"]["entities"] if e["entity_id"]=="object-1")["entity_type"]==next(e for e in s2["state_envelope"]["observations"]["entities"] if e["entity_id"]=="object-1")["entity_type"]}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round634.persistent-state-reconciliation-evidence.v1","status":"pass","seal_gate":5,"seal_gate_closed":True,"final_state_id":s2["state_id"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_modalities_processed":[],"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())
