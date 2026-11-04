"""Round 197 corrective session-consensus quarantine Gauntlet."""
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
from src.session_consensus import activate, select_with_consensus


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


def contaminate(rows, session, fraction, mechanism):
    result = copy.deepcopy(rows)
    indexes = [index for index, row in enumerate(result) if row["session_id"] == session]
    count = max(1, math.ceil(fraction * len(indexes)))
    coordinate_names = ("mass_ratio", "friction_coefficient", "geometry_ratio", "actuator_load_ratio")
    midpoints = {
        name: (min(row["context"][name] for row in rows) + max(row["context"][name] for row in rows)) / 2.0
        for name in coordinate_names
    }
    shifts = {"mass_ratio": 1.0, "friction_coefficient": 0.5, "geometry_ratio": 1.0, "actuator_load_ratio": 0.5}
    for index in indexes[:count]:
        for name in coordinate_names:
            if mechanism == "location_shift":
                result[index]["context"][name] += shifts[name]
            else:
                result[index]["context"][name] = midpoints[name]
    return result


def main():
    reference = json.loads((ROOT / "data" / "round-194-topology-stability-selection.json").read_text())
    prior = json.loads((ROOT / "data" / "round-196-session-contamination-breakdown.json").read_text())
    rows = source_rows()
    source_sha = hashlib.sha256(canonical(rows)).hexdigest()
    grid = [0.03, 0.06, 0.10, 0.20, 0.40, 0.80, 1.20, 2.50, 4.00]
    nominal = select_with_consensus(reference, rows, source_sha, grid)
    mechanisms = ("location_shift", "bridge_injection")
    fractions = (0.05, 0.10, 0.25)
    runs = []
    for mechanism in mechanisms:
        for fraction in fractions:
            for session_index in range(4):
                session = f"session-{session_index}"
                contaminated = contaminate(rows, session, fraction, mechanism)
                contaminated_sha = hashlib.sha256(canonical(contaminated)).hexdigest()
                try:
                    result = select_with_consensus(reference, contaminated, contaminated_sha, grid)
                    parameters = result["selected_parameters"]
                    frozen = dict(reference["coordinate_scales"])
                    frozen["connectivity_radius"] = reference["connectivity_radius"]
                    frozen["support_radius"] = reference["support_radius"]
                    current = dict(parameters["coordinate_scales"])
                    current["connectivity_radius"] = parameters["connectivity_radius"]
                    current["support_radius"] = parameters["support_radius"]
                    maximum_change = max(abs(current[name] - frozen[name]) / frozen[name] for name in frozen)
                    breakdown = parameters["components"] != reference["selected_plateau"]["components"] or maximum_change > 0.25
                    runs.append({"mechanism": mechanism, "fraction": fraction, "contaminated_session": session, "selection_succeeded": True, "quarantined_session": result["quarantined_session"], "correct_quarantine": result["quarantined_session"] == session, "maximum_relative_parameter_change": maximum_change, "breakdown_event": breakdown})
                except ContractValidationError as exc:
                    runs.append({"mechanism": mechanism, "fraction": fraction, "contaminated_session": session, "selection_succeeded": False, "quarantined_session": None, "correct_quarantine": False, "maximum_relative_parameter_change": None, "breakdown_event": True, "failure_reason": str(exc)})

    curves = {}
    for mechanism in mechanisms:
        curves[mechanism] = []
        for fraction in fractions:
            selected = [run for run in runs if run["mechanism"] == mechanism and run["fraction"] == fraction]
            curves[mechanism].append({
                "fraction": fraction,
                "selection_success_frequency": sum(run["selection_succeeded"] for run in selected) / len(selected),
                "correct_quarantine_frequency": sum(run["correct_quarantine"] for run in selected) / len(selected),
                "breakdown_frequency": sum(run["breakdown_event"] for run in selected) / len(selected),
            })

    gates = []
    gates.append(("nominal_consensus_retains_all", nominal["decision"] == "retain_all_reference_agreement" and nominal["quarantined_sessions"] == 0))
    gates.append(("one_session_quarantine_limit", all(run["quarantined_session"] in (None, run["contaminated_session"]) for run in runs)))
    gates.append(("all_contamination_placements_succeed", all(point["selection_success_frequency"] == 1.0 for curve in curves.values() for point in curve)))
    gates.append(("contaminated_session_uniquely_quarantined", all(point["correct_quarantine_frequency"] == 1.0 for curve in curves.values() for point in curve)))
    gates.append(("no_breakdown_through_25_percent", all(point["breakdown_frequency"] == 0.0 for curve in curves.values() for point in curve)))
    prior_breakdowns = prior["summary"]["empirical_50_percent_breakdown_fractions"]
    gates.append(("strict_improvement_over_round_196", prior_breakdowns == {"bridge_injection": 0.05, "location_shift": 0.05} and all(curve[-1]["breakdown_frequency"] == 0.0 for curve in curves.values())))
    gates.append(("source_only_consensus", nominal["query_records_read"] == 0 and nominal["target_labels_read"] == 0))
    double = contaminate(contaminate(rows, "session-0", 1.0, "location_shift"), "session-1", 1.0, "bridge_injection")
    double_sha = hashlib.sha256(canonical(double)).hexdigest()
    gates.append(("two_session_corruption_fails_closed", reject(lambda: select_with_consensus(reference, double, double_sha, grid))))
    tampered = copy.deepcopy(reference)
    tampered["support_radius"] *= 4
    gates.append(("reference_and_source_tamper_refused", reject(lambda: select_with_consensus(tampered, rows, source_sha, grid)) and reject(lambda: select_with_consensus(reference, rows, hashlib.sha256(b"wrong").hexdigest(), grid))))
    gates.append(("quarantine_never_grants_authority", reject(lambda: activate(nominal)) and not nominal["authority"]["runtime_active"] and not nominal["authority"]["hardware_approved"]))

    evidence = {
        "round": 197,
        "title": "Session-consensus quarantine",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "contaminated_runs": len(runs),
            "maximum_tested_contamination_fraction": 0.25,
            "location_shift_breakdown_at_25_percent": curves["location_shift"][-1]["breakdown_frequency"],
            "bridge_injection_breakdown_at_25_percent": curves["bridge_injection"][-1]["breakdown_frequency"],
            "correct_quarantine_frequency": sum(run["correct_quarantine"] for run in runs) / len(runs),
            "two_session_corruption_supported": False,
            "query_records_read": 0,
            "target_labels_read": 0,
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "curves": curves,
        "claims": {
            "demonstrated": "Analytical source-only one-session quarantine eliminates Round 196 breakdown through 25% for the two preregistered contamination mechanisms and fails closed on two-session corruption.",
            "not_demonstrated": "Unknown contamination, corrupted frozen reference, legitimate novel sessions, more than one bad session, real sensor faults, activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-197-session-consensus-report.json").write_bytes(canonical(nominal))
    (ROOT / "data" / "round-197-session-consensus-quarantine.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
