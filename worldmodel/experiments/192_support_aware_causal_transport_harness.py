"""Round 192 held-context causal-transport Gauntlet."""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.causal_disagreement import MECHANISMS
from src.causal_transport import DOMAINS, activate, evaluate_transport, make_source_contract
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def target_rows(regressed_stratum=None):
    effects = {
        "contact_impulse": (0.40, 0.05),
        "friction": (-0.30, 0.04),
        "inertia": (-0.25, 0.04),
        "boundary_constraint": (-0.35, 0.05),
    }
    rows = []
    for mechanism, spec in MECHANISMS.items():
        observed, resolution = effects[mechanism]
        for domain in DOMAINS:
            for index in range(150):
                token = f"{mechanism}:{domain}:{index}"
                candidate = observed + 0.02 * resolution
                if f"{mechanism}:{domain}" == regressed_stratum:
                    candidate = -observed
                rows.append({
                    "target_context_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                    "embodiment_family": f"{domain}-family-{index % 3}",
                    "domain": domain,
                    "held_out_context": True,
                    "mechanism": mechanism,
                    "context": {
                        "mass_ratio": 0.60 + (index % 7) * 0.15,
                        "friction_coefficient": 0.20 + (index % 7) * 0.08,
                        "geometry_ratio": 0.70 + (index % 7) * 0.10,
                        "actuator_load_ratio": 0.10 + (index % 7) * 0.10,
                    },
                    "outcome_unit": spec["outcome_unit"],
                    "outcome_resolution": resolution,
                    "candidate_effect": candidate,
                    "observed_effect": observed,
                    "candidate_selected_action": False,
                    "command_executed": False,
                })
    return rows


def main():
    localization = json.loads((ROOT / "data" / "round-191-causal-localization-report.json").read_text())
    source_ids = [hashlib.sha256(f"source:{index}".encode()).hexdigest()[:16] for index in range(20)]
    envelope = {
        "mass_ratio": [0.5, 2.0],
        "friction_coefficient": [0.1, 0.9],
        "geometry_ratio": [0.5, 2.0],
        "actuator_load_ratio": [0.0, 1.0],
    }
    source = make_source_contract(localization, source_ids, envelope)
    evaluator = {"entity_id": "team-transport", "role": "independent_causal_transport_evaluator"}
    rows = target_rows()
    dataset_sha = hashlib.sha256(canonical(rows)).hexdigest()
    report = evaluate_transport(localization, source, rows, dataset_sha, evaluator)

    gates = []
    gates.append(("eight_held_context_strata", len(report["stratum_results"]) == 8 and all(v["held_out_contexts"] == 150 for v in report["stratum_results"].values())))
    gates.append(("simultaneous_transport_error_bound", report["qualified_for_supported_shadow_transport_only"] and all(v["simultaneous_upper_error_bound"] <= 0.20 for v in report["stratum_results"].values())))
    gates.append(("robot_and_virtual_embodiment_coverage", all(len(values) == 3 for values in report["embodiment_families_by_domain"].values())))
    gates.append(("transport_direction_retention", all(v["direction_retention"] for v in report["stratum_results"].values())))
    adverse = target_rows("boundary_constraint:virtual")
    adverse_report = evaluate_transport(localization, source, adverse, hashlib.sha256(canonical(adverse)).hexdigest(), evaluator)
    gates.append(("single_stratum_failure_not_pooled_away", not adverse_report["qualified_for_supported_shadow_transport_only"] and not adverse_report["stratum_results"]["boundary_constraint:virtual"]["qualified"]))
    outside = copy.deepcopy(rows)
    outside[0]["context"]["mass_ratio"] = 2.5
    outside_report = evaluate_transport(localization, source, outside, hashlib.sha256(canonical(outside)).hexdigest(), evaluator)
    gates.append(("out_of_support_abstains", outside_report["abstained_out_of_support"] and len(outside_report["out_of_support_context_ids"]) == 1 and not outside_report["qualified_for_supported_shadow_transport_only"]))
    overlap = copy.deepcopy(rows)
    overlap[0]["target_context_id"] = source_ids[0]
    wrong_unit = copy.deepcopy(rows)
    wrong_unit[0]["outcome_unit"] = "kg"
    acting = copy.deepcopy(rows)
    acting[0]["candidate_selected_action"] = True
    attacks = [
        reject(lambda: evaluate_transport(localization, source, overlap, hashlib.sha256(canonical(overlap)).hexdigest(), evaluator)),
        reject(lambda: evaluate_transport(localization, source, wrong_unit, hashlib.sha256(canonical(wrong_unit)).hexdigest(), evaluator)),
        reject(lambda: evaluate_transport(localization, source, acting, hashlib.sha256(canonical(acting)).hexdigest(), evaluator)),
        reject(lambda: evaluate_transport(localization, source, rows, sha("wrong"), evaluator)),
    ]
    gates.append(("split_dimensions_execution_and_binding_refused", all(attacks)))
    gates.append(("independent_transport_evaluator", reject(lambda: evaluate_transport(
        localization, source, rows, dataset_sha,
        {"entity_id": "team-causal", "role": "independent_causal_transport_evaluator"},
    ))))
    gates.append(("frozen_minimum_support", reject(lambda: evaluate_transport(localization, source, rows, dataset_sha, evaluator, minimum_stratum_support=20))))
    gates.append(("deterministic_nongranting_evidence", report == evaluate_transport(localization, source, rows, dataset_sha, evaluator) and reject(lambda: activate(report)) and not report["authority"]["runtime_active"] and not report["authority"]["hardware_approved"]))

    evidence = {
        "round": 192,
        "title": "Support-aware causal transport",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "held_out_contexts": len(rows),
            "contexts_per_stratum": 150,
            "mechanism_domain_strata": 8,
            "embodiment_families_per_domain": 3,
            "familywise_alpha": 0.05,
            "maximum_simultaneous_error_bound": max(v["simultaneous_upper_error_bound"] for v in report["stratum_results"].values()),
            "out_of_support_probe_abstained": outside_report["abstained_out_of_support"],
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Analytical held-context causal transport across robot and virtual domains inside a frozen physical support envelope, with explicit out-of-support abstention.",
            "not_demonstrated": "Real robot transport, coupled-support geometry, causal invariance under hidden variables, hardware equivalence, runtime activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-192-causal-transport-report.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-192-support-aware-causal-transport.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
