from __future__ import annotations
import hashlib,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.protected_decision_oracle import execute
from src.variable_scene_reasoning_contract import canonical
EXPECTED="f663ca5d329ab8feeb1178c82a70f8e7677decefc6c37c439949d66b2e23dbe4"
def main():
    sealed=json.loads((ROOT/"data/round-669-protected-decision-oracle.json").read_text());artifact=ROOT/"data/round-669-protected-decision-outcomes.npz";checks=[]
    def check(name,value):checks.append({"name":name,"passed":bool(value)})
    with tempfile.TemporaryDirectory(prefix="round669-oracle-replay-") as directory:
        replay_artifact=Path(directory)/"round-669-protected-decision-outcomes.npz";replay_output=Path(directory)/"round-669-protected-decision-oracle.json"
        replay=execute(ROOT/"data/round-669-protected-decision-oracle-authorization-evidence.json",ROOT/"data/round-669-calibrated-planning-gate-evidence.json",ROOT/"data/round-669-protected-decision-inputs.npz",ROOT/"specs/round669_gate3_train_only_decision_dataset_policy.json",replay_artifact,replay_output)
        check("oracle_receipt_is_exact",sealed["protected_decision_oracle_receipt_id"]==EXPECTED)
        check("replay_result_is_exact",canonical(replay)==canonical(sealed))
        check("replay_json_is_exact",replay_output.read_bytes()==canonical(sealed))
        check("replay_artifact_is_byte_exact",replay_artifact.read_bytes()==artifact.read_bytes())
        check("replay_artifact_hash_is_exact",hashlib.sha256(replay_artifact.read_bytes()).hexdigest()==sealed["artifact"]["sha256"])
    check("all_outcomes_replayed",sealed["simulator_outcome_count"]==4096)
    check("scene_count_is_exact",sealed["scene_count"]==256)
    check("candidate_count_is_exact",sealed["candidate_count"]==16)
    check("role_counts_are_exact",list(sealed["role_counts"].values())==[96,96,64])
    check("input_replay_is_exact",sealed["maximum_input_replay_abs_error"]==0.0)
    check("all_roles_are_oracle_solvable",min(sealed["role_oracle_success_rate"].values())>0.9)
    check("all_candidates_respect_constraints",max(sealed["role_constraint_violation_rate"].values())==0.0)
    check("choices_were_frozen",sealed["choices_were_frozen_before_outcomes"] is True)
    check("all_decision_roles_opened",sealed["nominal_decision_outcomes_opened"] and sealed["latent_shift_decision_outcomes_opened"] and sealed["stress_outcomes_opened"])
    check("oracle_does_not_authorize_claim",sealed["learned_claim_authorized"] is False)
    check("no_physical_authority",not sealed["hardware_dispatch_performed"] and not sealed["deployment_approved"] and not sealed["physical_execution_authorized"])
    passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.protected-decision-oracle-evidence.v1","round":669,"gate":10,"stage":"oracle_replay","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"protected_decision_oracle_receipt_id":sealed["protected_decision_oracle_receipt_id"],"artifact_sha256":sealed["artifact"]["sha256"],"simulator_outcomes_replayed":4096,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-protected-decision-oracle-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
