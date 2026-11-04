"""Materialize operator-style self-attested provenance for the analytical test."""
from __future__ import annotations
import hashlib,json,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round165_expanded_future_test_fixture import materialize as materialize_test
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round168_trial_provenance"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def artifact(path,payload):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(canonical(payload));return{"path":str(path.relative_to(path.parents[1])).replace("\\","/"),"sha256":sha(path)}
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();dataset=output/"dataset";inputs=materialize_test(dataset);source=output/"operator_inputs";evidence=source/"evidence";source.mkdir(parents=True,exist_ok=True)
 calibration=artifact(evidence/"calibration.json",{"certificate":"analytical-fixture-calibration","valid_from":"2026-01-01T00:00:00Z","valid_until":"2027-01-01T00:00:00Z"});clock=artifact(evidence/"clock.json",{"clock":"deterministic-fixture-clock","maximum_offset_s":0});attestation=artifact(evidence/"attestation.json",{"mode":"self_attested","claim":"fixture structure only; no physical independence"})
 rows=[json.loads(x)for x in inputs["future_test_artifact"].read_text().splitlines()];groups=sorted({r["causal_group_id"]for r in rows});trials=[];base=datetime(2026,2,1,tzinfo=timezone.utc)
 for i,group in enumerate(groups):
  trial=f"trial-{i:03d}";start=base+timedelta(minutes=3*i);end=start+timedelta(minutes=2);reset=artifact(evidence/f"{trial}-reset.json",{"trial_id":trial,"reset_event_id":f"reset-{i:03d}","state":"fixture-reset"});raw=artifact(evidence/f"{trial}-raw.json",{"trial_id":trial,"causal_group_id":group,"records":9,"source":"analytical"});environment=artifact(evidence/f"{trial}-environment.json",{"trial_id":trial,"environment_revision":f"fixture-{i:03d}"});trials.append({"causal_group_id":group,"trial_id":trial,"session_id":f"session-{i//6:02d}","reset_event_id":f"reset-{i:03d}","started_at":start.isoformat().replace("+00:00","Z"),"ended_at":end.isoformat().replace("+00:00","Z"),"reset_evidence":reset,"raw_log":raw,"environment_snapshot":environment})
 collection={"schema_version":"worldmodel-trial-provenance-input/1.0","dataset_manifest_sha256":sha(inputs["combined_evaluation_manifest"]),"test_artifact_sha256":sha(inputs["future_test_artifact"]),"source_kind":"analytical_fixture","facility_id":"fixture-lab","device_identity_sha256":hashlib.sha256(b"analytical-device").hexdigest(),"firmware_sha256":hashlib.sha256(b"analytical-firmware").hexdigest(),"protocol_sha256":hashlib.sha256(b"round168-protocol").hexdigest(),"operator_identity_sha256":hashlib.sha256(b"fixture-operator").hexdigest(),"calibration":{"valid_from":"2026-01-01T00:00:00Z","valid_until":"2027-01-01T00:00:00Z","artifact":calibration},"clock_sync_evidence":clock,"attestation":{"mode":"self_attested","artifact":attestation}};collection_path=source/"collection.json";collection_path.write_bytes(canonical(collection));trials_path=source/"trials.json";trials_path.write_bytes(canonical(trials));return{**inputs,"provenance_dataset_manifest":inputs["combined_evaluation_manifest"],"provenance_test_artifact":inputs["future_test_artifact"],"provenance_source_dir":source,"provenance_collection":collection_path,"provenance_trials":trials_path}
if __name__=="__main__":print(json.dumps({k:str(v)for k,v in materialize().items()},indent=2,sort_keys=True))
