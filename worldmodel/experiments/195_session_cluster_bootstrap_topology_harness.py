"""Round 195 source-session cluster-bootstrap Gauntlet."""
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
from src.topology_bootstrap import activate, bootstrap_uncertainty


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
    report = bootstrap_uncertainty(baseline, rows, source_sha, grid, replicates=32, seed=195)

    gates = []
    gates.append(("session_is_resampling_unit", report["resampling_unit"] == "source_session" and report["replicates"] == 32))
    gates.append(("source_only_bootstrap", report["query_records_read"] == 0 and report["target_labels_read"] == 0))
    gates.append(("selection_success_frequency", report["selection_success_frequency"] >= 0.90))
    gates.append(("topology_recovery_frequency", report["topology_recovery_frequency"] >= 0.90 and report["baseline_components"] == 2))
    expected = {"mass_ratio", "friction_coefficient", "geometry_ratio", "actuator_load_ratio", "connectivity_radius", "support_radius"}
    gates.append(("all_parameter_intervals_reported", set(report["parameter_intervals"]) == expected and all(low <= high for low, high in report["parameter_intervals"].values())))
    gates.append(("baseline_parameters_inside_intervals", all(report["baseline_inside_intervals"].values())))
    gates.append(("conjunctive_analytical_qualification", report["qualified_for_analytical_stability_only"] and report["blockers"] == []))
    tampered = copy.deepcopy(baseline)
    tampered["support_radius"] *= 10
    wrong_rows = copy.deepcopy(rows)
    wrong_rows[0]["context"]["mass_ratio"] += 0.1
    attacks = [
        reject(lambda: bootstrap_uncertainty(tampered, rows, source_sha, grid, replicates=32, seed=195)),
        reject(lambda: bootstrap_uncertainty(baseline, wrong_rows, source_sha, grid, replicates=32, seed=195)),
        reject(lambda: bootstrap_uncertainty(baseline, rows, source_sha, grid, replicates=8, seed=195)),
    ]
    gates.append(("baseline_source_and_replicate_tamper_refused", all(attacks)))
    gates.append(("deterministic_seeded_report", report == bootstrap_uncertainty(baseline, rows, source_sha, grid, replicates=32, seed=195)))
    gates.append(("nongranting_uncertainty_authority", reject(lambda: activate(report)) and not report["authority"]["runtime_active"] and not report["authority"]["hardware_approved"]))

    evidence = {
        "round": 195,
        "title": "Session-cluster bootstrap topology uncertainty",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "source_sessions": 4,
            "bootstrap_replicates": report["replicates"],
            "successful_replicates": report["successful_replicates"],
            "selection_success_frequency": report["selection_success_frequency"],
            "topology_recovery_frequency": report["topology_recovery_frequency"],
            "baseline_components": report["baseline_components"],
            "query_records_read": report["query_records_read"],
            "target_labels_read": report["target_labels_read"],
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Deterministic source-session cluster-bootstrap intervals and topology-recovery frequency for the analytical Round 194 selector.",
            "not_demonstrated": "Population validity from four sessions, external session diversity, asymptotic bootstrap validity for topology selection, real-world support, activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-195-topology-bootstrap-report.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-195-session-cluster-bootstrap-topology.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
