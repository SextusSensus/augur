"""Round 196 adversarial source-session contamination Gauntlet."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
from src.topology_contamination import MECHANISMS, activate, contamination_audit


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def source_rows():
    centers = ((0.75, 0.30, 0.80, 0.30), (1.50, 0.70, 1.50, 0.75))
    rows = []
    for session in range(4):
        for component, center in enumerate(centers):
            for index in range(30):
                angle = 2.0 * math.pi * (index + 0.17 * session) / 30
                token = f"session-{session}:component-{component}:{index}"
                rows.append({
                    "context_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                    "session_id": f"session-{session}",
                    "context": {
                        "mass_ratio": center[0] + 0.025 * math.cos(angle),
                        "friction_coefficient": center[1] + 0.020 * math.sin(angle),
                        "geometry_ratio": center[2] + 0.025 * math.sin(angle),
                        "actuator_load_ratio": center[3] + 0.020 * math.cos(angle),
                    },
                })
    return rows


def main():
    baseline = json.loads((ROOT / "data" / "round-194-topology-stability-selection.json").read_text())
    rows = source_rows()
    source_sha = hashlib.sha256(canonical(rows)).hexdigest()
    grid = [0.03, 0.06, 0.10, 0.20, 0.40, 0.80, 1.20, 2.50, 4.00]
    fractions = [0.0, 0.05, 0.10, 0.25, 0.50, 1.0]
    report = contamination_audit(baseline, rows, source_sha, grid, fractions)

    gates = []
    gates.append(("two_preregistered_contamination_mechanisms", report["mechanisms"] == list(MECHANISMS)))
    gates.append(("all_session_placements_audited", report["session_placements"] == 4 and report["selector_runs"] == len(MECHANISMS) * len(fractions) * 4))
    gates.append(("nominal_baseline_reproduces", report["nominal_reproduction_stable"] and all(result["curve"][0]["breakdown_frequency"] == 0 for result in report["mechanism_results"].values())))
    gates.append(("breakdown_curves_complete", all([point["contamination_fraction"] for point in result["curve"]] == fractions for result in report["mechanism_results"].values())))
    gates.append(("empirical_breakdown_reported_not_hidden", all(result["empirical_50_percent_breakdown_fraction"] is not None for result in report["mechanism_results"].values())))
    gates.append(("selection_failures_count_as_breakdown", all(all(point["breakdown_frequency"] >= point["selection_failure_frequency"] for point in result["curve"]) for result in report["mechanism_results"].values())))
    gates.append(("source_only_influence_audit", report["query_records_read"] == 0 and report["target_labels_read"] == 0))
    tampered = copy.deepcopy(baseline)
    tampered["connectivity_radius"] = 4.0
    wrong = copy.deepcopy(rows)
    wrong[0]["context"]["mass_ratio"] += 0.5
    attacks = [
        reject(lambda: contamination_audit(tampered, rows, source_sha, grid, fractions)),
        reject(lambda: contamination_audit(baseline, wrong, source_sha, grid, fractions)),
        reject(lambda: contamination_audit(baseline, rows, source_sha, grid, [0.0, 0.25, 0.10, 0.5, 1.0])),
    ]
    gates.append(("baseline_source_and_fraction_tamper_refused", all(attacks)))
    expected_id = hashlib.sha256(canonical({key: value for key, value in report.items() if key != "contamination_audit_id"})).hexdigest()[:16]
    gates.append(("deterministic_content_identity", report["contamination_audit_id"] == expected_id))
    gates.append(("diagnostic_never_grants_authority", report["audit_complete"] and reject(lambda: activate(report)) and not report["authority"]["runtime_active"] and not report["authority"]["hardware_approved"]))

    breakdowns = {name: result["empirical_50_percent_breakdown_fraction"] for name, result in report["mechanism_results"].items()}
    robust_25 = {name: result["robust_through_25_percent"] for name, result in report["mechanism_results"].items()}
    evidence = {
        "round": 196,
        "title": "Source-session contamination breakdown",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "selector_runs": report["selector_runs"],
            "session_placements": report["session_placements"],
            "empirical_50_percent_breakdown_fractions": breakdowns,
            "robust_through_25_percent": robust_25,
            "query_records_read": 0,
            "target_labels_read": 0,
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Source-only empirical influence and 50% breakdown curves under location-shift and bridge-injection session contamination.",
            "not_demonstrated": "Robustness to arbitrary contamination, real sensor faults, adversarial optimality, a corrected robust selector, activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-196-topology-contamination-report.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-196-session-contamination-breakdown.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
