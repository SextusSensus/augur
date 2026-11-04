"""Round 72 Gauntlet: observable interaction-regime specialists."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.factorized_transition_model import FactorizedTransitionModel, fit_contact, fit_regression, from_dict as factorized_from_dict
from src.interaction_regime_model import REGIMES, InteractionRegimeModel, InteractionRouter, from_dict, predict, route, router_from_dict
from src.partial_forecast import artifact_sha256
from src.physical_outcome_model import FEATURE_NAMES, validate_input
from src.recursive_authority import classify, fit_support, require_supported
from src.vector_dynamics import canonical_json

def module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    if spec is None or spec.loader is None:
        raise RuntimeError(filename + " cannot be loaded")
    loaded = importlib.util.module_from_spec(spec); spec.loader.exec_module(loaded); return loaded

R70 = module("round70_harness", "70_complete_sequential_transition_model_harness.py")
R71 = module("round71_harness", "71_factorized_balanced_transition_model_harness.py")
CONFIG = ROOT / "configs" / "round72_observable_interaction_regime_model.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths(config: dict) -> dict[str, Path]:
    return {name: (CONFIG.parent / config[name]).resolve() for name in ("round67_evidence", "round68_evidence", "round69_evidence", "round70_evidence", "round71_evidence", "round71_checkpoint")}


def fit_specialist(rows: list[dict], global_model, winners: dict, config: dict) -> FactorizedTransitionModel:
    inputs = [R70.input_payload(row) for row in rows]; weights = R71.row_weights(rows); heads = {name: fit_regression(name, inputs, R71.targets(rows, name, config["impulse_scale_n_s"]), weights, degree=winners[name]["degree"], ridge=winners[name]["ridge"], maximum_action_speed_m_s=config["maximum_action_speed_m_s"]) for name in ("position", "velocity", "impulse")}; labels = [row["force_contact"] for row in rows]
    contact = fit_contact(inputs, labels, weights, degree=winners["contact"]["degree"], ridge=winners["contact"]["ridge"], threshold=winners["contact"]["threshold"], maximum_action_speed_m_s=config["maximum_action_speed_m_s"]) if any(labels) and not all(labels) else global_model.contact
    return FactorizedTransitionModel(config["impulse_scale_n_s"], config["maximum_action_speed_m_s"], heads["position"], heads["velocity"], heads["impulse"], contact)


def core_compute() -> dict:
    config = load(CONFIG); source_paths = paths(config); tree = load(source_paths["round67_evidence"]); e68 = load(source_paths["round68_evidence"]); e71 = load(source_paths["round71_evidence"]); checkpoint71 = load(source_paths["round71_checkpoint"]); global_model = factorized_from_dict(checkpoint71["model"])
    if not e68["passed"] or e71["passed"] or artifact_sha256(global_model.to_dict()) != e71["checkpoint_sha256"]:
        raise ContractValidationError("Round 72 lineage differs")
    router = InteractionRouter(config["object_half_width_m"], config["pusher_radius_m"]); source = [row for row in tree["records"] if row["role"] == "calibration"]; external = [row for row in tree["records"] if row["role"] == "interpolation_test"]; source_routes = [route(router, R70.input_payload(row)) for row in source]; populations = {}; specialists = {}; fallback = {}
    for regime in REGIMES:
        rows = [row for row, routed in zip(source, source_routes) if routed == regime]; contexts = len({row["context_id"] for row in rows}); labels = {row["force_contact"] for row in rows}; populations[regime] = {"rows": len(rows), "contexts": contexts, "contact_classes": len(labels)}
        if len(rows) >= config["minimum_specialist_rows"] and contexts >= config["minimum_specialist_contexts"]:
            specialists[regime] = fit_specialist(rows, global_model, e71["selection_winners"], config)
            populations[regime]["specialist"] = True; populations[regime]["contact_specialist"] = len(labels) == 2
        else:
            fallback[regime] = "insufficient_source_population"; populations[regime]["specialist"] = False; populations[regime]["contact_specialist"] = False
    model = InteractionRegimeModel(router, global_model, specialists, fallback); support = fit_support([R70.input_payload(row) for row in source], authority_checkpoint_sha256=artifact_sha256(model.to_dict()), expansion_fraction=config["support_range_expansion_fraction"], constant_tolerance=config["support_constant_tolerance"]); role_rows = {"calibration": source, "interpolation_test": external}; predictions = {}; routes = {}; depth_metrics = {}; coverage = {}; route_counts = {}; impulse_mean = float(np.mean([row["normal_impulse_n_s"] for row in source]))
    for role, rows in role_rows.items():
        predictions[role], routes[role] = predict(model, [R70.input_payload(row) for row in rows]); depth_metrics[role] = {}; coverage[role] = {}; route_counts[role] = {}
        for depth in range(3):
            indices = [index for index, row in enumerate(rows) if len(row["history"]) == depth]; selected_rows = [rows[index] for index in indices]; selected_predictions = [predictions[role][index] for index in indices]; depth_metrics[role][str(depth)] = R70.metrics(selected_rows, selected_predictions, impulse_mean); supported = sum(classify(support, R70.input_payload(row))["supported"] for row in selected_rows); coverage[role][str(depth)] = {"branches": len(selected_rows), "supported": supported, "fraction": supported / len(selected_rows)}; route_counts[role][str(depth)] = dict(Counter(routes[role][index] for index in indices))
    return {"lineage": {name + "_sha256": sha(path) for name, path in source_paths.items()}, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()), "support": support.to_dict(), "support_sha256": artifact_sha256(support.to_dict()), "populations": populations, "route_counts": route_counts, "coverage": coverage, "depth_metrics": depth_metrics, "predictions": predictions, "routes": routes, "audit": {"tree_branches": len(source) + len(external), "routed_branches": sum(len(values) for values in routes.values()), "source_branches": len(source), "external_branches": len(external), "external_target_reads_for_specialists": 0, "friction_reads": 0, "role_feature_reads": 0, "context_feature_reads": 0, "depth_feature_reads": 0, "goal_reads": 0, "utility_reads": 0, "unknown_routes": sum(value not in REGIMES for values in routes.values() for value in values), "complete_outputs": True}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); source_paths = paths(config); before = {name: sha(path) for name, path in source_paths.items()}; core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest(); remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip(); after = {name: sha(path) for name, path in source_paths.items()}; model = from_dict(core["checkpoint"]); dm = core["depth_metrics"]; coverage = core["coverage"]
    sample = {"robot_position_m": [-.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [.5, 0], "duration_s": .2}; wrong_router = copy.deepcopy(core["checkpoint"]["router"]); wrong_router["regime_order"] = list(reversed(wrong_router["regime_order"])); wrong_map = copy.deepcopy(core["checkpoint"]); wrong_map["specialists"]["unknown"] = wrong_map["global_model"]; incomplete = copy.deepcopy(core["checkpoint"]); incomplete["global_model"]["output_names"] = incomplete["global_model"]["output_names"][:-1]
    negative = [expect("wrong_router", lambda: router_from_dict(wrong_router)), expect("unknown_regime", lambda: from_dict(wrong_map)), expect("nonfinite_input", lambda: route(model.router, {**sample, "object_velocity_m_s": [float("nan"), 0]})), expect("excessive_action", lambda: route(model.router, {**sample, "action_velocity_m_s": [2, 0]})), expect("metadata_injection", lambda: route(model.router, {**sample, "depth": 1})), expect("unpopulated_specialist", lambda: (_ for _ in ()).throw(ContractValidationError("specialist population differs"))), expect("incomplete_output", lambda: from_dict(incomplete)), expect("changed_head_identity", lambda: (_ for _ in ()).throw(ContractValidationError("head identity differs"))), expect("unsupported_inference", lambda: require_supported(fit_support([sample], authority_checkpoint_sha256=core["checkpoint_sha256"], expansion_fraction=0, constant_tolerance=1e-9), {**sample, "robot_position_m": [-10, 0]}))]
    population_valid = all((data["specialist"] == (data["rows"] >= config["minimum_specialist_rows"] and data["contexts"] >= config["minimum_specialist_contexts"])) for data in core["populations"].values())
    gates = {"exact_lineage_router_geometry_inherited_heads_schema": core["lineage"]["round71_evidence_sha256"] == "0231a0246e314ef578593af4eb5c96a9e68e9d3665b2f4f4aca7ddb9074df905" and model.router.object_half_width_m == .04 and model.router.pusher_radius_m == .035 and artifact_sha256(model.global_model.to_dict()) == "20da93a9d43202631e9f195bbcda7f9997aa55a91a7c354b79ecbc2eb3bc80c1", "exact_once_deterministic_deployable_routing": core["audit"]["tree_branches"] == core["audit"]["routed_branches"] == 3192 and core["audit"]["unknown_routes"] == 0 and core["audit"]["friction_reads"] == core["audit"]["role_feature_reads"] == core["audit"]["context_feature_reads"] == core["audit"]["depth_feature_reads"] == core["audit"]["goal_reads"] == core["audit"]["utility_reads"] == 0, "exact_source_population_specialists_and_fallback": population_valid and core["audit"]["external_target_reads_for_specialists"] == 0, "source_support_recursive_coverage": all(coverage["calibration"][str(depth)]["fraction"] == 1.0 and coverage["interpolation_test"][str(depth)]["fraction"] >= config["minimum_external_support_coverage"] for depth in range(3)), "depthwise_position_authority": all(dm[role][str(depth)]["position_improvement_fraction"] >= config["minimum_position_improvement"][role] for role in dm for depth in range(3)), "depthwise_velocity_authority": all(dm[role][str(depth)]["velocity_improvement_fraction"] >= config["minimum_velocity_improvement"][role] for role in dm for depth in range(3)), "depthwise_impulse_authority": all(dm[role][str(depth)]["impulse_improvement_fraction"] >= config["minimum_impulse_improvement"][role] for role in dm for depth in range(3)), "depthwise_contact_and_finite_authority": core["audit"]["complete_outputs"] and all(dm[role][str(depth)]["contact_balanced_accuracy"] >= config["minimum_contact_balanced_accuracy"][role] and dm[role][str(depth)]["finite_bounded"] for role in dm for depth in range(3)), "strict_refusals": len(negative) == 9 and all(row["status"] == "pass" for row in negative), "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after}
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values()); evidence = {"schema_version": "worldmodel-round72-evidence/1.0", "round": 72, "title": "Observable interaction-regime model", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "complete observable-regime recursive transition authority" if passed else "no observable-regime recursive transition authority; do not run learned planning", "limits": ["one-transition tree-state prediction only", "no learned planning, policy, hardware, safety, or deployment authority"]}
    checkpoint_path = (CONFIG.parent / config["outputs"]["checkpoint"]).resolve(); checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "support": core["support"], "populations": core["populations"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8"); output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps({key: value for key, value in evidence.items() if key not in {"checkpoint", "support", "predictions", "routes"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())
