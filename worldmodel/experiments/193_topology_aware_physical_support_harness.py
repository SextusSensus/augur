"""Round 193 joint-density and topology-aware support Gauntlet."""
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
from src.topological_support import activate, classify, fit_support


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def source_points():
    centers = (
        (0.75, 0.30, 0.80, 0.30),
        (1.50, 0.70, 1.50, 0.75),
    )
    points = []
    for component, center in enumerate(centers):
        for index in range(60):
            angle = 2.0 * math.pi * index / 60
            token = f"source-component-{component}:{index}"
            points.append({
                "context_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                "context": {
                    "mass_ratio": center[0] + 0.025 * math.cos(angle),
                    "friction_coefficient": center[1] + 0.020 * math.sin(angle),
                    "geometry_ratio": center[2] + 0.025 * math.sin(angle),
                    "actuator_load_ratio": center[3] + 0.020 * math.cos(angle),
                },
            })
    return points


def query(query_id, context):
    return {
        "target_context_id": hashlib.sha256(query_id.encode()).hexdigest()[:16],
        "context": {
            "mass_ratio": context[0],
            "friction_coefficient": context[1],
            "geometry_ratio": context[2],
            "actuator_load_ratio": context[3],
        },
        "candidate_selected_action": False,
        "command_executed": False,
    }


def main():
    transport = json.loads((ROOT / "data" / "round-192-causal-transport-report.json").read_text())
    points = source_points()
    source_sha = hashlib.sha256(canonical(points)).hexdigest()
    scales = {"mass_ratio": 1.0, "friction_coefficient": 1.0, "geometry_ratio": 1.0, "actuator_load_ratio": 1.0}
    contract = fit_support(
        transport, points, source_sha, scales,
        connectivity_radius=0.10, support_radius=0.08, minimum_neighbors=4,
    )
    queries = [
        query("supported-a", (0.75, 0.30, 0.80, 0.30)),
        query("supported-b", (1.50, 0.70, 1.50, 0.75)),
        query("marginal-hole", (1.00, 0.55, 1.05, 0.55)),
        query("component-bridge", (1.125, 0.50, 1.15, 0.525)),
        query("outside", (2.40, 0.95, 2.30, 1.10)),
    ]
    query_sha = hashlib.sha256(canonical(queries)).hexdigest()
    evaluator = {"entity_id": "team-topology", "role": "independent_topological_support_evaluator"}
    report = classify(contract, queries, query_sha, evaluator)
    by_id = {item["target_context_id"]: item for item in report["results"]}
    result = lambda name: by_id[hashlib.sha256(name.encode()).hexdigest()[:16]]

    gates = []
    gates.append(("two_disconnected_source_components", contract["components"] == 2))
    gates.append(("all_source_anchors_locally_supported", min(contract["source_neighbor_counts"]) >= contract["minimum_neighbors"]))
    gates.append(("targets_inside_each_component_supported", result("supported-a")["jointly_supported"] and result("supported-b")["jointly_supported"] and result("supported-a")["component_id"] != result("supported-b")["component_id"]))
    gates.append(("marginally_inside_hole_abstains", result("marginal-hole")["marginally_inside"] and result("marginal-hole")["abstained"] and result("marginal-hole")["local_neighbors"] == 0))
    gates.append(("disconnected_bridge_abstains", result("component-bridge")["marginally_inside"] and result("component-bridge")["abstained"]))
    gates.append(("marginally_outside_target_abstains", not result("outside")["marginally_inside"] and result("outside")["abstained"]))
    leak = copy.deepcopy(queries)
    leak[0]["target_context_id"] = points[0]["context_id"]
    acting = copy.deepcopy(queries)
    acting[0]["command_executed"] = True
    attacks = [
        reject(lambda: classify(contract, leak, hashlib.sha256(canonical(leak)).hexdigest(), evaluator)),
        reject(lambda: classify(contract, acting, hashlib.sha256(canonical(acting)).hexdigest(), evaluator)),
        reject(lambda: classify(contract, queries, hashlib.sha256(b"wrong").hexdigest(), evaluator)),
        reject(lambda: classify(contract, queries, query_sha, {"entity_id": "team-transport", "role": "independent_topological_support_evaluator"})),
    ]
    gates.append(("leakage_execution_and_misbinding_refused", all(attacks)))
    tampered = copy.deepcopy(contract)
    tampered["support_radius"] = 10.0
    isolated = copy.deepcopy(points)
    isolated[-1]["context"] = {"mass_ratio": 3.0, "friction_coefficient": 0.2, "geometry_ratio": 3.0, "actuator_load_ratio": 0.2}
    gates.append(("radius_tamper_and_isolated_anchor_refused", reject(lambda: classify(tampered, queries, query_sha, evaluator)) and reject(lambda: fit_support(transport, isolated, hashlib.sha256(canonical(isolated)).hexdigest(), scales, connectivity_radius=0.10, support_radius=0.08, minimum_neighbors=4))))
    gates.append(("deterministic_content_identities", contract == fit_support(transport, points, source_sha, scales, connectivity_radius=0.10, support_radius=0.08, minimum_neighbors=4) and report == classify(contract, queries, query_sha, evaluator)))
    gates.append(("nongranting_abstention_authority", report["supported"] == 2 and report["abstained"] == 3 and reject(lambda: activate(report)) and not report["authority"]["runtime_active"] and not report["authority"]["hardware_approved"]))

    evidence = {
        "round": 193,
        "title": "Topology-aware physical support",
        "result": "PASS" if all(value for _, value in gates) else "FAIL",
        "gates": [{"name": name, "pass": value} for name, value in gates],
        "summary": {
            "gates_passed": sum(value for _, value in gates),
            "gates_total": len(gates),
            "source_anchors": len(points),
            "connected_components": contract["components"],
            "queries": len(queries),
            "supported_queries": report["supported"],
            "abstained_queries": report["abstained"],
            "marginal_hole_detected": result("marginal-hole")["marginally_inside"] and result("marginal-hole")["abstained"],
            "runtime_active": False,
            "command_executed": False,
            "training_calls": 0,
            "project_complete": False,
        },
        "claims": {
            "demonstrated": "Analytical local-density support, disconnected-component recovery, and abstention for joint-support holes hidden inside marginal ranges.",
            "not_demonstrated": "True physical manifold recovery, independently calibrated radii/scales, high-dimensional sample efficiency, real-world support, activation, or deployment authority.",
        },
    }
    (ROOT / "data" / "round-193-topological-support-contract.json").write_bytes(canonical(contract))
    (ROOT / "data" / "round-193-topological-support-classification.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-193-topology-aware-physical-support.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
