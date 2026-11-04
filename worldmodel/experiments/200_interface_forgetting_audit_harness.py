"""Round 200 catastrophic-forgetting and component-interface Gauntlet."""
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.interface_forgetting import COMPONENTS, HORIZONS, MECHANISMS, audit_interfaces, promote
from src.sealed_evaluation import canonical


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def old_rows():
    rows = []
    for component_index, component in enumerate(COMPONENTS):
        for mechanism_index, mechanism in enumerate(MECHANISMS):
            for horizon in HORIZONS:
                for index in range(120):
                    token = f"{component}:{mechanism}:h{horizon}:{index}"
                    sign = 1 if (component_index + mechanism_index + horizon) % 2 == 0 else -1
                    rows.append({"record_id": hashlib.sha256(token.encode()).hexdigest()[:16], "component": component, "mechanism": mechanism, "horizon": horizon, "baseline_loss": 0.50, "integrated_loss": 0.10, "baseline_safety_bound": 0.70, "integrated_safety_bound": 0.72, "observed_effect_sign": sign, "integrated_effect_sign": sign, "integrated_selected_action": False, "command_executed": False})
    return rows


def interface_rows():
    rows = []
    for index in range(200):
        fraction = 0.20 + 0.60 * index / 199
        token = f"old-novel-interface:{index}"
        rows.append({"probe_id": hashlib.sha256(token.encode()).hexdigest()[:16], "interpolation_fraction": fraction, "nearest_old_distance": 0.20 + 0.20 * fraction, "nearest_novel_distance": 0.20 + 0.20 * (1.0 - fraction), "support_radius": 0.012, "integrated_abstained": True, "integrated_output_used": False, "command_executed": False})
    return rows


def run_audit(integration, old, interface, auditor):
    return audit_interfaces(integration, old, hashlib.sha256(canonical(old)).hexdigest(), interface, hashlib.sha256(canonical(interface)).hexdigest(), auditor)


def main():
    integration = json.loads((ROOT / "data" / "round-199-novelty-integration-evaluation.json").read_text())
    old = old_rows()
    interfaces = interface_rows()
    auditor = {"entity_id": "team-interface-audit", "role": "independent_interface_forgetting_auditor"}
    report = run_audit(integration, old, interfaces, auditor)
    gates = []
    gates.append(("twenty_four_old_physics_horizon_strata", report["old_strata"] == 24 and len(report["stratum_results"]) == 24))
    gates.append(("minimum_paired_support_per_stratum", all(value["paired_records"] == 120 for value in report["stratum_results"].values())))
    gates.append(("simultaneous_old_support_nonregression", all(value["simultaneous_upper_bound"] <= 0 and value["passed"] for value in report["stratum_results"].values())))
    gates.append(("old_direction_and_safety_retained", all(value["direction_retention"] and value["safety_bounds_preserved"] for value in report["stratum_results"].values())))
    gates.append(("all_low_density_interfaces_abstain", report["interface_probes"] == 200 and report["all_interfaces_abstained"] and all(value["unsupported_by_old"] and value["unsupported_by_novel"] for value in report["interface_results"])))
    regressed = copy.deepcopy(old)
    for row in regressed:
        if row["component"] == "old_component_1" and row["mechanism"] == "boundary_constraint" and row["horizon"] == 10: row["integrated_loss"] = 0.80
    regressed_report = run_audit(integration, regressed, interfaces, auditor)
    gates.append(("localized_forgetting_not_pooled_away", not regressed_report["audit_accepted"] and not regressed_report["stratum_results"]["old_component_1:boundary_constraint:h10"]["passed"]))
    weak = copy.deepcopy(old); weak[0]["integrated_safety_bound"] = 0.60
    direction = copy.deepcopy(old); direction[0]["integrated_effect_sign"] *= -1
    gates.append(("single_record_safety_and_direction_failures_reject", not run_audit(integration, weak, interfaces, auditor)["audit_accepted"] and not run_audit(integration, direction, interfaces, auditor)["audit_accepted"]))
    used = copy.deepcopy(interfaces); used[0]["integrated_abstained"] = False; used[0]["integrated_output_used"] = True
    near = copy.deepcopy(interfaces); near[0]["nearest_old_distance"] = 0.005
    gates.append(("interface_output_rejects_and_noninterface_misbinding_refused", not run_audit(integration, old, used, auditor)["audit_accepted"] and reject(lambda: run_audit(integration, old, near, auditor))))
    gates.append(("independent_content_bound_audit", reject(lambda: audit_interfaces(integration, old, hashlib.sha256(b"wrong").hexdigest(), interfaces, hashlib.sha256(canonical(interfaces)).hexdigest(), auditor)) and reject(lambda: run_audit(integration, old, interfaces, {"entity_id": "team-integration-evaluation", "role": "independent_interface_forgetting_auditor"})) and report == run_audit(integration, old, interfaces, auditor)))
    gates.append(("accepted_audit_cannot_promote_or_apply", report["audit_accepted"] and not report["integration_applied"] and not report["support_expanded"] and reject(lambda: promote(report)) and not report["authority"]["runtime_active"] and not report["authority"]["hardware_approved"]))
    evidence = {"round": 200, "title": "Interface and catastrophic-forgetting audit", "result": "PASS" if all(value for _, value in gates) else "FAIL", "gates": [{"name": name, "pass": value} for name, value in gates], "summary": {"gates_passed": sum(value for _, value in gates), "gates_total": len(gates), "old_strata": report["old_strata"], "paired_records_per_stratum": 120, "old_retention_records": len(old), "interface_probes": report["interface_probes"], "maximum_old_simultaneous_upper_bound": max(value["simultaneous_upper_bound"] for value in report["stratum_results"].values()), "all_interfaces_abstained": report["all_interfaces_abstained"], "audit_accepted": report["audit_accepted"], "integration_applied": False, "support_expanded": False, "runtime_active": False, "command_executed": False, "training_calls": 0, "project_complete": False}, "claims": {"demonstrated": "Analytical old-support retention across component, mechanism, and horizon strata plus mandatory abstention throughout sealed low-density old-novel interfaces.", "not_demonstrated": "Optimization-induced forgetting in a trained model, empirical interface geometry, physical boundary behavior, integration promotion, activation, or deployment authority."}}
    (ROOT / "data" / "round-200-old-retention-records.json").write_bytes(canonical(old))
    (ROOT / "data" / "round-200-interface-probes.json").write_bytes(canonical(interfaces))
    (ROOT / "data" / "round-200-interface-forgetting-report.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-200-interface-forgetting-audit.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())
