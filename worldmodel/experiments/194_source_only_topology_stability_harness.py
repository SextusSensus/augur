"""Round 194 source-only topology-parameter stability Gauntlet."""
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
from src.support_stability import activate, select_parameters
from src.topological_support import classify, fit_support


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


def query(name, values):
    return {
        "target_context_id": hashlib.sha256(name.encode()).hexdigest()[:16],
        "context": dict(zip(("mass_ratio", "friction_coefficient", "geometry_ratio", "actuator_load_ratio"), values)),
        "candidate_selected_action": False,
        "command_executed": False,
    }


def main():
    transport = json.loads((ROOT / "data" / "round-192-causal-transport-report.json").read_text())
    rows = source_rows()
    source_sha = hashlib.sha256(canonical(rows)).hexdigest()
    grid = [0.03, 0.06, 0.10, 0.20, 0.40, 0.80, 1.20, 2.50, 4.00]
    selection = select_parameters(rows, source_sha, grid, minimum_neighbors=4)
    points = [{"context_id": row["context_id"], "context": row["context"]} for row in rows]
    points_sha = hashlib.sha256(canonical(points)).hexdigest()
    contract = fit_support(
        transport, points, points_sha, selection["coordinate_scales"],
        connectivity_radius=selection["connectivity_radius"],
        support_radius=selection["support_radius"],
        minimum_neighbors=selection["minimum_neighbors"],
    )
    queries = [
        query("selected-a", (0.775, 0.30, 0.80, 0.32)),
        query("selected-b", (1.525, 0.70, 1.50, 0.77)),
        query("selected-hole", (1.00, 0.55, 1.05, 0.55)),
    ]
    query_sha = hashlib.sha256(canonical(queries)).hexdigest()
    classification = classify(
        contract, queries, query_sha,
        {"entity_id": "team-stability-check", "role": "independent_topological_support_evaluator"},
    )

    gates = []
    gates.append(("four_source_sessions_only", selection["sessions"] == [f"session-{i}" for i in range(4)] and selection["query_records_read"] == 0 and selection["target_labels_read"] == 0))
    gates.append(("robust_positive_session_iqr_scales", set(selection["coordinate_scales"]) == {"mass_ratio", "friction_coefficient", "geometry_ratio", "actuator_load_ratio"} and all(value > 0 for value in selection["coordinate_scales"].values())))
    plateau = selection["selected_plateau"]
    selected_audit = next(item for item in selection["grid_audit"] if item["radius"] == selection["connectivity_radius"])
    gates.append(("persistent_leave_session_out_topology", plateau["components"] == 2 and selected_audit["stable"] and all(count == 2 for count in selected_audit["leave_one_session_out_components"])))
    gates.append(("interior_plateau_radius_selected", plateau["start_radius"] <= selection["connectivity_radius"] <= plateau["end_radius"] and selection["connectivity_radius"] not in (grid[0], grid[-1])))
    gates.append(("worst_case_neighbor_radius_covers_sources", selection["support_radius"] > 0 and min(contract["source_neighbor_counts"]) >= selection["minimum_neighbors"]))
    gates.append(("selected_parameters_recover_two_components", contract["components"] == 2))
    results = classification["results"]
    gates.append(("selected_parameters_support_components_and_reject_hole", results[0]["jointly_supported"] and results[1]["jointly_supported"] and results[0]["component_id"] != results[1]["component_id"] and results[2]["marginally_inside"] and results[2]["abstained"]))
    contaminated = copy.deepcopy(rows)
    contaminated[0]["target_label"] = "forbidden"
    bad_grid = [0.03, 0.06, 0.10, 0.10, 0.40]
    gates.append(("target_bearing_rows_and_grid_tamper_refused", reject(lambda: select_parameters(contaminated, hashlib.sha256(canonical(contaminated)).hexdigest(), grid)) and reject(lambda: select_parameters(rows, source_sha, bad_grid))))
    gates.append(("deterministic_query_independent_selection", selection == select_parameters(rows, source_sha, grid, minimum_neighbors=4)))
    gates.append(("nongranting_selection_authority", reject(lambda: activate(selection)) and not selection["authority"]["runtime_active"] and not selection["authority"]["hardware_approved"]))

    evidence = {
        "round": 194,
        "title": "Source-only topology stability selection",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "source_records": len(rows),
            "source_sessions": len(selection["sessions"]),
            "selected_components": plateau["components"],
            "selected_connectivity_radius": selection["connectivity_radius"],
            "selected_support_radius": selection["support_radius"],
            "query_records_read_during_selection": selection["query_records_read"],
            "target_labels_read_during_selection": selection["target_labels_read"],
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Source-only robust scaling, leave-session-out topology persistence, worst-case local-density radius selection, and downstream hole abstention.",
            "not_demonstrated": "Independent physical scale calibration, universal topology consistency, optimal high-dimensional selection, real-world support, activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-194-topology-stability-selection.json").write_bytes(canonical(selection))
    (ROOT / "data" / "round-194-source-only-topology-stability.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
