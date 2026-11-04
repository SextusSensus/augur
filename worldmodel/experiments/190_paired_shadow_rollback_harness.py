"""Round 190 adversarial paired-shadow and rollback Gauntlet."""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.recalibration_promotion import promote, propose, validate_proposal
from src.sealed_evaluation import canonical
from src.sequential_shift_governance import apply_delayed_audit, initialize
from src.shadow_evaluation import REGIMES, activate, evaluate_shadow, qualify_rollback


def sha_text(value):
    return hashlib.sha256(value.encode()).hexdigest()


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def lifecycle():
    active = initialize("a" * 16, "b" * 16)
    suspended = apply_delayed_audit(active, "c" * 16, "abstain_calibration_shift", 0.6)
    proposer = {"entity_id": "team-fit", "role": "recalibration_proposer"}
    validator = {"entity_id": "team-audit", "role": "independent_recalibration_validator"}
    promoter = {"entity_id": "team-release", "role": "calibration_promoter"}
    proposal = propose(suspended, "d" * 16, sha_text("fit"), sha_text("validation"), proposer)
    metrics = {
        "candidate_calibrator_id": "d" * 16,
        "validation_dataset_sha256": sha_text("validation"),
        "maximum_ece": 0.012,
        "joint_label_retention": 1,
        "maximum_bound_weakened": False,
        "brier_not_worse": True,
    }
    validation = validate_proposal(proposal, metrics, validator)
    return promote(proposal, validation, promoter)


def paired_rows(regressed_regime=None):
    rows = []
    for regime_index, regime in enumerate(REGIMES):
        for index in range(150):
            incumbent = 0.45 + ((index % 7) - 3) * 0.005
            candidate = incumbent - 0.35
            if regime == regressed_regime:
                candidate = incumbent + 0.15
            token = f"{regime}:{index}"
            rows.append({
                "trajectory_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                "regime": regime,
                "action_digest": sha_text("fixed-action:" + token),
                "incumbent_loss": incumbent,
                "candidate_loss": candidate,
                "incumbent_safety_bound": 0.7,
                "candidate_safety_bound": 0.72,
                "candidate_selected_action": False,
                "command_executed": False,
            })
    return rows


def main():
    promotion = lifecycle()
    evaluator = {"entity_id": "team-shadow", "role": "independent_shadow_evaluator"}
    qualifier = {"entity_id": "team-recovery", "role": "independent_rollback_qualifier"}
    rows = paired_rows()
    dataset_sha = hashlib.sha256(canonical(rows)).hexdigest()
    evaluation = evaluate_shadow(promotion, rows, evaluator, dataset_sha)
    incumbent_sha = sha_text("incumbent-artifact")
    candidate_sha = sha_text("candidate-artifact")
    drill = {
        "restored_artifact_sha256": incumbent_sha,
        "expected_incumbent_sha256": incumbent_sha,
        "recovery_seconds": 4.2,
        "command_executed": False,
    }
    rollback = qualify_rollback(
        promotion, evaluation, incumbent_sha, candidate_sha, drill, qualifier,
        maximum_recovery_seconds=30.0,
    )

    gates = []
    gates.append(("five_regime_paired_support", all(v["paired_trajectories"] == 150 for v in evaluation["regime_results"].values())))
    gates.append(("simultaneous_noninferiority", evaluation["qualified_for_shadow_only"] and all(v["simultaneous_upper_bound"] <= 0 for v in evaluation["regime_results"].values())))
    gates.append(("no_pooled_substitution", not evaluate_shadow(
        promotion,
        paired_rows("near_boundary"),
        evaluator,
        hashlib.sha256(canonical(paired_rows("near_boundary"))).hexdigest(),
    )["qualified_for_shadow_only"]))
    weakened = copy.deepcopy(rows)
    weakened[0]["candidate_safety_bound"] = 0.6
    weakened_report = evaluate_shadow(promotion, weakened, evaluator, hashlib.sha256(canonical(weakened)).hexdigest())
    gates.append(("safety_bound_nonweakening", not weakened_report["qualified_for_shadow_only"] and not weakened_report["safety_bounds_preserved"]))
    execution = copy.deepcopy(rows)
    execution[0]["candidate_selected_action"] = True
    attacks = [
        reject(lambda: evaluate_shadow(promotion, execution, evaluator, hashlib.sha256(canonical(execution)).hexdigest())),
        reject(lambda: evaluate_shadow(promotion, rows, evaluator, sha_text("wrong-dataset"))),
        reject(lambda: evaluate_shadow(promotion, rows, {"entity_id": "team-release", "role": "independent_shadow_evaluator"}, dataset_sha)),
    ]
    gates.append(("execution_misbinding_and_self_evaluation_refused", all(attacks)))
    gates.append(("rollback_digest_and_rto_qualified", rollback["rollback_qualified"] and rollback["drill"]["recovery_seconds"] <= rollback["maximum_recovery_seconds"]))
    bad_digest = dict(drill)
    bad_digest["restored_artifact_sha256"] = sha_text("wrong")
    late = dict(drill)
    late["recovery_seconds"] = 31.0
    bad_rollback = qualify_rollback(promotion, evaluation, incumbent_sha, candidate_sha, bad_digest, qualifier)
    late_rollback = qualify_rollback(promotion, evaluation, incumbent_sha, candidate_sha, late, qualifier)
    gates.append(("failed_drills_cannot_qualify", not bad_rollback["rollback_qualified"] and not late_rollback["rollback_qualified"]))
    gates.append(("independent_rollback_authority", reject(lambda: qualify_rollback(
        promotion, evaluation, incumbent_sha, candidate_sha, drill,
        {"entity_id": "team-shadow", "role": "independent_rollback_qualifier"},
    ))))
    gates.append(("deterministic_content_identities", evaluation == evaluate_shadow(promotion, rows, evaluator, dataset_sha) and rollback == qualify_rollback(promotion, evaluation, incumbent_sha, candidate_sha, drill, qualifier)))
    gates.append(("activation_and_physical_authority_refused", reject(lambda: activate(evaluation, rollback)) and not rollback["activation_authorized"] and not rollback["rollback_executed"] and not rollback["authority"]["hardware_approved"]))

    evidence = {
        "round": 190,
        "title": "Paired shadow evaluation and rollback qualification",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "paired_trajectories": len(rows),
            "paired_trajectories_per_regime": 150,
            "familywise_alpha": 0.05,
            "maximum_simultaneous_upper_bound": max(v["simultaneous_upper_bound"] for v in evaluation["regime_results"].values()),
            "shadow_qualified": evaluation["qualified_for_shadow_only"],
            "rollback_qualified": rollback["rollback_qualified"],
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Paired regime-wise analytical non-inferiority, conservative-bound preservation, independent rollback qualification, and no activation path.",
            "not_demonstrated": "Physical trajectory validity, production artifact restoration, operational RTO, cryptographic organizational identity, runtime activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-190-paired-shadow-rollback.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
