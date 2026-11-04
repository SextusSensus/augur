"""Round 191 adversarial causal-disagreement localization Gauntlet."""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.causal_disagreement import MECHANISMS, activate, localize
from src.contracts import ContractValidationError
from src.recalibration_promotion import promote, propose, validate_proposal
from src.sealed_evaluation import canonical
from src.sequential_shift_governance import apply_delayed_audit, initialize
from src.shadow_evaluation import REGIMES, evaluate_shadow


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def qualified_shadow():
    active = initialize("a" * 16, "b" * 16)
    suspended = apply_delayed_audit(active, "c" * 16, "abstain_calibration_shift", 0.6)
    proposal = propose(
        suspended, "d" * 16, sha("fit"), sha("validation"),
        {"entity_id": "team-fit", "role": "recalibration_proposer"},
    )
    validation = validate_proposal(proposal, {
        "candidate_calibrator_id": "d" * 16,
        "validation_dataset_sha256": sha("validation"),
        "maximum_ece": 0.012,
        "joint_label_retention": 1,
        "maximum_bound_weakened": False,
        "brier_not_worse": True,
    }, {"entity_id": "team-audit", "role": "independent_recalibration_validator"})
    promotion = promote(proposal, validation, {"entity_id": "team-release", "role": "calibration_promoter"})
    rows = []
    for regime in REGIMES:
        for index in range(150):
            token = f"{regime}:{index}"
            rows.append({
                "trajectory_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                "regime": regime,
                "action_digest": sha("fixed-action:" + token),
                "incumbent_loss": 0.45,
                "candidate_loss": 0.10,
                "incumbent_safety_bound": 0.70,
                "candidate_safety_bound": 0.72,
                "candidate_selected_action": False,
                "command_executed": False,
            })
    return evaluate_shadow(
        promotion, rows,
        {"entity_id": "team-shadow", "role": "independent_shadow_evaluator"},
        hashlib.sha256(canonical(rows)).hexdigest(),
    )


def causal_rows(wrong_direction=None):
    settings = {
        "contact_impulse": ("applied_impulse", "object_velocity", 0.40, 0.05),
        "friction": ("friction_coefficient", "slip_velocity", -0.30, 0.04),
        "inertia": ("object_mass", "acceleration_response", -0.25, 0.04),
        "boundary_constraint": ("workspace_clearance", "constraint_probability", -0.35, 0.05),
    }
    rows = []
    for mechanism, spec in MECHANISMS.items():
        intervention, outcome, observed_effect, resolution = settings[mechanism]
        for index in range(150):
            token = f"{mechanism}:{index}"
            baseline = (0.6 if mechanism == "boundary_constraint" else 0.2) + (index % 5) * 0.001
            candidate_effect = -observed_effect if mechanism == wrong_direction else observed_effect
            rows.append({
                "pair_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                "preintervention_state_digest": sha("state:" + token),
                "mechanism": mechanism,
                "intervention_name": intervention,
                "changed_fields": [intervention],
                "intervention_delta": 0.1,
                "intervention_unit": spec["intervention_unit"],
                "outcome_name": outcome,
                "outcome_unit": spec["outcome_unit"],
                "outcome_resolution": resolution,
                "incumbent_y0": baseline,
                "incumbent_y1": baseline + observed_effect + 1.2 * resolution,
                "candidate_y0": baseline,
                "candidate_y1": baseline + candidate_effect,
                "observed_y0": baseline,
                "observed_y1": baseline + observed_effect,
                "candidate_selected_action": False,
                "command_executed": False,
            })
    return rows


def main():
    shadow = qualified_shadow()
    auditor = {"entity_id": "team-causal", "role": "independent_causal_disagreement_auditor"}
    rows = causal_rows()
    dataset_sha = hashlib.sha256(canonical(rows)).hexdigest()
    report = localize(shadow, rows, dataset_sha, auditor)
    gates = []
    gates.append(("four_mechanism_support", all(v["paired_interventions"] == 150 for v in report["mechanism_results"].values())))
    gates.append(("mechanismwise_simultaneous_noninferiority", report["qualified_for_shadow_analysis_only"] and all(v["simultaneous_upper_bound"] <= 0 for v in report["mechanism_results"].values())))
    gates.append(("physical_direction_retention", all(v["direction_retention"] and v["direction_checks"] == 150 for v in report["mechanism_results"].values())))
    gates.append(("resolution_scale_disagreement_localized", all(v["resolution_scale_disagreements"] == 150 for v in report["mechanism_results"].values())))
    adverse = causal_rows("boundary_constraint")
    adverse_report = localize(shadow, adverse, hashlib.sha256(canonical(adverse)).hexdigest(), auditor)
    gates.append(("single_mechanism_regression_not_pooled_away", not adverse_report["qualified_for_shadow_analysis_only"] and not adverse_report["mechanism_results"]["boundary_constraint"]["qualified"]))
    changed = copy.deepcopy(rows)
    changed[0]["changed_fields"] = [changed[0]["intervention_name"], "object_mass"]
    wrong_unit = copy.deepcopy(rows)
    wrong_unit[0]["outcome_unit"] = "kg"
    invalid_probability = copy.deepcopy(rows)
    boundary_index = next(i for i, row in enumerate(invalid_probability) if row["mechanism"] == "boundary_constraint")
    invalid_probability[boundary_index]["observed_y1"] = -0.1
    acting = copy.deepcopy(rows)
    acting[0]["command_executed"] = True
    attacks = [
        reject(lambda: localize(shadow, changed, hashlib.sha256(canonical(changed)).hexdigest(), auditor)),
        reject(lambda: localize(shadow, wrong_unit, hashlib.sha256(canonical(wrong_unit)).hexdigest(), auditor)),
        reject(lambda: localize(shadow, invalid_probability, hashlib.sha256(canonical(invalid_probability)).hexdigest(), auditor)),
        reject(lambda: localize(shadow, acting, hashlib.sha256(canonical(acting)).hexdigest(), auditor)),
        reject(lambda: localize(shadow, rows, sha("wrong"), auditor)),
    ]
    gates.append(("causal_isolation_dimensions_execution_and_binding_refused", all(attacks)))
    gates.append(("independent_auditor_required", reject(lambda: localize(
        shadow, rows, dataset_sha,
        {"entity_id": "team-shadow", "role": "independent_causal_disagreement_auditor"},
    ))))
    gates.append(("minimum_support_not_weakenable", reject(lambda: localize(shadow, rows, dataset_sha, auditor, minimum_mechanism_support=20))))
    gates.append(("deterministic_content_identity", report == localize(shadow, rows, dataset_sha, auditor)))
    gates.append(("activation_and_physical_authority_refused", reject(lambda: activate(report)) and not report["authority"]["runtime_active"] and not report["authority"]["candidate_selected_action"] and not report["authority"]["hardware_approved"]))

    evidence = {
        "round": 191,
        "title": "Causal disagreement localization",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "paired_interventions": len(rows),
            "paired_interventions_per_mechanism": 150,
            "mechanisms": list(MECHANISMS),
            "familywise_alpha": 0.05,
            "maximum_simultaneous_upper_bound": max(v["simultaneous_upper_bound"] for v in report["mechanism_results"].values()),
            "direction_retention": all(v["direction_retention"] for v in report["mechanism_results"].values()),
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Resolution-aware analytical intervention-effect comparison, mechanism-local non-inferiority, direction retention, and causal-pair contract enforcement.",
            "not_demonstrated": "Real-world intervention validity, absence of hidden confounding, physical realizability, causal transport, runtime activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-191-causal-localization-report.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-191-causal-disagreement-localization.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
