"""Round 578 lease, checkpoint, recovery, and tamper-refusal harness."""
from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.contracts import ContractValidationError
from src.training_worker_protocol import ROOT,claim_training_run,checkpoint_training_run,heartbeat_training_run,initialize_training_run,inspect_training_run,pause_training_run

JOB=ROOT/"packages"/"round-577-learned-plan"
def rejected(call)->bool:
    try:call()
    except (ContractValidationError,json.JSONDecodeError):return True
    return False
def exercise(base:Path)->dict:
    run=base/"run";source=base/"backend-state.bin";source.write_bytes(b"backend checkpoint fixture; no trained weights\n");digest=hashlib.sha256(source.read_bytes()).hexdigest()
    initialize_training_run(JOB,run);claim_training_run(run,"worker-a",1,10);heartbeat_training_run(run,"worker-a",3,10)
    checkpoint_training_run(run,"worker-a",4,"fit",100,source,digest,{"fixture_loss":1.0});pause_training_run(run,"worker-a",5)
    claim_training_run(run,"worker-b",6,5);checkpoint_training_run(run,"worker-b",7,"selection",200,source,digest,{"fixture_score":0.5})
    early=rejected(lambda:claim_training_run(run,"worker-c",8,5));claim_training_run(run,"worker-c",12,5)
    checkpoint_training_run(run,"worker-c",13,"calibration",300,source,digest,{"fixture_radius":0.25});report=inspect_training_run(run)
    return {"run":run,"report":report,"early_takeover_rejected":early,"digest":digest}
def main()->int:
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round578-a-") as ar,tempfile.TemporaryDirectory(dir=ROOT,prefix="round578-b-") as br:
        a,b=exercise(Path(ar)),exercise(Path(br));deterministic=a["report"]["state"]["run_id"]==b["report"]["state"]["run_id"] and a["report"]["last_event_hash"]==b["report"]["last_event_hash"] and a["report"]["checkpoint_hashes"]==b["report"]["checkpoint_hashes"]
        run=a["run"];source=Path(ar)/"backend-state.bin";digest=a["digest"]
        controls={
          "invalid_worker":rejected(lambda:heartbeat_training_run(run,"bad worker",14,2)),
          "non_owner":rejected(lambda:heartbeat_training_run(run,"worker-b",14,2)),
          "nonmonotonic_tick":rejected(lambda:heartbeat_training_run(run,"worker-c",13,2)),
          "nonmonotonic_step":rejected(lambda:checkpoint_training_run(run,"worker-c",14,"calibration",300,source,digest,{"x":1.0})),
          "invalid_phase":rejected(lambda:checkpoint_training_run(run,"worker-c",14,"deploy",400,source,digest,{"x":1.0})),
          "nan_metric":rejected(lambda:checkpoint_training_run(run,"worker-c",14,"calibration",400,source,digest,{"x":float("nan")})),
          "wrong_checkpoint_hash":rejected(lambda:checkpoint_training_run(run,"worker-c",14,"calibration",400,source,"0"*64,{"x":1.0})),
          "existing_run":rejected(lambda:initialize_training_run(JOB,run)),
        }
        event_copy=Path(ar)/"event-tamper";shutil.copytree(run,event_copy);events=(event_copy/"events.jsonl").read_text();(event_copy/"events.jsonl").write_text(events.replace("fixture_radius", "fixture_tamper",1));controls["event_tamper"]=rejected(lambda:inspect_training_run(event_copy))
        checkpoint_copy=Path(ar)/"checkpoint-tamper";shutil.copytree(run,checkpoint_copy);next((checkpoint_copy/"checkpoints").glob("*.bin")).write_bytes(b"tampered");controls["checkpoint_tamper"]=rejected(lambda:inspect_training_run(checkpoint_copy))
        with tempfile.TemporaryDirectory() as outside:controls["path_escape"]=rejected(lambda:initialize_training_run(JOB,Path(outside)/"run"))
        state=a["report"]["state"];authority=not any(state[x] for x in ("trained","evaluated","simulation_eligible","hardware_approved","execution_authorized"))
        passed=deterministic and a["early_takeover_rejected"] and a["report"]["event_count"]==9 and state["checkpoint_count"]==3 and state["owner_worker_id"]=="worker-c" and state["backend_activity_observed"] and authority and all(controls.values())
        print(json.dumps({"passed":passed,"run_id":state["run_id"],"events":a["report"]["event_count"],"checkpoints":state["checkpoint_count"],"deterministic":deterministic,"early_takeover_rejected":a["early_takeover_rejected"],"controls":controls,"training_calls":0,"authority_false":authority},sort_keys=True));return 0 if passed else 1
if __name__=="__main__":raise SystemExit(main())
