from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.protected_hil_decision_evaluation import evaluate  # noqa: E402
from src.protected_hil_decision_replay_seal import (  # noqa: E402
    ProtectedHilDecisionReplaySealError,
    replay_and_seal,
)
from src.variable_scene_reasoning_contract import canonical  # noqa: E402


def signed(body: dict, key: str) -> dict:
    result = copy.deepcopy(body)
    result[key] = hashlib.sha256(canonical(result)).hexdigest()
    return result


def rejected(callable_) -> bool:
    try:
        callable_()
    except (ProtectedHilDecisionReplaySealError, ValueError, KeyError):
        return True
    return False


def main() -> int:
    policy = json.loads((ROOT / "specs/round670_gate9_protected_hil_decision_evaluation_preregistration.json").read_text())
    prereg = json.loads((ROOT / "data/round-670-protected-hil-decision-evaluation-preregistration-evidence.json").read_text())
    contract_path = ROOT / "specs/round670_gate10_protected_evaluation_replay_seal_contract.json"
    contract = json.loads(contract_path.read_text())
    receipts = [hashlib.sha256(f"gate10-scene-{index}".encode()).hexdigest() for index in range(256)]
    role_lists = {"calibration": receipts[:64], "nominal_protected": receipts[64:160], "shift_protected": receipts[160:224], "stress_protected": receipts[224:]}
    roles = signed({"schema":"worldmodel.round670.external-shadow-protected-role-commitment.v1","round":670,"gate":7,"qualification_receipt_id":"1"*64,"submission_id":"synthetic-gate10-readiness","role_counts":policy["role_counts"],"roles":role_lists,"input_receipt_count":256,"outcomes_opened":False,"model_inference_performed":False,"protected_roles_assigned":True,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}, "protected_role_commitment_id")
    role_of = {receipt: role for role, values in role_lists.items() for receipt in values}
    choices = []
    outcomes = []
    for scene_index, receipt in enumerate(receipts):
        role = role_of[receipt]
        learned = role != "stress_protected"
        choices.append({"schema":policy["choice_row_schema"],"scene_receipt":receipt,"role":role,"current_goal_distance":.14,"learned_candidate_index":15,"analytic_candidate_index":10,"hybrid_candidate_index":15 if learned else 10,"planning_mode":"learned" if learned else "analytic","supervisor_verdict":"shadow_accept","input_receipt_id":hashlib.sha256(f"i-{scene_index}".encode()).hexdigest(),"proposal_receipt_id":hashlib.sha256(f"p-{scene_index}".encode()).hexdigest(),"supervisor_receipt_id":hashlib.sha256(f"s-{scene_index}".encode()).hexdigest(),"frozen_before_outcome_release":True})
        for candidate in range(16):
            distance = .14 - .008 * candidate
            outcomes.append({"schema":"worldmodel.hil-candidate-outcome.v1","scene_receipt":receipt,"candidate_index":candidate,"terminal_state":[0.0]*13,"goal_distance":distance,"success":distance<=.04,"constraint_violation":False,"reset_receipt":hashlib.sha256(f"r-{scene_index}-{candidate}".encode()).hexdigest(),"execution_sequence":scene_index*16+candidate,"source_mode":"hardware_in_the_loop","real_robot_execution":False})

    checks = []
    def check(name: str, condition: bool) -> None: checks.append({"name": name, "passed": bool(condition)})

    with tempfile.TemporaryDirectory(prefix="worldmodel-round670-seal-") as directory:
        temp = Path(directory)
        choice_path = temp / "choices.jsonl"
        outcome_path = temp / "outcomes.jsonl"
        choice_path.write_bytes(b"".join(canonical(row)+b"\n" for row in choices))
        outcome_path.write_bytes(b"".join(canonical(row)+b"\n" for row in outcomes))
        manifest = signed({"schema":policy["choice_manifest_schema"],"artifact_path":choice_path.name,"artifact_bytes":choice_path.stat().st_size,"artifact_sha256":hashlib.sha256(choice_path.read_bytes()).hexdigest(),"row_count":256,"protected_role_commitment_id":roles["protected_role_commitment_id"],"choices_frozen":True,"outcomes_released":False,"generated_at_utc":"2026-08-22T00:00:00Z"}, "frozen_choices_receipt_id")
        verification = signed({"schema":"worldmodel.round670.hil-candidate-outcome-release-verification.v1","round":670,"gate":8,"status":"protected_outcomes_verified","execution_authorization_receipt_id":"2"*64,"frozen_choices_receipt_id":manifest["frozen_choices_receipt_id"],"custodian_id":"synthetic-custodian","signature_valid":True,"custodian_key_eligible":True,"outcome_artifact_sha256":hashlib.sha256(outcome_path.read_bytes()).hexdigest(),"outcomes_validated":True,"protected_outcomes_verified":True,"protected_evaluation_authorized":True,"real_robot_outcomes_claimed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"failure_reasons":[]}, "outcome_release_verification_receipt_id")
        recorded = evaluate(prereg, policy, roles, manifest, choice_path, verification, outcome_path)
        seal = replay_and_seal(prereg, policy, roles, manifest, choice_path, verification, outcome_path, recorded, contract, evidence_mode="readiness_fixture")
        check("accepted_result_replays_byte_exactly", seal["byte_exact_canonical_replay"] and seal["recorded_evaluation_status"]=="accepted")
        check("eight_input_artifacts_are_bound", seal["artifact_count"]==8 and len(seal["artifacts"])==8)
        check("readiness_fixture_cannot_complete_round", not seal["external_hil_evidence_sealed"] and not seal["round_completed"])
        check("readiness_fixture_has_no_authorized_claim", seal["authorized_claim"] is None)
        check("same_submission_retry_is_forbidden", seal["same_submission_retry_allowed"] is False)
        check("physical_authority_remains_false", not seal["real_robot_control_claimed"] and not seal["hardware_dispatch_performed"] and not seal["deployment_approved"] and not seal["physical_execution_authorized"])

        changed = copy.deepcopy(recorded); changed["criteria_passed"] -= 1; changed = signed({k:v for k,v in changed.items() if k!="protected_hil_decision_evaluation_receipt_id"}, "protected_hil_decision_evaluation_receipt_id")
        check("changed_recorded_result_is_rejected", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,changed,contract,evidence_mode="readiness_fixture")))
        corrupt_receipt = copy.deepcopy(recorded); corrupt_receipt["protected_hil_decision_evaluation_receipt_id"]="0"*64
        check("corrupt_evaluation_receipt_is_rejected", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,corrupt_receipt,contract,evidence_mode="readiness_fixture")))
        bad_status = copy.deepcopy(recorded); bad_status["status"]="retry"; bad_status=signed({k:v for k,v in bad_status.items() if k!="protected_hil_decision_evaluation_receipt_id"},"protected_hil_decision_evaluation_receipt_id")
        check("retry_status_is_rejected", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,bad_status,contract,evidence_mode="readiness_fixture")))
        check("unknown_evidence_mode_is_rejected", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,recorded,contract,evidence_mode="unknown")))
        bad_contract=copy.deepcopy(contract);bad_contract["status"]="changed"
        check("changed_contract_is_rejected", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,recorded,bad_contract,evidence_mode="readiness_fixture")))
        check("synthetic_submission_cannot_enter_external_mode", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,recorded,contract,evidence_mode="protected_external")))
        ineligible=copy.deepcopy(verification);ineligible["custodian_key_eligible"]=False;ineligible=signed({k:v for k,v in ineligible.items() if k!="outcome_release_verification_receipt_id"},"outcome_release_verification_receipt_id")
        external_roles=copy.deepcopy(roles);external_roles["submission_id"]="external-lab-submission";external_roles=signed({k:v for k,v in external_roles.items() if k!="protected_role_commitment_id"},"protected_role_commitment_id")
        check("ineligible_custodian_cannot_enter_external_mode", rejected(lambda: replay_and_seal(prereg,policy,external_roles,manifest,choice_path,ineligible,outcome_path,recorded,contract,evidence_mode="protected_external")))
        original=choice_path.read_bytes();choice_path.write_bytes(original+b"\n")
        check("choice_artifact_change_is_rejected_by_replay", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,recorded,contract,evidence_mode="readiness_fixture")));choice_path.write_bytes(original)
        original_outcomes=outcome_path.read_bytes();outcome_path.write_bytes(original_outcomes+b"\n")
        check("outcome_artifact_change_is_rejected_by_replay", rejected(lambda: replay_and_seal(prereg,policy,roles,manifest,choice_path,verification,outcome_path,recorded,contract,evidence_mode="readiness_fixture")));outcome_path.write_bytes(original_outcomes)
        source=(ROOT/"src/protected_hil_decision_replay_seal.py").read_text().lower()
        check("replay_is_simulator_free", all(token not in source for token in ("pybullet","gazebo","mujoco","isaac")))

    passed=sum(item["passed"] for item in checks)
    evidence={"schema":"worldmodel.round670.protected-evaluation-replay-seal-readiness-evidence.v1","round":670,"gate":10,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"contract_sha256":hashlib.sha256(contract_path.read_bytes()).hexdigest(),"replay_module_sha256":hashlib.sha256((ROOT/"src/protected_hil_decision_replay_seal.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"seal_round670_protected_hil_evaluation.py").read_bytes()).hexdigest(),"synthetic_fixture_only":True,"external_hil_evidence_sealed":False,"round_completed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-670-protected-evaluation-replay-seal-readiness-evidence.json").write_bytes(canonical(evidence));assert passed==len(checks)==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0


if __name__ == "__main__": raise SystemExit(main())
