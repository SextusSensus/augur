"""Materialize the complete analytical path to a denied authority certificate."""
from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round165_expanded_future_test_fixture import materialize as materialize_evaluation
from materialize_round169_trust_attestation_fixture import materialize as materialize_trust
from src.bounded_concentration import evaluate as evaluate_bounded
from src.metric_evaluation import create_submission
from src.sealed_evaluation import open_evaluation,reserve_evaluation
from src.trust_attestation import verify_attestation
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round170_authority_composition";PROTOCOL=ROOT/"configs"/"round167_bounded_concentration.json"
def predictions(rows):
 out=[]
 for r in rows:
  bias=(int(hashlib.sha256(r["causal_group_id"].encode()).hexdigest()[:8],16)%7)*.01;out.append({"record_id":r["record_id"],"post_robot_position_m":r["post_robot_position_m"],"post_object_position_m":[x+bias for x in r["post_object_position_m"]],"post_object_velocity_m_s":r["post_object_velocity_m_s"],"contact_probability":.9 if r["contact_occurred"]else.1,"normal_impulse_n_s":r["normal_impulse_n_s"]})
 return out
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();trust_inputs=materialize_trust(output/"trust_source");attestation=output/"attestation_package";verify_attestation(trust_inputs["provenance_package"],trust_inputs["trust_root"],trust_inputs["pinned_root_sha256"],trust_inputs["signer_policy"],trust_inputs["policy_signature"],trust_inputs["attestations"],trust_inputs["evaluation_time"],attestation);evaluation=materialize_evaluation(output/"evaluation_source");reservation=output/"reservation";reserve_evaluation(evaluation["record_derived_dataset_manifest"],evaluation["combined_evaluation_manifest"],evaluation["combined_evaluation_policy"],reservation);opening=output/"opening";open_evaluation(reservation,evaluation["future_test_artifact"],opening);rows=[json.loads(x)for x in(opening/"test_records.jsonl").read_text().splitlines()];candidate=output/"candidate.json";candidate.write_bytes(canonical({"candidate_id":"round170-bounded-reference-v0","checkpoint_sha256":hashlib.sha256(b"round170 candidate").hexdigest()}));predfile=output/"predictions.json";predfile.write_bytes(canonical(predictions(rows)));submission=output/"submission";create_submission(opening,candidate,predfile,submission);bounded=output/"bounded_evaluation";evaluate_bounded(opening,submission,PROTOCOL,bounded);return{"reservation":reservation,"opening":opening,"bounded_evaluation":bounded,"attestation":attestation}
if __name__=="__main__":print(json.dumps({k:str(v)for k,v in materialize().items()},indent=2,sort_keys=True))
